"""One-shot local preview of a Star Rail history link supplied by its owner."""
from asyncio import sleep, timeout
import json
import re
from urllib.parse import parse_qs, urlsplit

import httpx

from game_assistant.auth.private_requests import private_requests


_CN = 'public-operation-hkrpg.mihoyo.com'
_OS = 'public-operation-hkrpg-sg.hoyoverse.com'
_VIEW = '/hkrpg/event/e20211215gacha-v2/index.html'
_API = '/common/hkrpg_gacha_record/api/'
_ACTIONS = ('getGachaLog', 'getLdGachaLog')
_API_PATHS = {path + action for path in (_API, '/common/gacha_record/api/') for action in _ACTIONS}
_HOSTS = {
    'webstatic.mihoyo.com': (_CN, {_VIEW}),
    'gs.hoyoverse.com': (_OS, {_VIEW}),
    _CN: (_CN, _API_PATHS),
    _OS: (_OS, _API_PATHS),
}
_PAGE_SIZE = 20
_PAGE_LIMIT = 480
_MAX_RESPONSE = 256 * 1024
_MAX_TOTAL = 8 * 1024 * 1024
_INVALID = '请粘贴本人有效的星铁官方 HTTPS 跃迁记录链接'
_FAILED = '官方跃迁查询失败，请重新打开游戏内跃迁记录，使用新链接或导入 JSON'
_MISMATCH = '跃迁记录的角色 UID 或服务器时区不一致，已停止导入'
_LIMIT = '本次跃迁查询超出限制，请改用逐抽 JSON 导入'


class _HistoryError(ValueError):
    """Only fixed messages from this module may reach the local API."""


def _parse_link(link: str):
    if not isinstance(link, str) or len(link) > 8192 or re.search(r'[\x00-\x20\x7f]', link):
        raise _HistoryError(_INVALID)
    try:
        parsed = urlsplit(link)
        host, paths = _HOSTS[parsed.hostname]
        if (parsed.scheme != 'https' or parsed.username is not None or parsed.password is not None
                or parsed.port not in (None, 443) or parsed.path not in paths):
            raise _HistoryError(_INVALID)
        # Some clients write base64 '+' literally instead of escaping it as %2B.
        query = parse_qs(parsed.query.replace('+', '%2B'), keep_blank_values=True,
                         max_num_fields=50, errors='strict')
    except (KeyError, ValueError):
        raise _HistoryError(_INVALID) from None

    def field(name, default, pattern):
        values = query.get(name, [default])
        if len(values) != 1 or not re.fullmatch(pattern, values[0]):
            raise _HistoryError(_INVALID)
        return values[0]

    # Rebuild a fresh request. Ignore user-supplied cursors, paths, ancillary metadata and fragments.
    game = 'hkrpg_cn' if host == _CN else 'hkrpg_global'
    params = {
        'authkey': field('authkey', '', r'[a-zA-Z0-9+/=_-]+'),
        'authkey_ver': field('authkey_ver', '1', '1'),
        'sign_type': field('sign_type', '2', '[12]'),
        'auth_appid': field('auth_appid', 'webview_gacha', 'webview_gacha'),
        'lang': field('lang', 'zh-cn', r'[a-z]{2}(?:-[a-z]{2})?'),
        'game_biz': field('game_biz', game, game),
    }
    uid = field('uid', '', r'[0-9]{1,20}') if 'uid' in query else None
    return 'https://' + host + _API, params, uid


async def _read_page(client, endpoint, params, remaining):
    async with client.stream('GET', endpoint, params=params) as response:
        if response.status_code != 200:
            raise _HistoryError(_FAILED)
        body = bytearray()
        async for chunk in response.aiter_bytes(chunk_size=16384):
            if len(body) + len(chunk) > min(_MAX_RESPONSE, remaining):
                raise _HistoryError(_LIMIT)
            body.extend(chunk)
    client.cookies.clear()
    envelope = json.loads(body)
    if not isinstance(envelope, dict) or str(envelope.get('retcode')) != '0':
        raise _HistoryError(_FAILED)
    data = envelope.get('data')
    if not isinstance(data, dict) or not isinstance(data.get('list'), list) or len(data['list']) > _PAGE_SIZE:
        raise _HistoryError(_FAILED)
    return data, remaining - len(body)


def _clean_row(row, pool, uid, authkey):
    from .draw_archive import _text
    if not isinstance(row, dict) or str(row.get('gacha_type')) != pool:
        raise _HistoryError(_FAILED)
    role = str(row.get('uid', ''))
    if not re.fullmatch(r'[0-9]{1,20}', role) or (uid is not None and role != uid):
        raise _HistoryError(_MISMATCH)
    # JSON number IDs must become strings before hitting JavaScript's 53-bit precision limit.
    result = {'uid': role, 'gacha_type': pool}
    for key, pattern in (
        ('id', r'[0-9]{1,19}'), ('gacha_id', r'[0-9]{1,20}'), ('item_id', r'[0-9]{1,20}'),
        ('time', r'[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}'),
        ('count', '1'), ('rank_type', '[345]'),
    ):
        if key in ('count', 'rank_type') and row.get(key) is None:
            continue
        value = str(row.get(key, ''))
        if not re.fullmatch(pattern, value):
            raise _HistoryError(_FAILED)
        result[key] = value
    for key in ('name', 'item_type'):
        value = row.get(key)
        if value is None:
            continue
        if not _text(value) or authkey in value:
            raise _HistoryError(_FAILED)
        result[key] = value
    return result


async def _collect(client, base, params, uid):
    rows = []
    timezone = None
    remaining = _MAX_TOTAL
    requests = 0
    for pool in ('1', '2', '11', '12', '21', '22'):
        endpoint = base + ('getLdGachaLog' if pool in ('21', '22') else 'getGachaLog')
        cursor, page = '0', 1
        while True:
            if requests >= _PAGE_LIMIT:
                raise _HistoryError(_LIMIT)
            if requests:
                await sleep(.25)
            requests += 1
            query = {**params, 'gacha_type': pool, 'size': _PAGE_SIZE, 'page': page, 'end_id': cursor}
            data, remaining = await _read_page(client, endpoint, query, remaining)
            # Some empty pages have no metadata. When provided, it must be
            # consistent with the other pools even on a terminal response.
            # Zero values on an empty page only mean the pool has no metadata.
            empty = not data['list']
            if data.get('uid') is not None and not (empty and data['uid'] == ''):
                declared = str(data['uid'])
                if not re.fullmatch(r'[0-9]{1,20}', declared) or uid is not None and declared != uid:
                    raise _HistoryError(_MISMATCH)
                uid = declared
            declared_zone = data.get('region_time_zone')
            if empty and not data.get('region') and str(declared_zone) == '0':
                declared_zone = None
            if not empty or declared_zone is not None:
                zone = int(str(declared_zone))
                if not -12 <= zone <= 14 or (timezone is not None and zone != timezone):
                    raise _HistoryError(_MISMATCH)
                timezone = zone
            if empty:
                break
            previous = int(cursor) if page > 1 else None
            for raw in data['list']:
                row = _clean_row(raw, pool, uid, params['authkey'])
                uid = row['uid']
                if previous is not None and int(row['id']) >= previous:
                    raise _HistoryError('跃迁分页流水号重复或顺序不一致，已停止查询')
                previous = int(row['id'])
                rows.append(row)
            if len(data['list']) < _PAGE_SIZE:
                break
            cursor, page = rows[-1]['id'], page + 1
    if not rows:
        raise _HistoryError('官方未返回可导入的跃迁记录，请确认账号及记录保留期限')
    return {'retcode': 0, 'data': {'uid': uid, 'region_time_zone': timezone, 'list': rows}}


async def load_history(url: str) -> dict:
    """Fetch all six warp types in order. Never persist a URL or return partial results."""
    base, params, uid = _parse_link(url)
    with private_requests():
        try:
            async with timeout(150), httpx.AsyncClient(
                timeout=12, trust_env=False, follow_redirects=False, headers={'Accept-Encoding': 'identity'},
            ) as client:
                return await _collect(client, base, params, uid)
        except _HistoryError:
            raise
        except (httpx.TimeoutException, TimeoutError):
            raise ValueError('跃迁记录查询超时，请稍后重试或导入 JSON') from None
        except (httpx.HTTPError, ValueError, OSError, RecursionError):
            raise ValueError(_FAILED) from None

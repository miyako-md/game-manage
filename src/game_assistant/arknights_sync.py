"""Read the owner's mainland Arknights history using a Hypergryph passport.

The official https://ak.hypergryph.com/user/headhunting page and the public
https://github.com/AceDroidX/arknights-gacha-export/blob/main/API.md describe
the role login and two-field cursor. No session is shared across calls.
"""
from asyncio import TimerHandle, get_running_loop, sleep, timeout
from contextlib import asynccontextmanager
from contextvars import Context
from dataclasses import dataclass
import json
import re
from time import time

import httpx

from .adapters.endfield.channels import binding_channel, channel_master_id
from .adapters.endfield.endpoints import BINDING_LIST, GACHA_APP_CODE, OAUTH_GRANT, U8_TOKEN_BY_UID, USER_AGENT
from .auth.private_requests import private_requests
from .draw_archive import _text


_ROOT = 'https://ak.hypergryph.com/user/api/'
_LOGIN, _INFO = _ROOT + 'role/login', _ROOT + 'role/info'
_CATEGORIES, _HISTORY = _ROOT + 'inquiry/gacha/cate', _ROOT + 'inquiry/gacha/history'
_TRACKING = {'source_from': '', 'share_type': '', 'share_by': ''}
_PAGE_SIZE, _PAGE_LIMIT = 10, 480
_MAX_RESPONSE, _MAX_TOTAL = 256 * 1024, 8 * 1024 * 1024
_CACHE_OWNERS, _CACHE_BYTES, _CACHE_TTL = 20, 8 * 1024 * 1024, 30 * 60
_LOOKBACK = 2 * 3600
_MAX_CACHED_AGE = 89 * 86400  # Allow a calendar-day margin before the 90-day cutoff.
_FAILED = '明日方舟官网查询失败，请稍后重试或导入寻访文件'
_MISMATCH = '明日方舟角色 UID 或渠道与授权不符，请重新选择绑定角色'
_EXPIRED = '鹰角登录已失效，请重新授权明日方舟'
_TEMPORARY = '官网临时查询授权不可用，已保留通行证与档案，请稍后再试'
_LIMIT = '本次寻访查询超出上限，请改用寻访文件导入'
_PAGE_ERROR = '寻访分页重复或顺序异常，已停止本次查询'
_NO_RECORDS = '官网未返回可导入的寻访记录，请确认角色及近 90 日的寻访情况'


class ArknightsSyncError(ValueError):
    """Only fixed local messages may reach the API or logs."""

    def __init__(self, message: str, *, expired: bool = False):
        super().__init__(message)
        self.expired = expired


@dataclass
class _Snapshot:
    scope: tuple
    started: float
    expiry: TimerHandle
    payload: bytes = b''


class HistoryCache:
    """Process-local snapshots of sanitized full responses, never of login sessions."""

    def __init__(self):
        self._entries = {}

    def discard(self, owner):
        entry = self._entries.pop(owner, None)
        if entry:
            entry.expiry.cancel()

    def clear(self):
        for owner in list(self._entries):
            self.discard(owner)

    def _set(self, owner, scope, started, remaining, payload=b''):
        # Keep request-local context variables out of the long-lived timer.
        expiry = get_running_loop().call_later(remaining, self.discard, owner, context=Context())
        self._entries[owner] = entry = _Snapshot(scope, started, expiry, payload)
        return entry

    def _open(self, owner, scope, started):
        old = self._entries.get(owner)
        if old and old.scope == scope and 0 <= started - old.started < _CACHE_TTL:
            return old
        self.discard(owner)
        while len(self._entries) >= _CACHE_OWNERS:
            self.discard(next(iter(self._entries)))
        # A reservation also lets discard() invalidate a full scan still in flight.
        return self._set(owner, scope, started, _CACHE_TTL)

    def _replace(self, owner, entry, started, categories):
        if self._entries.get(owner) is not entry:
            return
        self.discard(owner)
        if not categories:
            return
        payload = json.dumps(categories, ensure_ascii=False, separators=(',', ':')).encode()
        remaining = _CACHE_TTL - (time() - started)
        if len(payload) > _CACHE_BYTES or not 0 < remaining <= _CACHE_TTL:
            return
        while sum(len(e.payload) for e in self._entries.values()) + len(payload) > _CACHE_BYTES:
            self.discard(next(iter(self._entries)))
        self._set(owner, entry.scope, started, remaining, payload)


def _token(value):
    if not isinstance(value, str) or not re.fullmatch(r'[!-~]{1,8192}', value):
        raise ArknightsSyncError(_FAILED)
    return value


def _public(value, secrets):
    return _text(value) and not any(secret in value for secret in secrets)


def _data(payload, key, *, passport=False):
    if not isinstance(payload, dict):
        raise ArknightsSyncError(_FAILED)
    # MissingCookie and UN_LOGIN can arrive without any numeric code.
    reason = payload.get('reason')
    if reason or str(payload.get(key)) != '0':
        hint = ' '.join(s[:160] for s in (reason, payload.get('msg'), payload.get('message'))
                        if isinstance(s, str))
        if re.search(r'验证码|安全验证|captcha', hint, re.I):
            raise ArknightsSyncError('请在鹰角官网完成安全验证后重新授权')
        invalid = re.search(r'未登[录陆]|(?:登[录陆]|token|凭证|授权).{0,8}(?:过期|失效|无效|expired|invalid)', hint, re.I)
        if passport and invalid and reason != 'MissingCookie':
            raise ArknightsSyncError(_EXPIRED, expired=True)
        if reason in ('UN_LOGIN', 'MissingCookie') or invalid:
            raise ArknightsSyncError(_TEMPORARY)
        raise ArknightsSyncError(_FAILED)
    return payload.get('data')


class _Official:
    """One bounded HTTP session. Only fixed endpoints below accept credentials."""

    def __init__(self, client):
        self.client = client
        self.remaining = _MAX_TOTAL
        self.sessions = set()

    async def request(self, url, *, params=None, body=None, headers=None):
        if url in (_CATEGORIES, _HISTORY):
            # The website may set cookies scoped only to /role. Let HTTPX
            # apply domain, secure, path and expiry rules before sending.
            cookies = self.client.build_request('GET', url).headers.get('cookie', '')
            session = re.search(r'(?:^|;\s*)ak-user-center=([^;]+)', cookies)
            if not session:
                raise ArknightsSyncError(_TEMPORARY)
            self.sessions.add(session.group(1))
        async with self.client.stream('GET' if body is None else 'POST', url,
                                      params=params, json=body, headers=headers) as response:
            # Only the first exchange authenticates the long-lived passport.
            # A page-scoped 401, a challenge or a 403 must not delete it.
            if response.status_code == 401 and url == OAUTH_GRANT:
                raise ArknightsSyncError(_EXPIRED, expired=True)
            if response.status_code in (401, 403):
                raise ArknightsSyncError(_TEMPORARY)
            if response.status_code == 429:
                raise ArknightsSyncError('明日方舟官网请求频繁，请稍后再试')
            if response.status_code != 200:
                raise ArknightsSyncError(_FAILED)
            content = bytearray()
            async for chunk in response.aiter_bytes(chunk_size=65536):
                self.remaining -= len(chunk)
                if self.remaining < 0 or len(content) + len(chunk) > _MAX_RESPONSE:
                    raise ArknightsSyncError(_LIMIT)
                content.extend(chunk)
        return _data(json.loads(content), 'code' if url.startswith(_ROOT) else 'status',
                     passport=url == OAUTH_GRANT)

    async def exchange(self, url, body):
        data = await self.request(url, body=body)
        self.client.cookies.clear()
        return _token(data.get('token') if isinstance(data, dict) else None)


def _bindings(data, secrets):
    if not isinstance(data, dict) or not isinstance(data.get('list'), list):
        raise ArknightsSyncError(_FAILED)
    roles = {}
    for app in data['list']:
        if not isinstance(app, dict) or app.get('appCode') != 'arknights':
            continue
        if not isinstance(app.get('bindingList'), list):
            raise ArknightsSyncError(_FAILED)
        for binding in app['bindingList']:
            if not isinstance(binding, dict) or any(binding.get(k) for k in ('isDeleted', 'isDelete', 'isBanned')):
                continue
            uid = str(binding.get('uid', ''))
            channel = binding_channel(binding)
            if not re.fullmatch(r'[0-9]{1,20}', uid) or channel == 'unknown':
                continue
            # u8_token_by_uid has no channel argument. Do not guess between
            # contradictory bindings with the same UID.
            if uid in roles and roles[uid]['channel'] != channel:
                raise ArknightsSyncError(_MISMATCH)
            name = binding.get('nickName')
            roles[uid] = {'uid': uid, 'channel': channel, 'display_name': name if _public(name, secrets) else uid}
    return list(roles.values())


@asynccontextmanager
async def _authorized(token):
    with private_requests():
        try:
            async with timeout(150), httpx.AsyncClient(
                timeout=12, trust_env=False, follow_redirects=False,
                headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'},
            ) as client:
                api = _Official(client)
                grant = await api.exchange(OAUTH_GRANT, {'token': _token(token), 'appCode': GACHA_APP_CODE, 'type': 1})
                data = await api.request(BINDING_LIST, params={'token': grant, 'appCode': 'arknights'})
                client.cookies.clear()
                yield api, grant, _bindings(data, (token, grant))
        except ArknightsSyncError:
            raise
        except (httpx.TimeoutException, TimeoutError):
            raise ArknightsSyncError('明日方舟官网查询超时，请稍后重试') from None
        except (httpx.HTTPError, OSError, ValueError, RecursionError, OverflowError):
            raise ArknightsSyncError(_FAILED) from None


async def arknights_roles(token: str) -> list[dict]:
    """List eligible game UIDs without starting any role session."""
    async with _authorized(token) as (_, _, roles):
        return roles


def _verify(data, uid, category):
    if not isinstance(data, dict):
        raise ArknightsSyncError(_FAILED)
    if str(data.get('uid', uid)) != uid or data.get('category', category) != category:
        raise ArknightsSyncError(_MISMATCH)


def _draw(raw, uid, category, secrets):
    _verify(raw, uid, category)
    pos, rarity = raw.get('pos'), raw.get('rarity')
    stamp = str(raw.get('gachaTs', ''))
    if (type(pos) is not int or not 0 <= pos <= 9 or type(rarity) is not int or not 2 <= rarity <= 5
            or not re.fullmatch(r'[0-9]{13}', stamp) or not 1546300800000 <= int(stamp) < 4102444800000):
        raise ArknightsSyncError(_FAILED)
    # Keep the official zero-based rarity. The shared file parser adds one.
    row = {'category': category, 'gachaTs': stamp, 'pos': pos, 'rarity': rarity}
    for key in ('poolName', 'charName', 'poolId', 'charId'):
        value = raw.get(key)
        if key in ('poolId', 'charId') and value is None:
            continue
        if not _public(value, secrets):
            raise ArknightsSyncError(_FAILED)
        row[key] = value
    if 'isNew' in raw:
        if type(raw['isNew']) is not bool:
            raise ArknightsSyncError(_FAILED)
        row['isNew'] = raw['isNew']
    return row


def _confirmed_suffix(old, matched, slot, seen, uid, category, secrets):
    """Require a full page's worth of exact matches and never split a draw second."""
    if not _PAGE_SIZE <= matched < len(old):
        return {}
    boundary = old[matched - 1]
    if (boundary['gachaTs'], boundary['pos']) != slot or slot[0][:10] == old[matched]['gachaTs'][:10]:
        return {}
    if len(seen) + len(old) - matched > _PAGE_LIMIT * _PAGE_SIZE:
        return {}
    suffix = {}
    for raw in old[matched:]:
        key = raw['gachaTs'], raw['pos']
        if key in seen:
            return {}
        try:
            suffix[key] = _draw(raw, uid, category, secrets)
        except ArknightsSyncError:
            return {}
    return suffix


async def _collect(api, uid, headers, secrets, cache, owner, scope):
    groups = await api.request(_CATEGORIES, params={'uid': uid}, headers=headers)
    if not isinstance(groups, list):
        raise ArknightsSyncError(_FAILED)
    categories = {}
    for group in groups:
        category = group.get('id') if isinstance(group, dict) else None
        if not _public(category, secrets | api.sessions) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,90}', category):
            raise ArknightsSyncError(_FAILED)
        _verify(group, uid, category)
        categories[category] = []
        if len(categories) > _PAGE_LIMIT:
            raise ArknightsSyncError(_LIMIT)
    # No lookup until this request has rechecked the grant, role and all categories.
    started = time()
    entry = cache._open(owner, scope, started) if cache else None
    keep, replacement = False, None
    try:
        seen, reused, changed = await _read_pages(api, uid, headers, secrets, categories, entry, started)
        if not seen:
            raise ArknightsSyncError(_NO_RECORDS)
        if reused:
            keep = not changed
        else:
            # Only an actual hasMore=false in every category can reset the expiry.
            replacement = categories
        return {'uid': uid, 'list': list(seen.values())}
    finally:
        # A cancelled, failed or corrected partial scan cannot revive deleted rows.
        if entry and not keep:
            cache._replace(owner, entry, started, replacement)


async def _read_pages(api, uid, headers, secrets, categories, entry, started):
    previous_scan = json.loads(entry.payload) if entry and entry.payload else {}
    if previous_scan.keys() != categories.keys():
        previous_scan = {}
    # Cover the website's publication delay relative to the *original* scan.
    cutoff = int(entry.started - _LOOKBACK) * 1000 if entry else 0
    reused = changed = False
    seen = {}
    pages = 0
    for category, fresh in categories.items():
        old = [row for row in previous_scan.get(category, ()) if int(row['gachaTs']) < cutoff]
        if old and int(old[-1]['gachaTs']) <= (started - _MAX_CACHED_AGE) * 1000:
            old = []
        matched = 0
        query = {'uid': uid, 'category': category, 'size': _PAGE_SIZE}
        cursors = set()
        previous = None
        while True:
            if pages >= _PAGE_LIMIT:
                raise ArknightsSyncError(_LIMIT)
            if pages:
                await sleep(.25)
            pages += 1
            data = await api.request(_HISTORY, params=query, headers=headers)
            _verify(data, uid, category)
            rows, more = data.get('list'), data.get('hasMore')
            if not isinstance(rows, list) or len(rows) > _PAGE_SIZE or type(more) is not bool:
                raise ArknightsSyncError(_FAILED)
            before = len(seen)
            slot = None
            for raw in rows:
                row = _draw(raw, uid, category, secrets | api.sessions)
                slot = row['gachaTs'], row['pos']
                if slot in seen:
                    if seen[slot] != row:
                        raise ArknightsSyncError(_PAGE_ERROR)
                    continue
                if previous is not None and row['gachaTs'] > previous:
                    raise ArknightsSyncError(_PAGE_ERROR)
                if len(seen) >= _PAGE_LIMIT * _PAGE_SIZE:
                    raise ArknightsSyncError(_LIMIT)
                previous = row['gachaTs']
                seen[slot] = row
                fresh.append(row)
                if old and int(previous) < cutoff:
                    if matched == len(old) or old[matched] != row:
                        old = []  # A correction, gap or insertion requires a live scan.
                    else:
                        matched += 1
            if not more:
                if previous_scan and fresh != previous_scan[category]:
                    changed = True
                break
            if slot is None or len(seen) == before or slot in cursors:
                raise ArknightsSyncError(_PAGE_ERROR)
            if old and not entry.expiry.cancelled() and 0 <= time() - entry.started < _CACHE_TTL:
                suffix = _confirmed_suffix(old, matched, slot, seen, uid, category, secrets | api.sessions)
                if suffix:
                    seen.update(suffix)
                    reused = True
                    break
            cursors.add(slot)
            query.update(gachaTs=slot[0], pos=slot[1])
    return seen, reused, changed


async def arknights_history(token: str, uid: str, channel: str = '', *,
                            cache: HistoryCache | None = None, owner: str = '', revision: str = '') -> dict:
    """Recheck the selected binding, then fetch every category or fail as a unit."""
    if not isinstance(uid, str) or not re.fullmatch(r'[0-9]{1,20}', uid) or channel not in ('', 'official', 'bilibili'):
        raise ArknightsSyncError(_MISMATCH)
    async with _authorized(token) as (api, grant, roles):
        selected = next((r for r in roles if r['uid'] == uid), None)
        if not selected or (channel and channel != selected['channel']):
            raise ArknightsSyncError(_MISMATCH)
        role = await api.exchange(U8_TOKEN_BY_UID, {'token': grant, 'uid': uid})
        await api.request(_LOGIN, body={'token': role, **_TRACKING})
        headers = {'x-role-token': role}
        info = await api.request(_INFO, params=_TRACKING, headers=headers)
        if (not isinstance(info, dict) or str(info.get('uid')) != uid
                or str(info.get('channelId')) != channel_master_id(selected['channel'])):
            raise ArknightsSyncError(_MISMATCH)
        scope = uid, selected['channel'], revision
        return await _collect(api, uid, {**headers, 'x-account-token': token},
                              {token, grant, role}, cache if owner and revision else None, owner, scope)

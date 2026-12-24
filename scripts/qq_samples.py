"""Draw the QQ pictures from invented data, through the same service and renderer as the server.

  python scripts/qq_samples.py --out DIR                       invented events, drawn placeholder pictures
  python scripts/qq_samples.py --out DIR --events events.json  public events as /api/public/games/{game}/events answers,
                                                               {game: answer}; their official pictures are downloaded
  python scripts/qq_samples.py --out DIR 日历 异环日历          only these samples

--art takes the server's web-art folder, or a folder of {name}.webp for names in web_art.json.
Build the frontend first (npm run build). Nothing is sent to QQ and no account is read.
Prints size, bytes, time and missing pictures. Official pictures must not be added to the repository.
"""
import argparse
import asyncio
import base64
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from game_assistant.accounts.models import AccountScope, QueryResult  # noqa: E402
from game_assistant.identity.models import Principal  # noqa: E402
from game_assistant.qq.assets import PublicAssetCache, sanitize_event_image  # noqa: E402
from game_assistant.qq.browser_rendering import BrowserRenderer  # noqa: E402
from game_assistant.qq.commands import parse_command  # noqa: E402
from game_assistant.qq.query_routes import QqQueryService  # noqa: E402
from game_assistant.qq.rendering import RenderQueue  # noqa: E402
from game_assistant.web_art import NAMES, WebArt  # noqa: E402

BEIJING = timezone(timedelta(hours=8))
NOW = datetime(2026, 12, 24, 20, 30, tzinfo=BEIJING)
GAMES = {'wuthering_waves': ('鸣潮', 'kuro', '#38d4b7'), 'nte': ('异环', 'tajiduo', '#ff4d8d'), 'endfield': ('终末地', 'hypergryph', '#ffd400')}
IDENTITY = SimpleNamespace(app_id='sample', scene='private', group_openid=None, sender_openid='sample')


@dataclass(frozen=True)
class PublicRow(QueryResult):
    """What the public reader returns, reduced to what the pictures use."""
    stale: bool = False


def placeholder(index, size=(960, 540), color='#38d4b7'):
    """A drawn stand-in for an official picture."""
    image = Image.new('RGB', size, '#1c2430')
    pen = ImageDraw.Draw(image)
    width, height = size
    for step in range(9):
        left = (step * 160 + index * 53) % (width + 160) - 160
        pen.polygon([(left + 90, 0), (left + 150, 0), (left + 60, height), (left, height)], fill=color if step % 3 == index % 3 else '#2c3a4c')
    radius = height // 4
    pen.ellipse([width // 2 - radius, height // 2 - radius, width // 2 + radius, height // 2 + radius], outline='#f2f5f7', width=max(2, height // 40))
    return image


def fake_events(now=NOW):
    """Invented events for every way the calendar shows one."""
    def at(days, clock='04:00', **more):
        day = (now + timedelta(days=days)).date().isoformat()
        return day, f'{day}T{clock}:00+08:00', more

    def event(name, category, start, end, picture=None, **more):
        row = {'name': name, 'category': category, 'source_name': '虚构公告', 'source_stale': False, 'fetched_at': now.isoformat(), **more}
        for side, value in (('start', start), ('end', end)):
            if value:
                day, instant, _ = value
                row[f'{side}_date'] = day
                if not more.get(f'{side}_day'):
                    row[f'{side}_at'] = instant
        if picture is not None:
            row['own_images'] = [picture]
        return {key: value for key, value in row.items() if not key.endswith('_day')}

    def own(host, number):
        return f'https://{host}/upload/sample-{number}.png'
    kuro, tajiduo, hycdn = 'prod-alicdn-community.kurobbs.com', 'bbs-upload.tajiduo.com', 'web.hycdn.cn'
    return {
        'wuthering_waves': [
            event('示例角色池甲', '角色活动唤取', at(-2), at(21, '09:59'), own(kuro, 1)),
            event('示例武器池甲', '武器活动唤取', at(-2), at(21, '09:59'), own(kuro, 2)),
            event('示例签到', '七日签到活动', at(-2), at(39, '03:59'), own(kuro, 3)),
            event('示例探索地图', '区域探索活动', at(-2), None, own(kuro, 4), permanent=True, end_precision='permanent'),
            event('示例挑战', '战斗活动', at(7), at(30), own(kuro, 5)),
            event('示例预告角色池', '角色活动唤取', None, None, own(kuro, 6), start_precision='unknown', end_precision='unknown'),
        ],
        'nte': [
            event('示例角色乙', '角色卡池', at(-7), at(14, '05:59'), own(tajiduo, 7)),
            event('示例角色丙', '角色卡池', at(-7), at(14, '05:59'), own(tajiduo, 8)),
            event('示例弧盘', '弧盘研募', at(-7), at(14, '05:59'), own(tajiduo, 9)),
            event('示例活力周', '限时活动', at(-3), at(11, '04:59'), f'{own(tajiduo, 10)}?imageMogr2/cut/264x84x640x2492/format/webp'),
            event('示例同行', '限时活动', at(1, '10:00'), at(35, '05:59')),
            event('示例赏令', '版本赏令', at(-7), at(22), own(tajiduo, 11)),
        ],
        'endfield': [
            event('示例干员池', '角色寻访', at(-8, '12:00'), at(14), own(hycdn, 12), end_estimated=True, end_precision='estimated'),
            event('示例武器申领', '武器申领', at(-8, '12:00'), at(14), own(hycdn, 13), end_estimated=True, end_precision='estimated'),
            event('示例建设', '限时活动', at(-29), at(14), end_estimated=True, end_precision='estimated'),
            event('示例赛季', '玩法更新', at(-8, '12:00'), at(5), own(hycdn, 14), end_day=True),
            event('示例补给', '限时活动', at(7), at(14), start_day=True),
            event('示例后续申领', '武器申领', at(-29), None, end_precision='dependent', end_text='于后续寻访结束时结束'),
        ],
    }


def variants(events, now):
    """{sample name: (command, {game: PublicRow})}."""
    fresh = {game: PublicRow(rows['payload'], rows['fetched_at'], 'ok', None, bool(rows.get('stale'))) for game, rows in events.items()}
    old = (now - timedelta(days=4)).isoformat()
    long_names = deepcopy(fresh)
    for row in long_names.values():
        for index, event in enumerate(row.payload[:8]):
            event['name'] = (event['name'] + '：名字特别长的示例联动活动·限定演出形态') * (1 + index % 3) if index % 4 else 'ExtremelyLongUnbrokenEventName' * 3
    many = deepcopy(fresh)
    for row in many.values():
        row.payload.extend([{**event, 'name': f"{event['name']} {copy}", 'end_at': (now + timedelta(days=copy * 2 + index % 3, hours=1)).isoformat()}
                            for copy in range(1, 3) for index, event in enumerate(row.payload[:8])])
    partly = dict(fresh, wuthering_waves=PublicRow(fresh['wuthering_waves'].payload, old, 'error', None, True), endfield=PublicRow(None, None, 'error', None))
    partly['nte'] = PublicRow([{**event, 'source_stale': index < 2, 'fetched_at': old if index < 2 else now.isoformat()} for index, event in enumerate(fresh['nte'].payload)], fresh['nte'].fetched_at, 'ok', None)
    return {
        '日历': ('日历', fresh), '鸣潮日历': ('鸣潮 日历', fresh), '异环日历': ('异环 日历', fresh), '终末地日历': ('终末地 日历', fresh),
        '没有数据': ('日历', {game: PublicRow(None, None, 'never', None) for game in GAMES}),
        '部分过期': ('日历', partly), '超长名称': ('日历', long_names), '活动特别多': ('日历', many),
    }


class SampleAccounts:
    """One invented account per game, so that 日历 covers all three."""
    def __init__(self):
        self.rows = [dict(game=game, provider=provider, account_id=f'sample-{game}', state='active', is_default=True,
                          roles=[dict(role_id='sample', is_default=True)]) for game, (_, provider, _) in GAMES.items()]
        self.accounts = SimpleNamespace(_listeners=[], list_accounts=self.list_accounts, describe=lambda scope: {'version': 1},
                                        require_scope=lambda principal, account, role: AccountScope(principal.user_id, account, role))

    def list_accounts(self, principal):
        return self.rows


def prepare_art(directory, source=None):
    """A web-art folder: copies of the given pictures under the names the server gives them, or placeholders."""
    art = WebArt(directory)
    art.directory.mkdir(parents=True, exist_ok=True)
    for index, name in enumerate(NAMES):
        target = art.file(name)
        if source is None:
            if name.startswith('scene-') or name in ('wuwa-scene-anna', 'nte-card-nx'):
                color = GAMES['nte' if 'nte' in name else 'endfield' if 'endfield' in name else 'wuthering_waves'][2]
                placeholder(index, (510, 700) if 'card' in name else (960, 540), color).save(target, 'WEBP', quality=70)
            continue
        found = next((path for path in (Path(source) / target.name, Path(source) / f'{name}.webp') if path.is_file()), None)
        if found:
            shutil.copyfile(found, target)
    return art.directory


def prepare_event_pictures(cache, events):
    """Placeholders in the cache for the invented addresses, so that nothing is downloaded."""
    index = 0
    for game, rows in events.items():
        for event in rows['payload']:
            for url in event.get('own_images') or []:
                index += 1
                output = BytesIO()
                placeholder(index, (264, 84) if '?' in url else (1280, 720), GAMES[game][2]).save(output, 'PNG')
                ref = cache.register_url(url, event=True)
                if ref:
                    cache._store(ref, sanitize_event_image(output.getvalue()))


async def draw(out, *, events=None, now=NOW, art=None, only=(), font='', browser='', dist='', attempts=4):
    """Write the samples and return one row of numbers for each."""
    invented = events is None
    events = events or {game: {'payload': rows, 'fetched_at': now.isoformat()} for game, rows in fake_events(now).items()}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix='qq-samples-') as folder:
        # The local proxy answers the system resolver with invented addresses.
        cache = PublicAssetCache(dns_resolver='cloudflare', cache_entries=256, cache_bytes=32 * 1024 * 1024, prefetch_tasks=192,
                                 disk_directory=None if invented else out / 'event-pictures')
        if invented:
            prepare_event_pictures(cache, events)
        renderer = BrowserRenderer(template='a', font_path=font, executable_path=browser, dist_path=dist, asset_cache=cache,
                                   art_directory=prepare_art(Path(folder) / 'web-art', art))
        public = SimpleNamespace(rows={}, read=lambda game, capability: public.rows[game] if capability == 'events' else QueryResult(None, None, 'never', None))
        service = QqQueryService(SimpleNamespace(resolve_qq_identity=lambda identity: Principal('sample', False)), SampleAccounts(), public,
                                 render_queue=RenderQueue(renderer), asset_cache=cache, clock=lambda: now)
        try:
            for name, (text, data) in variants(events, now).items():
                if only and name not in only:
                    continue
                command, public.rows = parse_command(text), data
                for attempt in range(1 if invented else attempts):
                    renderer.cache.clear()
                    started = time.monotonic()
                    reply = await service.query_reply(IDENTITY, command.command, command.game, image_requested=True, budget_seconds=10)
                    elapsed = round((time.monotonic() - started) * 1000)
                    timing = service.last_timing or {}
                    if timing.get('images') == timing.get('images_cached'):
                        break
                    # The first replies only wait a moment for downloads, like on the server; the rest arrive afterwards.
                    for _ in range(40):
                        if cache._drainer is None:
                            break
                        await asyncio.sleep(.5)
                state = renderer.last_state or {}
                row = {'sample': name, 'command': text, 'milliseconds': elapsed,
                       **{key: timing.get(key) for key in ('result', 'width', 'height', 'bytes', 'browser', 'ready_ms', 'mount_ms', 'screenshot_ms', 'encode_ms', 'images', 'images_cached')},
                       'encoding': (state.get('encoding') or {}).get('method'), 'quality': (state.get('encoding') or {}).get('quality'),
                       'min_font': state.get('min_font'), 'missing': state.get('missing_assets')}
                for old in out.glob(f'{name}.*'):
                    old.unlink()
                if 'image' in reply:
                    data = base64.b64decode(reply['image'])
                    (out / f"{name}.{'jpg' if data[:2] == bytes((0xff, 0xd8)) else 'png'}").write_bytes(data)
                else:
                    row['problem'] = {key: state.get(key) for key in ('state', 'error', 'overflow', 'layout_issues', 'layout_details', 'bad_name_matches') if state.get(key)}
                rows.append(row)
        finally:
            await service.aclose()
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('samples', nargs='*', help='names of samples; all without one')
    parser.add_argument('--out', required=True)
    parser.add_argument('--events')
    parser.add_argument('--now', type=datetime.fromisoformat, default=NOW)
    parser.add_argument('--art')
    parser.add_argument('--font', default=os.environ.get('QQ_RENDER_TEST_FONT', ''))
    parser.add_argument('--browser', default=os.environ.get('QQ_RENDER_TEST_EXECUTABLE', ''))
    parser.add_argument('--dist', default='')
    args = parser.parse_args(argv)
    if args.now.tzinfo is None:
        args.now = args.now.replace(tzinfo=BEIJING)
    events = json.loads(Path(args.events).read_text(encoding='utf-8')) if args.events else None
    rows = asyncio.run(draw(args.out, events=events, now=args.now, art=args.art, only=args.samples, font=args.font, browser=args.browser, dist=args.dist))
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    return 0 if rows and all(row['result'] == 'image' for row in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())

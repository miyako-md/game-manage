"""Read-only subscriptions to game schedules. Never serialize a private snapshot."""
import hashlib
import hmac
import os
import time
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, Response

GAMES = {'nte': '异环', 'wuthering_waves': '鸣潮', 'endfield': '终末地'}
BJ = timezone(timedelta(hours=8))


def _fold(line):
    parts = []
    while len(line.encode()) > 75:
        split = len(line.encode()[:75].decode('utf8', 'ignore'))
        parts.append(line[:split])
        line = ' ' + line[split:]
    return '\r\n'.join([*parts, line])


def _boundary(event, side):
    if event.get(side + '_at'):
        stamp = datetime.fromisoformat(event[side + '_at'])
        return stamp if stamp.tzinfo else stamp.replace(tzinfo=BJ)
    return datetime.combine(date.fromisoformat(event[side + '_date']), datetime.min.time(), BJ)


def _utc(instant):
    return instant.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def build_feed(public, game):
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Game Manage//Calendar//ZH',
             'X-WR-CALNAME:游戏管家 · ' + GAMES.get(game, '全部游戏')]
    stamp = _utc(datetime.now(timezone.utc))
    seen = set()
    for gid in GAMES:
        if gid not in public.sources or game not in ('all', gid):
            continue
        for row in public.read(gid, 'events').payload or []:
            name = ' '.join(str(row.get('name') or '').split())[:200]
            if not name:
                continue
            try:
                start, end = _boundary(row, 'start'), _boundary(row, 'end')
            except (KeyError, ValueError, TypeError, OverflowError):
                continue
            if end < start:
                continue
            uid = hashlib.sha256(f'{gid}:{name}:{start.isoformat()}'.encode()).hexdigest()[:32]
            if uid in seen:
                continue
            seen.add(uid)
            summary = name.replace('\\', '\\\\').replace(',', '\\,').replace(';', '\\;')
            estimated = row.get('end_estimated')
            label = '【预计截止】' if estimated else '【管理员修正】' if row.get('end_precision') == 'manual' else ''
            lines.extend(['BEGIN:VEVENT', f'UID:{uid}@game-manage', 'DTSTAMP:' + stamp,
                          f'SUMMARY:【{GAMES[gid]}】{label}{summary}'])
            if estimated:
                lines.append('STATUS:TENTATIVE')
            if row.get('start_at') and row.get('end_at'):
                lines.extend(['DTSTART:' + _utc(start), 'DTEND:' + _utc(end)])
            else:
                # A patch day without confirmed opening time stays an all-day event.
                first, last = start.astimezone(BJ).date(), end.astimezone(BJ).date()
                lines.extend(['DTSTART;VALUE=DATE:' + first.strftime('%Y%m%d'),
                              'DTEND;VALUE=DATE:' + (last + timedelta(days=1)).strftime('%Y%m%d')])
                if row.get('end_at'):
                    lines.append('DESCRIPTION:' + label + '截止 ' + end.astimezone(BJ).strftime('%Y-%m-%d %H:%M') + ' 北京时间')
            lines.append('END:VEVENT')
    return ('\r\n'.join(map(_fold, [*lines, 'END:VCALENDAR'])) + '\r\n').encode()


def _key(game):
    secret = os.getenv('GAME_MANAGE_ICS_SECRET', '')
    if len(secret) < 32 or game not in (*GAMES, 'all'):
        return None
    return hmac.digest(secret.encode(), game.encode(), 'sha256').hex()


def install_calendar_feed(app, public):
    from .cloud_app import allow_cloud_route
    cache = {}
    from .calendar_override import install_corrections
    install_corrections(app, public, cache)

    @app.get('/api/calendar/subscription')
    async def subscription(game: str = 'all'):
        token = _key(game)
        if not token:
            raise HTTPException(503, 'subscription_unavailable')
        return {'path': f'/api/calendar.ics?game={game}&key={token}'}

    @app.get('/api/calendar.ics')
    async def feed(game: str = 'all', key: str = ''):
        expected = _key(game)
        if not expected or not hmac.compare_digest(key.encode(), expected.encode()):
            raise HTTPException(403, 'invalid_subscription')
        now = time.monotonic()
        if game not in cache or now - cache[game][0] >= 300:
            cache[game] = (now, build_feed(public, game))
        return Response(cache[game][1], media_type='text/calendar; charset=utf-8')

    allow_cloud_route(app, '/api/calendar/subscription', ['GET'])
    allow_cloud_route(app, '/api/calendar.ics', ['GET'], access='public')

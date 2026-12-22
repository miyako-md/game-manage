"""Group bot notices from already collected public snapshots (no upstream I/O).

Run by ``AccountPollingScheduler`` every five minutes, only when the QQ bot is a
OneBot account (``qq_app_id`` starts with ``onebot:``). It reads
``CloudPublicQuery.read(game, 'events' | 'news')`` and queues notices in
``ReminderStore.bot_notices`` for the bot plugin to pull:

* ``event_ending``: an activity ends within 72 h (and more than 24 h) or within
  24 h; one message per game and bucket per run. No baseline: an activity that
  already ends soon when first seen is still reminded (only its 24 h bucket if
  less than 24 h remain).
* ``event_started``: an activity with an explicit start has started and is not
  over, and was not already started when the game was first seen (baseline). Its
  end may be unknown. A pool that opens "after the version update" counts from
  the scheduled end of the official maintenance and is marked 预计.
* ``announcement``: a news item first seen after the baseline whose title passes
  ``keyword_hit``, minus repeats of the same run (``without_repeats``). Its
  link is appended verbatim (only official hosts, only with approved URLs):
  ``safe_text`` would turn the post id (7+ digits) into ``***`` and break it.

Defaults are code constants on purpose: older releases reject unknown TOML keys,
so no configuration key is added.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import logging
import re
from urllib.parse import urlsplit

from .qq.commands import GAME_NAMES, mask_links, safe_text
from .qq.event_views import day, endpoint, moment, normalized, window_endpoint
from .qq.presentation import BEIJING

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 300
# (bucket, upper bound hours, lower bound hours, longest time a pulled message stays valid)
ENDING_BUCKETS = (('24h', 24, 0, 6), ('72h', 72, 24, 12))
STARTED_VALID_HOURS = 24
ANNOUNCEMENT_VALID_HOURS = 48
ANNOUNCEMENT_KEYWORDS = {
    '版本更新/前瞻': ('版本更新', '版本内容', '前瞻', '更新说明', '更新预告', '新版本'),
    '停服维护': ('停服', '维护'),
    '新角色/新卡池': ('唤取', '寻访', '卡池', '限定棋盘', '限定S级角色', '新角色'),
}
# A pool title naming only the weapon side is left out; the character side is announced.
POOL_KIND = '新角色/新卡池'
WEAPON_WORDS = ('武器', '弧盘', '申领')
CHARACTER_WORDS = ('角色', '寻访')
PHASE_SUMMARY = re.compile(r'唤取.*第[一二三四五六七八九十\d]+阶段')
POOL_WORDS = ('唤取', '寻访', '卡池', '调频', '限定', '研募', '申领')
FULL_TIME = re.compile(r'(\d{4})[年/-](\d{1,2})[月/-](\d{1,2})日?\s*(\d{1,2})[:：](\d{2})')
CLOCK = re.compile(r'(\d{1,2})[:：](\d{2})')
QUOTED = re.compile(r'[「\[]([^」\]]+)[」\]]')
PLANNED_NOTE = '预计时间为官方公告的计划维护结束时间，以实际开服为准。'
MAX_LINES = 10
# Hosts of the news links the collectors build (kurobbs, B站 dynamics, Hypergryph, Skland, Tajiduo).
LINK_HOSTS = ('kurobbs.com', 'bilibili.com', 'hypergryph.com', 'skland.com', 'tajiduo.com')
LINK_MAX = 300
BASELINE = '__baseline__'


def enabled(settings):
    return str(getattr(settings, 'qq_app_id', '') or '').startswith('onebot:')


def _md5(value):
    return hashlib.md5(value.encode('utf-8')).hexdigest()


def _clock():
    return datetime.now(timezone.utc)


def _when(stamp):
    return stamp.astimezone(BEIJING).strftime('%m-%d %H:%M')


def _name(item):
    return str(item.get('display_title') or item.get('name') or item.get('title') or '')[:60]


def _lines(lines):
    if len(lines) <= MAX_LINES:
        return lines
    return lines[:MAX_LINES] + [f'……等共 {len(lines)} 项，发送「活动」查看全部。']


def is_pool(name, category):
    return any(word in name + category for word in POOL_WORDS)


def planned_opening(item):
    """Scheduled maintenance end for a start like 版本更新后, else None (never guessed)."""
    source = item.get('start_source')
    text = str(source.get('time_text') or '') if isinstance(source, dict) else ''
    if (item.get('start_precision') != 'relative' or item.get('start_basis') != 'scheduled_maintenance'
            or '期间' in str(item.get('start_text') or '')):
        return None
    full, clocks = FULL_TIME.findall(text), CLOCK.findall(text)
    date = day(item.get('start_date'))
    try:
        if len(full) == 2:
            return datetime(*map(int, full[1]), tzinfo=BEIJING)
        # 12月17日06:00 - 11:00: start_date is already the day the maintenance ends.
        if len(clocks) == 2 and date is not None:
            return datetime(date.year, date.month, date.day, *map(int, clocks[1]), tzinfo=BEIJING)
    except ValueError:
        pass
    return None


def packed_pools(name, category):
    """[(names, kind)] when a notice packed several pools into one row's category, else []."""
    if not QUOTED.search(category):
        return []
    groups, names = [], [name]
    for part in re.split('[，,]', category):
        names += QUOTED.findall(part)
        kind = re.search(r'(?:角色|武器)(?:活动|联动)?唤取', part)
        if kind and names:
            groups.append((names, kind.group()))
            names = []
    return groups


def pool_labels(name, category):
    if not QUOTED.search(category):
        return [f'「{name}」{category}']
    return [''.join(f'「{value}」' for value in names) + kind for names, kind in packed_pools(name, category)] or [f'「{name}」']


def _until(item, end):
    if end is not None:
        return ('预计 ' if item.get('end_estimated') else '') + _when(end)
    date = day(item.get('end_at') or item.get('end_date'))
    return date.strftime('%m-%d') if date is not None else str(item.get('end_text') or '结束时间未公布')[:40]


def official_link(url):
    """The URL unchanged when it is an https link on an official host, else None."""
    if not isinstance(url, str) or len(url) > LINK_MAX or not url.startswith('https://'):
        return None
    if any(c.isspace() or ord(c) < 32 or c in '<>"\'' for c in url):
        return None
    try:
        host = (urlsplit(url).hostname or '').lower()
    except ValueError:
        return None
    return url if any(host == domain or host.endswith('.' + domain) for domain in LINK_HOSTS) else None


def keyword_hit(title):
    kinds = {kind for kind, words in ANNOUNCEMENT_KEYWORDS.items() if any(word in title for word in words)}
    if kinds == {POOL_KIND}:
        return not any(word in title for word in WEAPON_WORDS) or any(word in title for word in CHARACTER_WORDS)
    return bool(kinds)


def without_repeats(items):
    """Drop repeats among one game's ``(published, title, ...)`` hits of a single run.

    Only the latest preview recap stays, and a phase summary replaces the single
    character banners it lists. Collaboration banners stay: a summary may omit them.
    """
    recaps = [item for item in items if '前瞻' in item[1] and '回顾' in item[1]]
    latest = max(recaps, key=lambda item: item[0]) if recaps else None
    summary = any(PHASE_SUMMARY.search(item[1]) for item in items)
    return [item for item in items
            if not (item in recaps and item is not latest)
            and not (summary and '角色活动唤取' in item[1] and not PHASE_SUMMARY.search(item[1]))]


class BotNoticeGenerator:
    def __init__(self, store, public, settings, clock=None):
        self.store, self.public, self.settings = store, public, settings
        self.clock = clock or _clock

    def _safe(self, text):
        return safe_text(text, urls_approved=bool(getattr(self.settings, 'qq_dashboard_urls_approved', False)))

    def _read(self, game, capability):
        try:
            snapshot = self.public.read(game, capability)
        except Exception:
            logger.warning('bot_notice_snapshot_unavailable game=%s capability=%s', game, capability)
            return None
        return getattr(snapshot, 'payload', None)

    def run(self):
        now = self.clock().astimezone(timezone.utc)
        queued = 0
        for game in getattr(self.public, 'sources', ()):
            if game not in GAME_NAMES:
                continue
            events = self._read(game, 'events')
            if events is not None:
                entries = normalized(events)
                queued += self._ending(game, entries, now)
                queued += self._started(game, entries, now)
            news = self._read(game, 'news')
            if news is not None:
                queued += self._announcements(game, news, now)
        self.store.purge(now)
        return queued

    def _queue(self, *, now, seen, dedupe_key, kind, game, text, card, expires_at, link=None):
        # ``link`` was checked by official_link and must skip safe_text's digit masking.
        text = self._safe(text) + (f'\n{link}' if link else '')
        return 1 if self.store.enqueue(now=now, seen=seen, dedupe_key=dedupe_key, kind=kind, game_id=game,
                                       text=text, card=card, expires_at=expires_at) else 0

    def _ending(self, game, entries, now):
        seen = self.store.notice_seen(game, 'event_ending')
        buckets = {}
        for item in entries:
            start, end = endpoint(item, 'start'), endpoint(item, 'end')
            name = _name(item)
            if end is None or not name or (start is not None and (start >= end or start > now)):
                continue
            left = (end - now).total_seconds()
            for bucket, upper, lower, valid in ENDING_BUCKETS:
                if lower * 3600 < left <= upper * 3600:
                    key = f'event_end:{game}:{_md5(name + "|" + end.isoformat())[:12]}:{bucket}'
                    if key not in seen:
                        buckets.setdefault(bucket, []).append((end, name, key, min(end, now + timedelta(hours=valid))))
                    break
        queued = 0
        for bucket, upper, _, _ in ENDING_BUCKETS:
            items = sorted(buckets.get(bucket, ()))
            if not items:
                continue
            keys = sorted(key for _, _, key, _ in items)
            title = f'【{GAME_NAMES[game]}】活动还剩不到 ' + ('24 小时' if bucket == '24h' else '3 天')
            lines = _lines([f'「{name}」{_when(end)} 结束' for end, name, _, _ in items])
            queued += self._queue(now=now, seen=[(game, 'event_ending', key) for key in keys],
                dedupe_key=f'event_end:{game}:{bucket}:{_md5("|".join(keys))[:12]}', kind='event_ending', game=game,
                text='\n'.join([title, *lines]), card=None, expires_at=max(expiry for *_, expiry in items))
        return queued

    @staticmethod
    def _pool_key(game, name, item):
        return f'event_start:{game}:{_md5(name + "|" + str(item.get("version") or "") + "|planned")[:12]}'

    def _started(self, game, entries, now):
        seen = self.store.notice_seen(game, 'event_started')
        started = []
        for item in entries:
            name, category = _name(item), str(item.get('category') or '')
            if not name:
                continue
            start, end = endpoint(item, 'start'), endpoint(item, 'end')
            # Once per pool and version, also when a later notice gives the exact time.
            once = self._pool_key(game, name, item)
            planned = start is None and is_pool(name, category)
            if planned:
                start = planned_opening(item)
            # A day-precision end lasts until 23:59:59; without any end only the start decides.
            last = window_endpoint(item, 'end')
            if start is None or start > now or (last is not None and start >= last):
                continue
            key = once if planned else f'event_start:{game}:{_md5(name + "|" + category + "|" + start.isoformat())[:12]}'
            if key not in seen and once not in seen:
                started.append((start, name, key, category, item, end, last, planned))
        if BASELINE not in seen:
            # First snapshot for this game: what has already started is old news.
            # Activities that start later are still announced when they start.
            self.store.enqueue(now=now, seen=[(game, 'event_started', BASELINE)] +
                               [(game, 'event_started', entry[2]) for entry in started])
            return 0

        def expiry(entry):
            limit = entry[0] + timedelta(hours=STARTED_VALID_HOURS)
            return limit if entry[6] is None else min(limit, entry[6])

        fresh = sorted((entry for entry in started if expiry(entry) > now), key=lambda entry: (entry[0], not is_pool(entry[1], entry[3]), *entry[1:3]))
        seen_now = [(game, 'event_started', entry[2]) for entry in started]
        # Both public sources may list a pool on its own next to the row that packs its phase.
        packed = set()
        for start, name, _, category, item, *_ in started:
            for names, kind in packed_pools(name, category):
                packed.update((start, kind, value) for value in names)
                seen_now += [(game, 'event_started', self._pool_key(game, value, item)) for value in names]
        fresh = [entry for entry in fresh if (entry[0], entry[3], entry[1]) not in packed]
        if not fresh:
            if seen_now:
                self.store.enqueue(now=now, seen=seen_now)
            return 0
        pools = [is_pool(name, category) for _, name, _, category, *_ in fresh]
        label = '新卡池开始' if all(pools) else '新活动开始' if not any(pools) else '新活动和卡池开始'
        lines = []
        for (start, name, _, category, item, end, _, planned), pool in zip(fresh, pools):
            period = f'{"预计 " if planned else ""}{_when(start)} – {_until(item, end)}'
            if pool:
                lines += [f'{title} {period}' for title in pool_labels(name, category)]
            else:
                lines.append(f'「{name}」' + (category + ' ' if category else '') + period)
        lines = _lines(lines)
        if any(entry[7] for entry in fresh):
            lines.append(PLANNED_NOTE)
        # The card lists activities with two exact times; it would leave out all others.
        card = 'events' if any(entry[5] is not None and not entry[7] for entry in fresh) else None
        keys = sorted(entry[2] for entry in fresh)
        return self._queue(now=now, seen=seen_now, dedupe_key=f'event_start:{game}:{_md5("|".join(keys))[:12]}',
            kind='event_started', game=game, text='\n'.join([f'【{GAME_NAMES[game]}】{label}', *lines]), card=card,
            expires_at=max(map(expiry, fresh)))

    @staticmethod
    def _published(value):
        stamp = moment(value)
        if stamp is not None:
            return stamp
        date = day(value)
        return datetime(date.year, date.month, date.day, tzinfo=BEIJING) if date is not None else None

    def _announcements(self, game, payload, now):
        rows = [row for row in payload if isinstance(row, dict)] if isinstance(payload, list) else []
        seen = self.store.notice_seen(game, 'announcement')
        fresh = []
        for row in rows:
            title = str(row.get('title') or '').strip()
            if not title:
                continue
            identity = str(row.get('id') or row.get('url') or (title + '|' + str(row.get('published_at') or '')))
            key = f'notice:{game}:{_md5(identity)}'
            if key not in seen:
                seen.add(key)
                fresh.append((key, title, row))
        if BASELINE not in seen:
            self.store.enqueue(now=now, seen=[(game, 'announcement', BASELINE)] +
                               [(game, 'announcement', key) for key, *_ in fresh])
            return 0
        hits = []
        for key, title, row in fresh:
            published = self._published(row.get('published_at'))
            expires_at = (published or now) + timedelta(hours=ANNOUNCEMENT_VALID_HOURS)
            if keyword_hit(title) and expires_at > now:
                hits.append((published or now, title, key, row, published, expires_at))
        kept = without_repeats(hits)
        kept_keys = {key for _, _, key, *_ in kept}
        skipped = [(game, 'announcement', key) for key, *_ in fresh if key not in kept_keys]
        if skipped:
            self.store.enqueue(now=now, seen=skipped)
        queued = 0
        for _, title, key, row, published, expires_at in kept:
            item = [(game, 'announcement', key)]
            lines = [f'【{GAME_NAMES[game]}】重要公告', f'《{title[:80]}》' + (f' {_when(published)}' if published else '')]
            url = row.get('url')
            link = None
            if isinstance(url, str) and url.startswith(('https://', 'http://')):
                if not getattr(self.settings, 'qq_dashboard_urls_approved', False):
                    lines.append(mask_links(url))
                else:
                    link = official_link(url)
            queued += self._queue(now=now, seen=item, dedupe_key=key, kind='announcement', game=game,
                                  text='\n'.join(lines), card=None, expires_at=expires_at, link=link)
        return queued

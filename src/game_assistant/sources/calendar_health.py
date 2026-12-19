"""Calendar quality checks on public data. No extra network or privileged requests."""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone

from game_assistant.event_calendar import parse_ms_or_iso
from game_assistant.models import FetchResult
from game_assistant.version_calendar import maintenance

DROP = '同版本日历条目骤减，保留上次快照'
OLDER = '上游日历版本回退，保留上次快照'
LAG = '已发布的版本公告领先当前日历'
FILTERED = '近期版本公告被过滤，请核对分类'
UNCHANGED = '公告仍在更新，日历已连续三天没有变化'
PATCH = re.compile(r'(\d{1,4}\.\d{1,4})\s*版本.*(?:更新公告|内容说明)')


def _version(value):
    if isinstance(value, str) and re.fullmatch(r'\d{1,4}\.\d{1,4}', value):
        return tuple(map(int, value.split('.')))
    return ()


def regression(old, new):
    """A small new patch is legitimate. Keep old data on reversals or severe same-patch loss."""
    if not old or not isinstance(old, list) or not isinstance(new, list):
        return None
    prev = old[0].get('version') if isinstance(old[0], dict) else None
    current = new[0].get('version') if new and isinstance(new[0], dict) else None
    if _version(current) and _version(current) < _version(prev):
        return OLDER
    if len(old) >= 6 and len(new) * 2 < len(old) and (not current or current == prev):
        return DROP
    return None


def guard_snapshot(store, game, result, payload):
    old = store.get(game, 'events')
    if old:
        issue = regression(json.loads(old['payload']), payload)
        if issue:
            return FetchResult(ok=False, error=issue, error_kind='invalid_data')
    return result


def inspect_calendar(rows, version, posts, previous, now, *, native_issue=None, primary_version=None):
    """Record diagnostic scalars only. One automatic backfill per continuous incident."""
    from .endfield_notice import VERSION_POST, maintenance_window
    from .public_content import content_title
    issues = [native_issue] if native_issue else []
    if _version(primary_version) and _version(primary_version) < _version(version):
        issues.append('B 站日历版本落后，已采用社区新版')
    fields = ('name', 'version', 'start_at', 'end_at', 'start_date', 'end_date')
    schedule = sorted(tuple(str(row.get(k) or '') for k in fields) for row in rows)
    fingerprint = hashlib.sha256(json.dumps(schedule).encode()).hexdigest()
    changed = now
    if previous.get('digest') == fingerprint:
        changed = parse_ms_or_iso(previous.get('changed_at')) or now
    updates = False
    named = []
    for post in posts:
        published = parse_ms_or_iso(post.get('published_at'))
        if not published or not published.tzinfo or published > now:
            continue
        title = str(post.get('title') or '')
        if published >= now - timedelta(days=3) and published > changed and post.get('decision') == 'accepted':
            updates = True
        if published < now - timedelta(days=45):
            continue
        named_patch = VERSION_POST.search(title)
        if named_patch:
            window = maintenance_window(post)
            if window and window[0] <= now:
                named.append((window[0], named_patch[1], post.get('decision') == 'excluded'))
            continue
        match = PATCH.search(title) or PATCH.search(content_title(post))
        if not match or _version(match[1]) < _version(version):
            continue
        release, _ = maintenance(post)
        if release and release > now:
            continue
        if post.get('decision') == 'excluded':
            issues.append(FILTERED)
        if release and _version(match[1]) > _version(version):
            issues.append(LAG)
    if named:
        release, _, filtered = max(named)
        if filtered:
            issues.append(FILTERED)
        if not version or any(v == version and stamp < release for stamp, v, _ in named):
            issues.append(LAG)
    if updates and changed <= now - timedelta(days=3):
        issues.append(UNCHANGED)
    retry = bool(issues and not previous.get('issues'))
    recovery = None
    if issues:
        recovery = ('下轮采集将自动回补一次，遵守来源退避' if retry else
                    '异常仍存在，请核对公告、版本和来源状态')
    return dict(issues=list(dict.fromkeys(issues)), checked_at=now.isoformat(), recovery=recovery,
                digest=fingerprint, changed_at=changed.isoformat(), retry=retry)


def record_health(public, game):
    bili = public.bilibili
    if not bili or game not in bili.sources or not hasattr(bili.store, 'rows'):
        return
    uid = bili.sources[game]
    state = bili.store.state(game, uid)
    native = public.snapshots.get_poll_status(game, 'events') or {}
    issue = native.get('error')
    snap = public.read(game, 'events')
    issue = getattr(bili, 'calendar_warnings', {}).get(game) or issue
    posts = bili.store.rows(game, uid, days=45, limit=1000)
    report = inspect_calendar(
        snap.payload or [], snap.version, posts, state.get('calendar_check') or {}, datetime.now(timezone.utc),
        native_issue=issue if issue in (DROP, OLDER) else None,
        primary_version=getattr(bili, 'calendar_versions', {}).get(game))
    bili.store.set_state(game, uid, calendar_check=report)


def calendar_health(public, game):
    """Admin read is cheap and does not trigger processing, a poll or a retry."""
    report = {}
    bili = getattr(public, 'bilibili', None)
    if bili and game in bili.sources:
        state = bili.store.state(game, bili.sources[game])
        report = state.get('calendar_check') or {}
        if state.get('status') == 'error':
            report = {**report, 'issues': [*(report.get('issues') or []), 'B 站采集失败，等待下轮重试']}
    issues = list(report.get('issues') or [])
    poll = public.snapshots.get_poll_status(game, 'events') or {}
    if poll.get('state') == 'error':
        issues.append(poll.get('error') if poll.get('error') in (DROP, OLDER) else '原生日历采集失败')
    return dict(state='warning' if issues else 'ok' if report else 'unknown',
                issues=list(dict.fromkeys(issues)), checked_at=report.get('checked_at') or poll.get('last_attempt_at'),
                recovery=report.get('recovery'))

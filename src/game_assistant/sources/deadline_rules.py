"""Read-only deadline resolution for the already selected public calendar."""
from datetime import datetime, timedelta
import re

from game_assistant.event_calendar import BEIJING_TZ as BJ
from game_assistant.version_calendar import maintenance
from .endfield_notice import MAINTENANCE_NOTICE, VERSION_POST, maintenance_window


def _stamp(value):
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return stamp.astimezone(BJ) if stamp.tzinfo else stamp.replace(tzinfo=BJ)


def _minute(value):
    """A date alone is not evidence for a midnight deadline."""
    return _stamp(value) if value and re.search(r'[T ]\d\d:\d\d', str(value)) else None


def _start(row):
    return _stamp(row.get('start_at') or row.get('start_date'))


def _usable(row):
    return not (row.get('source_stale') or row.get('end_estimated') or
                row.get('end_precision') == 'estimated' or row.get('permanent'))


def _patch_windows(game, articles):
    """Collect patch transitions only. Routine outages are not version changes."""
    windows = {}
    for post in articles:
        title = str(post.get('title') or '')
        if game == 'endfield':
            match = VERSION_POST.search(title) or MAINTENANCE_NOTICE.search(title)
            window = maintenance_window(post) if match else None
            if window:
                windows.setdefault(match[1], set()).add(window[0])
        else:
            match = re.search(r'(\d+\.\d+)\s*版本.*(?:更新公告|更新维护|内容说明|维护更新)', title)
            if match:
                stamp, precision = maintenance(post)
                if stamp and precision == 'minute':
                    windows.setdefault(match[1], set()).add(stamp)
    # Conflicting sources do not establish a timestamp.
    return {key: next(iter(values)) for key, values in windows.items() if len(values) == 1}


def _boundary(game, rows, meta, articles, now):
    exact = _minute(meta.get('end_at'))
    if exact and _usable(meta) and meta.get('end_precision') != 'day':
        return exact, False, '版本公告已明确维护边界'
    version = meta.get('id')
    windows = _patch_windows(game, articles)
    start = windows.get(version) or _start(meta)
    if not start:
        start = min(filter(None, map(_start, rows)), default=None)
    if not start:
        return None
    later = [stamp for key, stamp in windows.items()
             if key != version and stamp.date() > start.date() and stamp - start <= timedelta(days=90)]
    if later:
        return min(later), False, '下一版本官方更新维护开始时间'
    if meta.get('end_date') or meta.get('source_stale'):
        return None

    # Prefer this patch's actual recurring schedule to inferred cadence.
    if game == 'endfield':
        supply = {_minute(row.get('end_at')) for row in rows
                  if row.get('name') == '理智补给' and _usable(row)}
        supply = sorted(stamp for stamp in supply if stamp and start < stamp <= start + timedelta(days=70))
        if len(supply) >= 2 and supply[-1] > now and (supply[-1] - start).days >= 28:
            return supply[-1], True, '参考本版多期理智补给的最后截止时间预计，等待官方维护公告'

    # Use actual maintenance timestamps, never a hard-coded cycle or midnight.
    if version not in windows:
        return None
    starts = sorted({s for s in windows.values() if s <= start})
    if len(starts) >= 3:
        previous, recent = starts[-2] - starts[-3], starts[-1] - starts[-2]
        if previous == recent and not recent.seconds and 21 <= recent.days <= 70 and start + recent > now:
            return start + recent, True, f'按连续两次版本维护间隔（{recent.days} 天）预计，等待官方公告'
    return None


def _apply(row, boundary):
    if not boundary:
        return row
    end, estimated, reason = boundary
    start = _start(row)
    if start and end <= start:
        return row
    return {**row, 'end_at': end.isoformat(), 'end_date': end.date().isoformat(),
            'end_precision': 'estimated' if estimated else row.get('end_precision') if row.get('end_precision') in ('version_end','dependent') else 'minute',
            'end_estimated': estimated, 'end_basis': reason}


def _linked(row, pools, evidence):
    text = str(row.get('end_text') or '')
    direct = re.search(r'于「([^」]+)」(特殊|特许|重构)寻访后结束', text)
    counted = re.search(r'于(\d{1,2})次「特许寻访」后结束', text)
    anchor = re.search(r'从「([^」]+)」起计算', str(row.get('time_text') or '') + text)
    if direct:
        matches = [p for p in pools if p.get('name') == direct[1]]
        if len(matches) != 1 or any(f'「{direct[1]}」{kind}寻访' in evidence
                                   for kind in ('特殊', '特许', '重构') if kind != direct[2]):
            return None
        target = matches[0]
        basis = f'按公告关联的「{direct[1]}」{direct[2]}寻访截止'
    elif counted and anchor and int(counted[1]):
        count = int(counted[1])
        eligible = {}
        for pool in pools:
            name, start = pool.get('name'), _start(pool)
            if not name or not start or f'「{name}」特许寻访' not in evidence:
                continue
            if pool.get('source_stale') or any(f'「{name}」{kind}寻访' in evidence for kind in ('特殊', '重构')):
                return None
            if name in eligible and (_start(eligible[name]), eligible[name].get('end_at')) != (start, pool.get('end_at')):
                return None
            eligible[name] = pool
        if anchor[1] not in eligible:
            return None
        first = _start(eligible[anchor[1]])
        sequence = sorted((p for p in eligible.values() if _start(p) >= first), key=_start)
        if len(sequence) < count or len({_start(p) for p in sequence}) != len(sequence):
            return None
        target = sequence[count-1]
        basis = f'从「{anchor[1]}」起第 {count} 次特许寻访「{target["name"]}」截止'
    else:
        return None
    end = _minute(target.get('end_at'))
    if not end or target.get('source_stale'):
        return None
    estimated = not _usable(target)
    if estimated:
        basis += '（预计，' + (target.get('end_basis') or '所关联寻访结束时间尚未确认') + '）'
    return end, estimated, basis


def resolve_deadlines(game, rows, meta, articles, now):
    """Preserve original conditions and source dates. Do not alter the stored snapshot."""
    meta = meta or {}
    version = meta.get('id')
    articles = [p for p in articles or [] if isinstance(p, dict)
                and not p.get('source_stale') and p.get('decision') != 'excluded'
                and p.get('content_status') not in ('error', 'stale', 'unavailable')
                and (_stamp(p.get('published_at')) or now) <= now]
    def relevant(row):
        return not version or not row.get('version') or row['version'] == version
    def open_end(row):
        return relevant(row) and not (row.get('end_at') or row.get('end_date') or row.get('permanent')
                                     or row.get('end_precision') == 'permanent')
    def follows_patch(row):
        return row.get('end_precision') == 'version_end' or bool(re.search(
            r'版本更新维护前|版本结束(?!后)|版本期间', str(row.get('end_text') or row.get('time_text') or '')))
    result = list(rows)
    pending = [i for i, row in enumerate(rows) if open_end(row) and follows_patch(row)
               and row.get('end_precision') != 'dependent']
    if pending:
        boundary = _boundary(game, [r for r in rows if relevant(r)], meta, articles, now)
        for index in pending:
            result[index] = _apply(rows[index], boundary)
    if game == 'endfield':
        pools = [r for r in result if r.get('category') == '角色寻访']
        evidence = '\n'.join([*(str(p.get('title') or '') + '\n' + str(p.get('body') or '') for p in articles),
                              *(str(p.get('source_title') or '') for p in pools)])
        for i, row in enumerate(result):
            if open_end(row) and row.get('end_precision') == 'dependent':
                result[i] = _apply(row, _linked(row, pools, evidence))
    return result

"""User-owned draw records. Nothing in here contacts a game or opens a login."""
import hashlib
import json
import re
import sqlite3
import unicodedata
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from heapq import nlargest
from uuid import uuid4

from .adapters.base import BaseGameAdapter
from .models import Capability, FetchResult

GAMES = {'arknights': ('明日方舟', 6), 'star_rail': ('崩坏：星穹铁道', 5)}
MAX_BODY = 8 * 1024 * 1024
LOCAL = 'local'
FIELDS = {'id', 'pool', 'banner', 'name', 'rank', 'time', 'order'}
OPTIONAL = {'bannerId', 'itemId', 'kind', 'isNew'}


class ArchiveError(Exception):
    def __init__(self, message='记录格式有误，请检查文件和游戏类型', status=400):
        super().__init__(message)
        self.status = status


def _json(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def _matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value, re.ASCII) is not None


def _text(value, size=128):
    return (isinstance(value, str) and 0 < len(value) <= size and value.strip() == value and
            value.isprintable() and not re.search(
                r'://|\bwww\.|(?:authkey|token|cookie|session[_-]?id|authorization|password|api[_-]?key)\s*[:=]',
                unicodedata.normalize('NFKC', value), re.I))


def _number(value, low, high):
    return type(value) is int and low <= value <= high


def _record(game, row):
    if not isinstance(row, dict) or not FIELDS <= row.keys() <= FIELDS | OPTIONAL:
        return False
    if not all(_text(row[k]) for k in ('name', 'banner', 'kind', 'itemId', 'bannerId') if k in row):
        return False
    if 'isNew' in row and type(row['isNew']) is not bool:
        return False
    if not _matches(row['time'], r'20\d\d-\d\d-\d\d \d\d:\d\d:\d\d'):
        return False
    try:
        datetime.fromisoformat(row['time'])
    except ValueError:
        return False
    if row['rank'] is not None and not _number(row['rank'], 3, GAMES[game][1]):
        return False
    if not _number(row['order'], 0, 999999) or not _matches(row['id'], r'[\w.:-]{1,160}'):
        return False
    if row['id'].startswith('manual:') and row['order'] > 9:
        return False
    if game == 'arknights':
        return _matches(row['pool'], r'normal|classic|other:[\w.:-]{1,84}')
    return (_matches(row['pool'], r'1|2|11|12|21|22') and
            (_matches(row['id'], r'\d{1,19}') and row['order'] == 0 or row['id'].startswith('manual:')))


def _plan(data):
    amounts = {'goal', 'currency', 'tickets', 'extra', 'income'}
    if (not isinstance(data, dict) or set(data) != amounts | {'target'} or
            not all(_number(data[k], 1 if k == 'goal' else 0, 100000000) for k in amounts) or
            not (data['target'] == '' or _text(data['target'], 40))):
        raise ArchiveError('请填写有效目标和非负整数余额')


def _order(row):
    # Keep full decimal identifiers (often larger than JavaScript's safe integer).
    return row['time'], row['order'], len(row['id']), row['id']


def _merge(game, current, rows):
    by_id = {r['id']: r for r in current}
    # Arknights has no universal ledger ID. A relabelled banner must not turn
    # an existing position within a ten-pull into a second draw. Manual
    # positions are also unique, while official rail IDs alone define order.
    def slot(row):
        if game == 'arknights' or row['id'].startswith('manual:'):
            return row['time'], row['order']
        return None
    by_slot = {slot(r): r for r in current if slot(r) is not None}
    # Records transcribed from the screen have no official ID. A later export of
    # the same second must not silently double the count or collapse a ten-pull.
    sources = {}
    def source(row):
        if row['id'].startswith('manual:'):
            return 'manual'
        if game == 'arknights':
            # A millisecond export without a banner ID can end in .000. The
            # parser marks those IDs, since order alone looks like a screen row.
            return 'precise' if row['order'] >= 1000 or 'bannerId' in row or row['id'].endswith(':ms') else 'screen'
        return 'export'

    def compatible(a, b):
        # Equal Arknights rows in the same slot are one draw at any precision,
        # including .000 rows archived before they were marked.
        return ((source(a) == 'manual') == (source(b) == 'manual') and
                all(a[k] == b[k] for k in (a.keys() & b.keys()) - {'id'}))

    # Decide about an ID before labelling any of its copies as an addition.
    # Two exports may disagree on its timestamp. Skipping only the latter
    # second in the preview would then accept the first version by accident.
    incoming, disputed = {}, set()
    for index, row in enumerate(rows, 1):
        if not _record(game, row):
            raise ArchiveError(f'第 {index} 抽的格式有误，请检查名称、星级、卡池和时间')
        prior = incoming.get(row['id'])
        if prior is None:
            incoming[row['id']] = row
        elif not compatible(prior, row):
            disputed.add(row['id'])
        else:
            # Optional metadata may be missing in the first copy.
            incoming[row['id']] = prior | row
    for row in current:
        sources[row['time']] = source(row)
    duplicates = 0
    added_rows = []
    conflict_rows = []
    for index, row in enumerate(rows, 1):
        if row['id'] in disputed:
            conflict_rows.append(index)
            continue
        previous = by_id.get(row['id']) or by_slot.get(slot(row))
        if previous is not None:
            # Missing optional metadata across two export formats is fine.
            # Never replace a stored record or silently change its rarity.
            if compatible(previous, row):
                duplicates += 1
            else:
                conflict_rows.append(index)
        elif row['time'] in sources and sources[row['time']] != source(row):
            conflict_rows.append(index)
        else:
            by_id[row['id']] = row
            if slot(row) is not None:
                by_slot[slot(row)] = row
            sources[row['time']] = source(row)
            added_rows.append(index)
    if len(by_id) > 30000:
        raise ArchiveError('每个 UID 最多归档 30000 抽', 413)
    result = dict(added=len(added_rows), duplicates=duplicates, conflicts=len(conflict_rows))
    if added_rows:
        # In a newly exported file the first rows may be old. Show the user
        # actual additions, keeping large decimal IDs intact for same-time ties.
        result['added_sample'] = nlargest(3, added_rows, key=lambda i: _order(rows[i-1]))
    if conflict_rows:
        # One-based input offsets only. No stored draw is disclosed in a preview.
        result['conflict_rows'] = conflict_rows
    return sorted(by_id.values(), key=_order), result


class DrawArchive:
    """One versioned row per profile. Stored alongside the corresponding snapshot
    database so the existing SQLite backup also includes these private records."""
    def __init__(self, path):
        self.path = path

    @contextmanager
    def connection(self, write=False):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            if write:
                db.execute('BEGIN IMMEDIATE')
            elif not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='draw_archive'").fetchone():
                # Opening the dashboard must not change an older installation's schema.
                yield None
                return
            if not write:
                yield db
                return
            db.execute("""CREATE TABLE IF NOT EXISTS draw_archive (
                owner TEXT NOT NULL, game TEXT NOT NULL, uid TEXT NOT NULL, timezone INTEGER NOT NULL,
                revision TEXT NOT NULL, updated_at TEXT NOT NULL, total INTEGER NOT NULL,
                high INTEGER NOT NULL, latest TEXT NOT NULL, records TEXT NOT NULL, plan TEXT,
                PRIMARY KEY(owner,game,uid))""")
            yield db

    def profiles(self, owner, game):
        with self.connection() as db:
            if db is None:
                return []
            return [dict(row) for row in db.execute(
                'SELECT uid,timezone,updated_at,total,high,latest FROM draw_archive '
                'WHERE owner=? AND game=? ORDER BY updated_at DESC, uid', (owner, game))]

    def summary(self, game):
        profiles = self.profiles(LOCAL, game)
        row = profiles[0] if profiles else {}
        return dict(schema_version=1, profiles=len(profiles), total=row.get('total', 0),
                    high=row.get('high', 0), latest=row.get('latest'), updated_at=row.get('updated_at'))

    @staticmethod
    def _get(db, key):
        if db is None:
            return None
        row = db.execute('SELECT uid,timezone,revision,updated_at,records,plan FROM draw_archive '
                         'WHERE owner=? AND game=? AND uid=?', key).fetchone()
        if row is not None:
            return {**row, 'records': json.loads(row['records']), 'plan': json.loads(row['plan'] or 'null')}
        return None

    def profile(self, owner, game, uid):
        with self.connection() as db:
            result = self._get(db, (owner, game, uid))
        if not result:
            raise ArchiveError('没有找到这个 UID 的档案', 404)
        return result

    def change(self, owner, game, action, data):
        uid = data.get('uid')
        if not _matches(uid, r'\d{1,20}'):
            raise ArchiveError('请填写正确的游戏 UID')
        key = (owner, game, uid)
        now = datetime.now(timezone.utc).isoformat()
        revision = uuid4().hex
        if action in ('plan', 'delete'):
            if set(data) != ({'uid', 'revision', 'plan'} if action == 'plan' else {'uid', 'revision'}):
                raise ArchiveError()
            with self.connection(write=True) as db:
                current = self._get(db, key)
                if current is None:
                    raise ArchiveError('请先导入这个 UID 的记录', 404)
                if data['revision'] != current['revision']:
                    raise ArchiveError('档案已变化，请重新加载', 409)
                if action == 'delete':
                    db.execute('DELETE FROM draw_archive WHERE owner=? AND game=? AND uid=?', key)
                else:
                    _plan(data['plan'])
                    db.execute('UPDATE draw_archive SET plan=?,revision=? WHERE owner=? AND game=? AND uid=?',
                               (_json(data['plan']), revision, *key))
                return {'ok': True, 'revision': revision}
        if action not in ('preview', 'import'):
            raise ArchiveError('操作不存在', 404)
        rows, zone = data.get('records'), data.get('timezone')
        if (set(data) - {'uid', 'timezone', 'records', 'preview_id', 'plan'} or
                not isinstance(rows, list) or not 1 <= len(rows) <= 30000 or
                not _number(zone, -12, 14) or (game == 'arknights' and zone != 8)):
            raise ArchiveError()
        if data.get('plan') is not None:
            _plan(data['plan'])
        with self.connection(write=action == 'import') as db:
            current = self._get(db, key)
            if current and current['timezone'] != zone:
                raise ArchiveError('两份记录的时区不同，请先核对 UID 和服务器时间', 409)
            records, result = _merge(game, current['records'] if current else [], rows)
            packed = _json(records)
            if len(packed.encode()) > MAX_BODY - 4096:
                raise ArchiveError('合并后超出单个档案的备份容量', 413)
            proof = _json([key, zone, current and current['revision'], rows, data.get('plan')])
            result['preview_id'] = hashlib.sha256(proof.encode()).hexdigest()
            if action == 'preview':
                return result
            if not isinstance(data.get('preview_id'), str) or data['preview_id'] != result['preview_id']:
                raise ArchiveError('导入内容或档案已变化，请重新预览', 409)
            if result['conflicts']:
                raise ArchiveError('存在冲突记录，请核对来源和时间后重试', 409)
            if result['added']:
                if not current and db.execute('SELECT COUNT(*) FROM draw_archive WHERE owner=? AND game=?',
                                              (owner, game)).fetchone()[0] >= 20:
                    raise ArchiveError('每款游戏最多保存 20 个 UID')
                high = sum(r['rank'] == GAMES[game][1] for r in records)
                # An imported backup may initialize a plan, never replace an existing one.
                plan = current['plan'] if current else data.get('plan')
                db.execute('INSERT OR REPLACE INTO draw_archive VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                           (*key, zone, revision, now, len(records), high, records[-1]['time'], packed, _json(plan)))
            return result


class ArchiveAdapter(BaseGameAdapter):
    section = 'mobile'
    manual_only = True
    capabilities = [Capability.GACHA]

    def __init__(self, game, path):
        self.game_id = game
        self.display_name = GAMES[game][0]
        self.archive = DrawArchive(path)

    async def fetch_gacha(self):
        from starlette.concurrency import run_in_threadpool
        summary = await run_in_threadpool(self.archive.summary, self.game_id)
        return FetchResult(ok=True, payload=summary)

"""Translate explicitly assigned local profiles into the shared cloud archive."""
from collections import Counter
from datetime import datetime, timedelta
from functools import lru_cache
import json
import re

from game_assistant.draw_archive import ArchiveError, DrawArchive, GAMES, LOCAL, MAX_BODY, _json, _order


ARCHIVE = 'draw_archive'
COLUMNS = ('owner', 'game', 'uid', 'timezone', 'revision', 'updated_at', 'total', 'high', 'latest', 'records', 'plan')
KEY = COLUMNS[:3]


def dataset(identity, database, item):
    if set(item) != {'database', 'kind', 'owner', 'game', 'uid', 'user_id'}:
        raise ValueError('invalid_archive_mapping')
    user, game, uid = item['user_id'], item['game'], item['uid']
    if (item['owner'] != LOCAL or game not in GAMES or not isinstance(uid, str)
            or not re.fullmatch(r'[0-9]{1,20}', uid)
            or not isinstance(user, str) or not user.strip() or user == LOCAL
            or not identity.execute('SELECT 1 FROM users WHERE user_id=? AND disabled_at IS NULL', (user,)).fetchone()):
        raise ValueError('invalid_archive_mapping')
    # All profiles share one destination table. Its primary key already includes the owner.
    return dict(database=database, kind=ARCHIVE, scope=None, game=game, uid=uid, user_id=user)


def _schema(db):
    return tuple(tuple(row) for row in db.execute('PRAGMA table_xinfo(draw_archive)'))


@lru_cache(maxsize=1)
def _expected_schema():
    with DrawArchive(':memory:').connection(write=True) as db:
        return _schema(db)


def valid_schema(db):
    # Check even an empty table, including hidden columns that table_info would omit.
    return _schema(db) == _expected_schema()


def checked_row(row, user_id):
    """Only the owner changes. Validate all remaining data before copying any of it."""
    owner, game, uid, zone, revision, updated, total, high, latest, raw, plan = row
    if (owner != LOCAL or not re.fullmatch(r'[0-9a-f]{32}', revision)
            or not isinstance(raw, str) or len(raw.encode()) > MAX_BODY
            or plan is not None and (not isinstance(plan, str) or len(plan.encode()) > 4096)):
        raise ValueError('invalid_archive_metadata')
    timestamp = datetime.fromisoformat(updated)
    if timestamp.utcoffset() != timedelta(0) or timestamp.isoformat() != updated:
        raise ValueError('invalid_archive_timestamp')
    try:
        draws = json.loads(raw)
        budget = json.loads(plan) if plan is not None else None
        preview = DrawArchive(':memory:').change(user_id, game, 'preview', dict(
            uid=uid, timezone=zone, records=draws, plan=budget))
    except (ArchiveError, RecursionError) as exc:
        raise ValueError('invalid_archive_payload') from exc
    # Stored JSON is canonical. Reject duplicate keys, changed ordering, repeated draws,
    # conflicting draws and summaries that no longer describe the stored history.
    if (preview['added'] != len(draws) or total != len(draws)
            or high != sum(draw['rank'] == GAMES[game][1] for draw in draws)
            or latest != draws[-1]['time'] or _json(sorted(draws, key=_order)) != raw
            or plan is not None and _json(budget) != plan):
        raise ValueError('inconsistent_archive')
    return (user_id, *row[1:])


def check_targets(keys, issue):
    owners = {}
    counts = Counter()
    for user, game, uid in keys:
        if owners.setdefault((game, uid), user) != user:
            issue('ambiguous_owner', table=ARCHIVE)
        counts[user, game] += 1
        if counts[user, game] > 20:
            issue('archive_profile_limit', table=ARCHIVE)

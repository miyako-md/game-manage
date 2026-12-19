import json
import sqlite3
import threading
from datetime import datetime, timezone

from game_assistant.models import FetchResult
from game_assistant.wuwa_history import WuwaHistory


class SnapshotStore:
    def __init__(self, db_path: str):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._ensure_schema()
        self.wuwa_history = WuwaHistory(self._conn, self._lock)

    def _ensure_schema(self) -> None:
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS snapshots ("
                " game_id TEXT NOT NULL, capability TEXT NOT NULL,"
                " payload TEXT NOT NULL, fetched_at TEXT NOT NULL,"
                " PRIMARY KEY (game_id, capability))"
            )
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS poll_status ("
                " game_id TEXT NOT NULL, capability TEXT NOT NULL, state TEXT NOT NULL,"
                " last_attempt_at TEXT NOT NULL, last_success_at TEXT,"
                " consecutive_failures INTEGER NOT NULL, error TEXT, error_kind TEXT,"
                " PRIMARY KEY (game_id, capability))"
            )
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS scoped_snapshots ("
                " user_id TEXT NOT NULL, account_id TEXT NOT NULL, role_id TEXT NOT NULL,"
                " capability TEXT NOT NULL, payload TEXT NOT NULL, fetched_at TEXT NOT NULL,"
                " grant_version INTEGER NOT NULL CHECK(grant_version > 0),"
                " PRIMARY KEY(user_id, account_id, role_id, capability))")
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS scoped_poll_status ("
                " user_id TEXT NOT NULL, account_id TEXT NOT NULL, role_id TEXT NOT NULL,"
                " capability TEXT NOT NULL, status TEXT NOT NULL, grant_version INTEGER NOT NULL,"
                " PRIMARY KEY(user_id, account_id, role_id, capability))")
            self._conn.commit()

    def _has_calendar_corrections(self):
        return self._conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='calendar_corrections'").fetchone()

    def calendar_corrections(self, game):
        with self._lock:
            if not self._has_calendar_corrections():
                return {}
            return dict(self._conn.execute(
                "SELECT event_key,end_at FROM calendar_corrections WHERE game=?", (game,)))

    def set_calendar_correction(self, game, key, end):
        with self._lock, self._conn:
            if end is None:
                if not self._has_calendar_corrections():
                    return
                self._conn.execute("DELETE FROM calendar_corrections WHERE game=? AND event_key=?", (game,key))
            else:
                # Keep local and legacy migration inputs unchanged until an admin writes.
                self._conn.execute(
                    "CREATE TABLE IF NOT EXISTS calendar_corrections ("
                    "game TEXT NOT NULL, event_key TEXT NOT NULL, end_at TEXT NOT NULL,"
                    "PRIMARY KEY(game,event_key))")
                self._conn.execute("INSERT OR REPLACE INTO calendar_corrections VALUES(?,?,?)", (game,key,end))

    def record_poll(self, game_id: str, capability: str, result: FetchResult,
                    now: datetime | None = None) -> dict:
        """Record an attempt independently of the last usable snapshot."""
        instant = now or datetime.now(timezone.utc)
        if instant.tzinfo is None:
            instant = instant.replace(tzinfo=timezone.utc)
        attempted = instant.astimezone(timezone.utc).isoformat()
        kind = None if result.ok else result.error_kind
        state = 'ok' if result.ok else kind if kind in (
            'offline', 'unconfigured', 'auth_expired') else 'error'
        with self._lock:
            previous = self._conn.execute(
                "SELECT last_success_at, consecutive_failures FROM poll_status"
                " WHERE game_id = ? AND capability = ?", (game_id, capability)).fetchone()
            last_success = previous[0] if previous else None
            if last_success is None:
                snapshot = self._conn.execute(
                    "SELECT fetched_at FROM snapshots WHERE game_id = ? AND capability = ?",
                    (game_id, capability)).fetchone()
                last_success = snapshot[0] if snapshot else None
            failures = 0 if state in ('ok', 'offline', 'unconfigured') else (
                (previous[1] if previous else 0) + 1)
            status = dict(game_id=game_id, capability=capability, state=state,
                last_attempt_at=attempted, last_success_at=attempted if result.ok else last_success,
                consecutive_failures=failures, error=None if result.ok else result.error,
                error_kind=kind)
            self._conn.execute(
                "INSERT INTO poll_status VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(game_id, capability) DO UPDATE SET"
                " state=excluded.state, last_attempt_at=excluded.last_attempt_at,"
                " last_success_at=excluded.last_success_at, consecutive_failures=excluded.consecutive_failures,"
                " error=excluded.error, error_kind=excluded.error_kind", tuple(status.values()))
            self._conn.commit()
        return status

    def get_poll_status(self, game_id: str, capability: str) -> dict | None:
        return next((s for s in self.list_poll_status(game_id)
                     if s['capability'] == capability), None)

    def list_poll_status(self, game_id: str | None = None) -> list[dict]:
        columns = ('game_id', 'capability', 'state', 'last_attempt_at',
                   'last_success_at', 'consecutive_failures', 'error', 'error_kind')
        query = 'SELECT ' + ', '.join(columns) + ' FROM poll_status'
        args = ()
        if game_id is not None:
            query += ' WHERE game_id = ?'
            args = (game_id,)
        query += ' ORDER BY game_id, capability'
        with self._lock:
            rows = self._conn.execute(query, args).fetchall()
        return [dict(zip(columns, row)) for row in rows]

    def save(self, game_id: str, capability: str, payload_json: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO snapshots (game_id, capability, payload, fetched_at)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT(game_id, capability) DO UPDATE SET"
                " payload = excluded.payload, fetched_at = excluded.fetched_at",
                (game_id, capability, payload_json,
                 datetime.now(timezone.utc).isoformat()),
            )
            self._conn.commit()
        if game_id == 'wuthering_waves' and capability in ('combat', 'roles'):
            self.wuwa_history.capture(capability, json.loads(payload_json))

    def get(self, game_id: str, capability: str) -> dict | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload, fetched_at FROM snapshots"
                " WHERE game_id = ? AND capability = ?",
                (game_id, capability),
            ).fetchone()
        return {"payload": row[0], "fetched_at": row[1]} if row else None

    # 'esports' is the removed League of Legends feed: rows left in old databases stay public, never private.
    _PUBLIC_CAPABILITIES = ('announcement', 'events', 'news', 'teams', 'esports')

    def _private_clause(self):
        marks = ','.join('?' for _ in self._PUBLIC_CAPABILITIES)
        return f"capability NOT IN ({marks})", self._PUBLIC_CAPABILITIES

    def export_private(self, game_id: str):
        clause, public = self._private_clause()
        with self._lock:
            snapshots = self._conn.execute(
                f"SELECT capability, payload, fetched_at FROM snapshots WHERE game_id = ? AND {clause}",
                (game_id, *public)).fetchall()
            status = self._conn.execute(
                "SELECT capability, state, last_attempt_at, last_success_at, consecutive_failures, error, error_kind"
                f" FROM poll_status WHERE game_id = ? AND {clause}",
                (game_id, *public)).fetchall()
        return snapshots, status

    def restore_private(self, game_id: str, backup) -> None:
        snapshots, status = backup
        with self._lock:
            for capability, payload, fetched_at in snapshots:
                self._conn.execute(
                    "INSERT INTO snapshots (game_id, capability, payload, fetched_at) VALUES (?, ?, ?, ?)"
                    " ON CONFLICT(game_id, capability) DO UPDATE SET payload = excluded.payload,"
                    " fetched_at = excluded.fetched_at",
                    (game_id, capability, payload, fetched_at))
            for row in status:
                self._conn.execute(
                    "INSERT INTO poll_status VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
                    " ON CONFLICT(game_id, capability) DO UPDATE SET"
                    " state=excluded.state, last_attempt_at=excluded.last_attempt_at,"
                    " last_success_at=excluded.last_success_at,"
                    " consecutive_failures=excluded.consecutive_failures,"
                    " error=excluded.error, error_kind=excluded.error_kind",
                    (game_id, *row))
            self._conn.commit()

    def clear_private(self, game_id: str) -> None:
        """Account switching must never display the previous account's data."""
        clause, public = self._private_clause()
        with self._lock:
            self._conn.execute(
                f"DELETE FROM snapshots WHERE game_id = ? AND {clause}",
                (game_id, *public))
            self._conn.execute(
                f"DELETE FROM poll_status WHERE game_id = ? AND {clause}",
                (game_id, *public))
            self._conn.commit()


    def save_scoped(self, scope, capability, payload_json, grant_version):
        from .private_data import validate_scope
        key = validate_scope(scope)
        if not isinstance(capability, str) or not capability:
            raise ValueError('A capability is required')
        if type(grant_version) is not int or grant_version < 1:
            raise ValueError('A positive grant version is required')
        json.loads(payload_json)
        with self._lock:
            self._conn.execute(
                'INSERT INTO scoped_snapshots VALUES(?,?,?,?,?,?,?) '
                'ON CONFLICT(user_id,account_id,role_id,capability) DO UPDATE SET '
                'payload=excluded.payload,fetched_at=excluded.fetched_at,grant_version=excluded.grant_version',
                (*key, capability, payload_json, datetime.now(timezone.utc).isoformat(), grant_version))
            self._conn.commit()

    def get_scoped(self, scope, capability, *, grant_version=None, minimum_version=None):
        from .private_data import validate_scope
        key = validate_scope(scope)
        with self._lock:
            row = self._conn.execute(
                'SELECT payload,fetched_at,grant_version FROM scoped_snapshots '
                'WHERE user_id=? AND account_id=? AND role_id=? AND capability=?',
                (*key,capability)).fetchone()
        if row is None or (grant_version is not None and not (minimum_version or grant_version) <= row[2] <= grant_version):
            return None
        return dict(payload=row[0],fetched_at=row[1],grant_version=row[2])

    def clear_scoped(self, scope):
        from .private_data import validate_scope
        key = validate_scope(scope)
        with self._lock:
            for table in ('scoped_snapshots','scoped_poll_status'):
                self._conn.execute('DELETE FROM '+table+' WHERE user_id=? AND account_id=? AND role_id=?',key)
            self._conn.commit()

    def record_poll_scoped(self, scope, capability, result, grant_version, now=None):
        from .private_data import validate_scope
        key = validate_scope(scope)
        if type(grant_version) is not int or grant_version < 1:
            raise ValueError('A positive grant version is required')
        attempted=(now or datetime.now(timezone.utc)).isoformat()
        with self._lock:
            row=self._conn.execute('SELECT status,grant_version FROM scoped_poll_status '
                'WHERE user_id=? AND account_id=? AND role_id=? AND capability=?',(*key,capability)).fetchone()
            previous=json.loads(row[0]) if row and row[1]==grant_version else {}
            if not previous.get('last_success_at'):
                snapshot=self._conn.execute('SELECT fetched_at FROM scoped_snapshots '
                    'WHERE user_id=? AND account_id=? AND role_id=? AND capability=? AND grant_version=?',
                    (*key,capability,grant_version)).fetchone()
                if snapshot:
                    previous['last_success_at']=snapshot[0]
            kind=None if result.ok else result.error_kind
            state='ok' if result.ok else kind if kind in ('offline','unconfigured','auth_expired') else 'error'
            status=dict(capability=capability,state=state,last_attempt_at=attempted,
                last_success_at=attempted if result.ok else previous.get('last_success_at'),
                consecutive_failures=0 if state in ('ok','offline','unconfigured') else previous.get('consecutive_failures',0)+1,
                error=None if result.ok else result.error,error_kind=kind,
                # Upstream HTTP status (e.g. 429). An ok poll may carry one when
                # part of a multi-request capability failed.
                error_code=result.error_code)
            self._conn.execute('INSERT INTO scoped_poll_status VALUES(?,?,?,?,?,?) '
                'ON CONFLICT(user_id,account_id,role_id,capability) DO UPDATE SET '
                'status=excluded.status,grant_version=excluded.grant_version',
                (*key,capability,json.dumps(status,ensure_ascii=False),grant_version))
            self._conn.commit()
        return status

    def get_poll_status_scoped(self, scope, capability, *, grant_version=None, minimum_version=None):
        from .private_data import validate_scope
        key = validate_scope(scope)
        with self._lock:
            row=self._conn.execute('SELECT status,grant_version FROM scoped_poll_status '
                'WHERE user_id=? AND account_id=? AND role_id=? AND capability=?',(*key,capability)).fetchone()
        return json.loads(row[0]) if row and (grant_version is None or (minimum_version or grant_version) <= row[1] <= grant_version) else None

"""Persistent isolated delivery claims and authenticated website inbox."""
import hashlib
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from .reminder_policy import ReminderRule, SHANGHAI, in_quiet_time, stamina_candidates
from .accounts.store import AccountNotFoundError


class ReminderStore:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), timeout=10, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS reminder_rules(
                user_id TEXT, account_id TEXT, role_id TEXT, body TEXT NOT NULL,
                PRIMARY KEY(user_id,account_id,role_id));
            CREATE TABLE IF NOT EXISTS reminder_delivery(
                user_id TEXT, account_id TEXT, role_id TEXT, rule TEXT, target TEXT,
                lease TEXT, lease_until REAL, attempted_at REAL, last_success REAL,
                success_day TEXT, success_count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(user_id,account_id,role_id,rule,target));
            CREATE TABLE IF NOT EXISTS reminder_inbox(
                id INTEGER PRIMARY KEY, user_id TEXT, account_id TEXT, role_id TEXT,
                grant_version INTEGER, title TEXT, body TEXT, source_read_at TEXT, delivered_at TEXT);
            CREATE TABLE IF NOT EXISTS qq_draw_rules(
                user_id TEXT, account_id TEXT, role_id TEXT, body TEXT NOT NULL,
                link_id TEXT, grant_id TEXT, generation INTEGER,
                PRIMARY KEY(user_id,account_id,role_id));
            CREATE TABLE IF NOT EXISTS qq_draw_delivery(
                key TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL, deadline REAL NOT NULL,
                attempted REAL NOT NULL, attempts INTEGER NOT NULL, status TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS qq_group_settings(
                app_id TEXT, group_openid TEXT, body TEXT NOT NULL,
                PRIMARY KEY(app_id,group_openid));
            CREATE TABLE IF NOT EXISTS qq_group_limits(
                app_id TEXT, group_openid TEXT, window INTEGER, count INTEGER,
                PRIMARY KEY(app_id,group_openid));
            CREATE TABLE IF NOT EXISTS bot_notices(
                id INTEGER PRIMARY KEY, dedupe_key TEXT NOT NULL UNIQUE, kind TEXT NOT NULL,
                game_id TEXT NOT NULL, text TEXT NOT NULL, card TEXT,
                created_at REAL NOT NULL, expires_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending', sent_at REAL,
                attempts INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS bot_notice_seen(
                game_id TEXT NOT NULL, kind TEXT NOT NULL, item_key TEXT NOT NULL,
                first_seen_at REAL NOT NULL,
                PRIMARY KEY(game_id,kind,item_key));
        ''')

    @contextmanager
    def transaction(self):
        with self.lock:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                yield self.db
                self.db.commit()
            except BaseException:
                self.db.rollback()
                raise

    @staticmethod
    def scope_key(scope):
        return scope.user_id, scope.account_id, scope.role_id

    def get_rule(self, scope):
        with self.lock:
            row = self.db.execute('SELECT body FROM reminder_rules WHERE user_id=? AND account_id=? AND role_id=?', self.scope_key(scope)).fetchone()
        return ReminderRule.model_validate_json(row[0]) if row else ReminderRule()

    def set_rule(self, scope, rule):
        with self.transaction() as db:
            db.execute('INSERT INTO reminder_rules VALUES(?,?,?,?) ON CONFLICT(user_id,account_id,role_id) DO UPDATE SET body=excluded.body',
                       (*self.scope_key(scope), rule.model_dump_json(exclude_none=True)))

    def claim(self, scope, rule_name, target, policy, now, *, once=False):
        timestamp, day = now.timestamp(), now.astimezone(SHANGHAI).date().isoformat()
        key = (*self.scope_key(scope), rule_name, target)
        with self.transaction() as db:
            row = db.execute('SELECT * FROM reminder_delivery WHERE user_id=? AND account_id=? AND role_id=? AND rule=? AND target=?', key).fetchone()
            if row:
                if once and row['last_success'] is not None:
                    return None
                if row['lease_until'] is not None and row['lease_until'] > timestamp:
                    return None
                if row['attempted_at'] is not None and timestamp - row['attempted_at'] < policy.cooldown_seconds:
                    return None
                if row['success_day'] == day and row['success_count'] >= policy.daily_cap:
                    return None
            if once:
                # Expired deadlines cannot be re-issued. Bound retained keys
                # without changing the shared reminders database schema.
                db.execute("DELETE FROM reminder_delivery WHERE user_id=? AND account_id=? AND role_id=? "
                           "AND rule LIKE 'draw:%' AND CAST(target AS INTEGER)<=?",
                           (*self.scope_key(scope), int(timestamp * 1000)))
            lease = uuid.uuid4().hex
            db.execute('INSERT INTO reminder_delivery(user_id,account_id,role_id,rule,target,lease,lease_until,attempted_at) VALUES(?,?,?,?,?,?,?,?) '
                       'ON CONFLICT(user_id,account_id,role_id,rule,target) DO UPDATE SET lease=excluded.lease,lease_until=excluded.lease_until,attempted_at=excluded.attempted_at',
                       (*key, lease, timestamp + 300, timestamp))
            return lease

    def finish(self, lease, *, success, now, message=None, version=None):
        with self.transaction() as db:
            row = db.execute('SELECT * FROM reminder_delivery WHERE lease=? AND lease_until>=?', (lease, now.timestamp())).fetchone()
            if row is None:
                return False
            day = now.astimezone(SHANGHAI).date().isoformat()
            if success:
                count = row['success_count'] + 1 if row['success_day'] == day else 1
                db.execute('UPDATE reminder_delivery SET last_success=?,success_day=?,success_count=? WHERE lease=?', (now.timestamp(), day, count, lease))
                if message:
                    db.execute('INSERT INTO reminder_inbox(user_id,account_id,role_id,grant_version,title,body,source_read_at,delivered_at) VALUES(?,?,?,?,?,?,?,?)',
                        (row['user_id'], row['account_id'], row['role_id'], version, message['title'], message['body'], message['source_read_at'], now.isoformat()))
                    # Bounded history per role, independent of success counters.
                    db.execute('DELETE FROM reminder_inbox WHERE user_id=? AND account_id=? AND role_id=? AND id NOT IN '
                               '(SELECT id FROM reminder_inbox WHERE user_id=? AND account_id=? AND role_id=? ORDER BY id DESC LIMIT 100)',
                               (row['user_id'], row['account_id'], row['role_id']) * 2)
            db.execute('UPDATE reminder_delivery SET lease=NULL,lease_until=NULL WHERE lease=?', (lease,))
            return True

    def inbox(self, scope, version, *, minimum_version=None):
        with self.lock:
            return [dict(row) for row in self.db.execute('SELECT id,title,body,source_read_at,delivered_at FROM reminder_inbox '
                'WHERE user_id=? AND account_id=? AND role_id=? AND grant_version BETWEEN ? AND ? ORDER BY id DESC LIMIT 100',
                (*self.scope_key(scope), minimum_version if minimum_version is not None else version, version))]

    # Group bot notices: a shared queue pulled by the bot plugin (no personal rows).
    # Times are UTC epoch seconds; ``now`` is an aware datetime.

    def notice_seen(self, game_id, kind):
        with self.lock:
            return {row[0] for row in self.db.execute(
                'SELECT item_key FROM bot_notice_seen WHERE game_id=? AND kind=?', (game_id, kind))}

    def enqueue(self, *, now, seen=(), dedupe_key=None, kind=None, game_id=None, text=None, card=None, expires_at=None):
        """Record seen items and (optionally) one notice in a single transaction.

        ``seen`` is an iterable of (game_id, kind, item_key). A notice is queued
        only with a dedupe_key; an existing key is kept (INSERT OR IGNORE).
        Returns the new notice id, or None when nothing new was queued."""
        stamp = now.timestamp()
        with self.transaction() as db:
            db.executemany('INSERT OR IGNORE INTO bot_notice_seen VALUES(?,?,?,?)',
                           [(*item, stamp) for item in seen])
            if dedupe_key is None:
                return None
            cursor = db.execute('INSERT OR IGNORE INTO bot_notices(dedupe_key,kind,game_id,text,card,created_at,expires_at) '
                                'VALUES(?,?,?,?,?,?,?)', (dedupe_key, kind, game_id, text, card, stamp, expires_at.timestamp()))
            return cursor.lastrowid if cursor.rowcount else None

    def pending(self, limit, now):
        """Expire overdue notices, then return pending ones by id; each pull counts an attempt."""
        stamp = now.timestamp()
        with self.transaction() as db:
            db.execute("UPDATE bot_notices SET status='expired' WHERE status='pending' AND expires_at<=?", (stamp,))
            rows = [dict(row) for row in db.execute(
                "SELECT * FROM bot_notices WHERE status='pending' ORDER BY id LIMIT ?", (limit,))]
            db.executemany('UPDATE bot_notices SET attempts=attempts+1 WHERE id=?', [(row['id'],) for row in rows])
        for row in rows:
            row['attempts'] += 1
        return rows

    def ack(self, notice_id, now):
        """Idempotent: True for any existing notice (sent again or already expired), False if unknown."""
        with self.transaction() as db:
            db.execute("UPDATE bot_notices SET status='sent',sent_at=? WHERE id=? AND status='pending'", (now.timestamp(), notice_id))
            return db.execute('SELECT 1 FROM bot_notices WHERE id=?', (notice_id,)).fetchone() is not None

    def purge(self, now, older_than=30 * 86400):
        with self.transaction() as db:
            return db.execute("DELETE FROM bot_notices WHERE status IN ('sent','expired') AND created_at<?",
                              (now.timestamp() - older_than,)).rowcount

    def close(self):
        with self.lock:
            self.db.close()


class ScopedReminderService:
    def __init__(self, store, accounts, *, clock=None, snapshots=None):
        self.snapshots = snapshots
        self.store, self.accounts = store, accounts
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        accounts._listeners.append(self._grant_changed)

    def _grant_changed(self, user_id, grant_id):
        rows = self.accounts.connection.execute('SELECT a.account_id FROM accounts a JOIN grants g ON g.grant_id=a.grant_id '
            "WHERE a.user_id=? AND a.grant_id=? AND g.state LIKE 'revoked%'", (user_id, grant_id)).fetchall()
        for row in rows:
            with self.store.transaction() as db:
                for saved in db.execute('SELECT role_id,body FROM reminder_rules WHERE user_id=? AND account_id=?', (user_id,row[0])).fetchall():
                    rule = ReminderRule.model_validate_json(saved['body']).model_copy(update={'enabled':False, 'draw_deadline_hours':None})
                    db.execute('UPDATE reminder_rules SET body=? WHERE user_id=? AND account_id=? AND role_id=?',
                               (rule.model_dump_json(exclude_none=True),user_id,row[0],saved['role_id']))
                db.execute('UPDATE reminder_delivery SET lease=NULL,lease_until=NULL WHERE user_id=? AND account_id=?', (user_id,row[0]))

    def close(self):
        if self._grant_changed in self.accounts._listeners:
            self.accounts._listeners.remove(self._grant_changed)
        self.store.close()

    def get_rule(self, scope):
        self.accounts.describe(scope, active=False)
        return self.store.get_rule(scope)

    def set_rule(self, scope, rule):
        info = self.accounts.describe(scope, active=False)
        # A plan-only edit must not overwrite stamina/quiet settings. Older
        # clients that only know stamina must not implicitly disable deadlines.
        plan_only = rule.model_fields_set == {'draw_deadline_hours'}
        if plan_only:
            rule = self.store.get_rule(scope).model_copy(update={'draw_deadline_hours': rule.draw_deadline_hours})
        elif 'draw_deadline_hours' not in rule.model_fields_set:
            rule = rule.model_copy(update={'draw_deadline_hours': self.store.get_rule(scope).draw_deadline_hours})
        if info['state'] != 'active':
            if rule.draw_deadline_hours or (rule.enabled and not plan_only):
                raise AccountNotFoundError()
        if rule.draw_deadline_hours and info['provider'] == 'skland':
            raise ValueError('passport required for draw plans')
        if info['game'] != 'nte' and rule.city_threshold_percent is not None:
            raise ValueError('city stamina only available for NTE')
        self.store.set_rule(scope, rule)
        if rule.draw_deadline_hours:
            self.check_draw_deadlines(scope)
        return rule

    def check_draw_deadlines(self, scope):
        if self.snapshots is None:
            return
        policy, now = self.store.get_rule(scope), self.clock()
        if not policy.draw_deadline_hours or in_quiet_time(policy, now):
            return
        from .draw_plans import PROVIDERS, read_scoped_plan
        info = self.accounts.describe(scope)
        game = info['game']
        if PROVIDERS.get(game) != info['provider']:
            return
        plan = read_scoped_plan(self.snapshots, scope, game)
        if not plan:
            return
        stamp = int(now.timestamp() * 1000)
        end = stamp + policy.draw_deadline_hours * 3600000
        upcoming = [t for t in plan['targets'] if stamp < t['deadline'] <= end]
        if not upcoming:
            return
        version, generation = self.accounts.snapshot_bounds(scope)
        if version != info['version']:
            return
        labels = {'wuthering_waves':'鸣潮', 'nte':'异环', 'endfield':'终末地'}
        for target in upcoming:
            name = ' '.join(target['name'].split())
            deadline = target['deadline']
            # Identity survives reordering, budget adjustments and grant renewal.
            identity = f"{generation}:{target['pool']}:{name}"
            key = 'draw:' + hashlib.sha256(identity.encode()).hexdigest()
            lease = self.store.claim(scope, key, str(deadline), policy, now, once=True)
            if lease:
                if self.accounts.describe(scope)['version'] != version:
                    self.store.finish(lease, success=False, now=now)
                    return
                moment = datetime.fromtimestamp(deadline / 1000, SHANGHAI)
                message = dict(title='卡池即将截止', source_read_at=now.isoformat(),
                               body=f"{labels[game]} · {name} 将于 {moment:%Y-%m-%d %H:%M}（北京时间）截止。")
                self.store.finish(lease, success=True, now=now, message=message, version=version)

    def inbox(self, scope):
        version, generation = self.accounts.snapshot_bounds(scope)
        return self.store.inbox(scope, version, minimum_version=generation)

    def handle_poll(self, scope, capability, result, version):
        info = self.accounts.describe(scope)
        if info['version'] != version or not result.ok or capability != 'stamina':
            return
        now, policy = self.clock(), self.store.get_rule(scope)
        for message in stamina_candidates(result.payload, policy, now):
            lease = self.store.claim(scope, message['rule'], 'inbox', policy, now)
            if lease:
                # No await between latest grant check and local inbox transaction.
                if self.accounts.describe(scope)['version'] != version:
                    self.store.finish(lease, success=False, now=now)
                    return
                self.store.finish(lease, success=True, now=now, message=message, version=version)

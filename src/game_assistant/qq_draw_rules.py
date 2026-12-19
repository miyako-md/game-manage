"""Role-scoped consent to private OneBot messages, independent of the inbox."""
import re

from pydantic import BaseModel, ConfigDict, Field

from .accounts.models import AccountScope
from .accounts.store import AccountNotFoundError
from .draw_plans import PROVIDERS


CLOCK = r'^(?:[01][0-9]|2[0-3]):[0-5][0-9]$'


class QQDrawRule(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    enabled: bool
    hours: int = Field(ge=1, le=168)
    quiet_start: str = Field(pattern=CLOCK)
    quiet_end: str = Field(pattern=CLOCK)


class QQDrawRules:
    def __init__(self, reminders, identity_store, app_id):
        self.accounts, self.store = reminders.accounts, reminders.store
        self.identity_store, self.app_id = identity_store, app_id
        with self.store.transaction() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS qq_draw_rules(
                user_id TEXT, account_id TEXT, role_id TEXT, body TEXT NOT NULL,
                link_id TEXT, grant_id TEXT, generation INTEGER,
                PRIMARY KEY(user_id, account_id, role_id))''')

    def _recipient(self, user_id, pinned=None):
        # One QQ account may have linked from several groups. Do not guess
        # between different accounts, or follow a replacement after unlink.
        if not self.app_id or not self.app_id.startswith('onebot:'):
            return None
        with self.identity_store.connect() as db:
            rows = db.execute('''SELECT q.link_id,q.sender_openid FROM qq_links q
                JOIN users u ON q.user_id=u.user_id
                WHERE q.user_id=? AND q.app_id=? AND q.revoked_at IS NULL
                AND u.disabled_at IS NULL ORDER BY q.created_at,q.link_id''',
                (user_id, self.app_id)).fetchall()
        if len({row['sender_openid'] for row in rows}) != 1:
            return None
        sender = rows[0]['sender_openid']
        if not re.fullmatch('[1-9][0-9]{4,10}', sender):
            return None
        links = [row['link_id'] for row in rows]
        if pinned is not None and pinned not in links:
            return None
        return pinned or links[0], sender

    def _grant(self, scope):
        info = self.accounts.describe(scope)
        if PROVIDERS.get(info['game']) != info['provider']:
            raise AccountNotFoundError()
        return info['grant_id'], self.accounts.snapshot_generation(scope, info['version'])

    def _matches(self, scope, row):
        try:
            return self._grant(scope) == (row['grant_id'], row['generation'])
        except (AccountNotFoundError, ValueError):
            return False

    def get(self, scope):
        with self.store.lock:
            row = self.store.db.execute('''SELECT * FROM qq_draw_rules
                WHERE user_id=? AND account_id=? AND role_id=?''', self.store.scope_key(scope)).fetchone()
        rule = QQDrawRule.model_validate_json(row['body']) if row else QQDrawRule(
            enabled=False, hours=24, quiet_start='23:00', quiet_end='07:00')
        recipient = self._recipient(scope.user_id)
        if rule.enabled and (not recipient or not self._recipient(scope.user_id, row['link_id'])
                             or not self._matches(scope, row)):
            rule.enabled = False
        return dict(rule.model_dump(), bound=bool(recipient))

    def save(self, scope, rule):
        recipient = self._recipient(scope.user_id)
        if rule.enabled and not recipient:
            raise ValueError('qq_binding_required')
        grant, generation = self._grant(scope) if rule.enabled else (None, None)
        link = recipient[0] if rule.enabled else None
        with self.store.transaction() as db:
            db.execute('INSERT OR REPLACE INTO qq_draw_rules VALUES(?,?,?,?,?,?,?)',
                       (*self.store.scope_key(scope), rule.model_dump_json(), link, grant, generation))
        return dict(rule.model_dump(), bound=bool(recipient))

    def active(self):
        with self.store.lock:
            rows = self.store.db.execute('SELECT * FROM qq_draw_rules WHERE link_id IS NOT NULL').fetchall()
        for row in rows:
            scope = AccountScope(row['user_id'], row['account_id'], row['role_id'])
            rule = QQDrawRule.model_validate_json(row['body'])
            recipient = self._recipient(scope.user_id, row['link_id'])
            if rule.enabled and recipient and self._matches(scope, row):
                yield scope, rule, recipient[1]

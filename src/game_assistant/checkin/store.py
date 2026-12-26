"""SQLite persistence. A write barrier contains no site owner or receipt."""
from dataclasses import dataclass
from datetime import timedelta
import hashlib
import json
import re

from game_assistant.accounts.identities import has_verified_role
from game_assistant.accounts.service import transaction
from game_assistant.auth.store import CredentialStoreError

from .platforms import Target

GAMES = {'nte': 'tajiduo', 'endfield': 'skland', 'wuthering_waves': 'kuro'}
KINDS = ('game', 'community')
FIELDS = ('day', 'game', 'kind', 'account_id', 'role_id', 'status', 'rewards', 'executed_at')


def digest(*values):
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def switches():
    return {game: dict.fromkeys(KINDS, False) for game in GAMES}


@dataclass(frozen=True)
class Role:
    account_id: str
    role_id: str
    grant: str
    version: int
    game: str
    channel: str
    server: str
    uid: str
    subject: str
    name: str | None

    def key(self, kind):
        identity = (self.channel, self.server, self.uid) if kind == 'game' else ()
        return digest(self.game, kind, self.subject, *identity)

    def target(self, kind, day):
        return Target(self.game, kind, self.channel, self.server,
                      self.uid if kind == 'game' else '', day)


def item(row):
    result = dict(zip(FIELDS, row))
    result['rewards'] = json.loads(result['rewards'])
    return result


class Store:
    def __init__(self, accounts, app_id):
        self.accounts = accounts
        self.db = accounts.connection
        self.app_id = app_id

    def roles(self, user, role_id=None):
        rows = self.db.execute("""SELECT a.account_id,r.role_id,g.grant_id,g.version,a.game,
            a.channel,a.server,r.game_uid,g.provider_subject,r.display_name,a.provider
            FROM accounts a JOIN users u USING(user_id)
            JOIN grants g ON g.grant_id=a.grant_id AND g.user_id=a.user_id AND g.provider=a.provider
            JOIN roles r ON r.account_id=a.account_id AND r.user_id=a.user_id AND r.game=a.game
             AND r.server=a.server AND r.provider=a.provider AND r.channel=a.channel
            WHERE a.user_id=? AND u.disabled_at IS NULL AND g.state='active'
            AND a.account_uid=g.provider_subject AND a.provider IN ('skland','kuro','tajiduo')
            AND (? IS NULL OR r.role_id=?) ORDER BY a.created_at,a.account_id,r.role_id""",
            (user, role_id, role_id))
        saved = {}
        for row in rows:
            role = Role(*row[:-1])
            if GAMES.get(role.game) != row[-1]:
                continue
            if role.grant not in saved:
                try:
                    saved[role.grant] = self.accounts.credentials.load_grant(user, role.grant)
                except CredentialStoreError:
                    saved[role.grant] = {}
            cred = saved[role.grant]
            subject = cred.get('center_uid' if role.game == 'nte' else 'user_id')
            if not subject or str(subject) != role.subject or role.channel not in ('official', 'bilibili'):
                continue
            if not has_verified_role(cred, role.uid, role.server, role.channel):
                continue
            parent = cred.get('_parent')
            if parent and (parent['game_uid'], parent['server'], parent.get('channel', 'official')) != (
                    role.uid, role.server, role.channel):
                continue
            if role.game == 'endfield' and 'channel' not in cred and not any(
                    r.get('channel') == role.channel and str(r.get('role_id')) == role.uid
                    and str(r.get('server_id')) == role.server for r in cred['_verified_roles']):
                # load_grant validated the legacy parent against the actual
                # passport role and DB channel. A manual grant has no such proof.
                if not parent or role.channel != 'official':
                    continue
                raw = cred.get('roles', [])
                if not isinstance(raw, list) or any(
                        str(r.get('role_id')) == role.uid and str(r.get('server_id')) == role.server
                        and r.get('channel', 'official') != 'official' for r in raw if isinstance(r, dict)):
                    continue
            yield role, cred

    def recipient(self, user, pinned=None):
        if not self.app_id or not self.app_id.startswith('onebot:'):
            return None
        rows = self.db.execute("""SELECT link_id,sender_openid FROM qq_links JOIN users USING(user_id)
            WHERE user_id=? AND app_id=? AND revoked_at IS NULL AND disabled_at IS NULL
            ORDER BY qq_links.created_at,link_id""", (user, self.app_id)).fetchall()
        if len({r[1] for r in rows}) != 1 or not re.fullmatch('[1-9][0-9]{4,10}', rows[0][1]):
            return None
        if pinned is None:
            return rows[0][0]
        return pinned if pinned in {r[0] for r in rows} else None

    def preferences(self, user):
        row = self.db.execute('SELECT preferences,enabled,origin,recipient FROM checkin_settings WHERE user_id=?',
                              (user,)).fetchone()
        if not row:
            return dict(slot='morning', notify='errors', games=switches(), confirmed=switches(),
                        excluded_roles=[], excluded_accounts=[], enabled=False), None, None
        return dict(json.loads(row[0]), enabled=bool(row[1])), row[2], row[3]

    def save(self, user, prefs, origin, recipient):
        self.db.execute('INSERT OR REPLACE INTO checkin_settings VALUES(?,?,?,?,?)',
                        (user, json.dumps(prefs), int(prefs['enabled']), origin, recipient))

    def record(self, user, role, target, result, now, attempts, recipient):
        if result.status in ('expired', 'verify'):
            self.db.execute('INSERT OR IGNORE INTO checkin_pauses VALUES(?,?)',
                            (role.grant, role.key(target.kind)))
        elif result.status in ('signed', 'already'):
            self.db.execute('DELETE FROM checkin_pauses WHERE grant_id=? AND target=?',
                            (role.grant, role.key(target.kind)))
        self.db.execute("""INSERT OR REPLACE INTO checkin_results
            (user_id,target,day,account_id,role_id,game,kind,status,rewards,executed_at,attempts,version,recipient)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (user, role.key(target.kind), target.day, role.account_id,
             role.role_id if target.kind == 'game' else None, role.game, target.kind, result.status,
             json.dumps(result.rewards), now.isoformat(), attempts, role.version, recipient))

    def paused(self, role, kind):
        return self.db.execute('SELECT 1 FROM checkin_pauses WHERE grant_id=? AND target=?',
                               (role.grant, role.key(kind))).fetchone() is not None

    def previous(self, user, key, day):
        return self.db.execute(f"""SELECT {','.join(FIELDS)},attempts,version FROM checkin_results
            WHERE user_id=? AND target=? AND day=?""", (user, key, day)).fetchone()

    def history(self, user, today, days):
        start = today - timedelta(days=days-1)
        rows = self.db.execute(f"""SELECT {','.join(FIELDS)} FROM checkin_results
            WHERE user_id=? AND day BETWEEN ? AND ? ORDER BY day DESC,executed_at DESC,target""",
            (user, start.isoformat(), today.isoformat()))
        return [item(row) for row in rows]

    def cleanup(self, now):
        cutoff = now.date() - timedelta(days=29)
        with transaction(self.db):
            for table in ('checkin_results', 'checkin_barriers'):
                self.db.execute(f'DELETE FROM {table} WHERE day<?', (cutoff.isoformat(),))
            midnight = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=29)
            self.db.execute('DELETE FROM checkin_delivery WHERE attempted<?', (int(midnight.timestamp()),))

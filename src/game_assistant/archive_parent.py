"""Explicit, revocable references to a cloud user's Endfield passport."""
import re

from .auth.store import CredentialStoreError


_UNAVAILABLE = '终末地鹰角授权已改变或不可用，请重新选择账号'
_FIELDS = frozenset(('grant_id', 'game_uid', 'server', 'channel', 'account_id', 'role_id',
                     'subject', 'authorization_id'))


class ArchiveParent:
    def __init__(self, accounts):
        self.accounts = accounts

    def options(self, principal):
        # Project only relevant roles. list_accounts() also opens the user's
        # unrelated community grants, which this consent screen doesn't need.
        try:
            self.accounts._user(principal)
            rows = self.accounts.connection.execute(
                """SELECT a.grant_id, a.account_id, r.role_id, r.display_name
                   FROM accounts a
                   JOIN roles r USING (account_id, user_id, game, channel, server, provider)
                   JOIN grants g USING (grant_id, user_id, provider)
                   WHERE a.user_id=? AND a.game='endfield' AND a.provider='hypergryph'
                     AND g.state='active'
                   ORDER BY a.is_default DESC, r.is_default DESC, a.created_at, a.account_id, r.role_id""",
                (principal.user_id,),
            ).fetchall()
        except Exception:
            raise CredentialStoreError(_UNAVAILABLE) from None

        result, seen = [], set()
        for grant_id, account_id, role_id, name in rows:
            if grant_id in seen:
                continue
            try:
                reference, token = self._resolve(principal.user_id, account_id, role_id)
            except CredentialStoreError:
                # The old role may no longer be listed in the verified grant.
                # A different active role of the same passport can still qualify.
                continue
            if reference['grant_id'] != grant_id:
                continue
            if (not isinstance(name, str) or not name.isprintable() or token in name
                    or reference['authorization_id'] in name):
                name = ''
            result.append({'account_id': account_id, 'role_id': role_id, 'display_name': name,
                           'game_uid': reference['game_uid'], 'channel': reference['channel']})
            seen.add(grant_id)
        return result

    def choose(self, principal, account_id, role_id):
        """Build the same server-only reference used by connect_skland_passport."""
        return self._resolve(principal.user_id, account_id, role_id)[0]

    def token(self, owner: str, parent: dict) -> str:
        """Recheck the exact original authorization at every use, including after an await."""
        if not isinstance(parent, dict) or set(parent) != _FIELDS:
            raise CredentialStoreError(_UNAVAILABLE)
        return self._resolve(owner, parent['account_id'], parent['role_id'], parent)[1]

    def _resolve(self, owner, account_id, role_id, parent=None):
        try:
            if not all(isinstance(v, str) and v.strip() for v in (owner, account_id, role_id)):
                raise ValueError
            store = self.accounts.credentials
            if parent is None:
                parent, credentials = store.passport_source(owner, account_id, role_id)
            else:
                credentials = store.validate_parent(owner, parent)
            if not all(isinstance(v, str) and v.strip() for v in parent.values()):
                raise ValueError
            token = credentials.get('hg_token')
            if (not isinstance(token, str) or not re.fullmatch(r'[!-~]{1,8192}', token)
                    or token in parent.values()):
                raise ValueError
            return parent, token
        except Exception:
            raise CredentialStoreError(_UNAVAILABLE) from None

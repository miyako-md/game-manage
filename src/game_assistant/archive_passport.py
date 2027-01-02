"""An explicit, user-owned Arknights connection independent of Endfield roles."""
import asyncio
import base64
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import io
from pathlib import Path
import secrets
import sqlite3
import time

from fastapi import HTTPException

from .arknights_sync import ArknightsSyncError, HistoryCache, arknights_history, arknights_roles
from .auth.providers import AuthError, EndfieldLoginProvider
from .auth.store import CredentialStore, CredentialStoreError

_BINDING = 'draw:arknights:passport'
_PASSPORT_SCHEMA = ('CREATE TABLE IF NOT EXISTS passports (owner TEXT, scope TEXT, version INTEGER, '
                    'sealed BLOB NOT NULL, PRIMARY KEY(owner,scope))')
_PUBLIC = ('uid', 'channel', 'display_name', 'revision', 'source', 'authorized_at')
_INPUTS = {
    'status': (), 'start': (), 'reuse': (), 'poll': ('attempt',), 'cancel': ('attempt',),
    'bind': ('attempt', 'uid', 'channel'), 'refresh': ('revision',), 'forget': ('revision',),
    'sources': (), 'endfield': ('account_id', 'role_id'), 'rescan': ('revision',),
}
_CHANGED = '授权已变化，请重新读取当前账号'
_EXPIRED = '本次登录已结束，请重新扫码'
_INVALID = '请从管家里的明日方舟授权页操作'


class _Vault:
    """Local uses the existing per-OS store. Cloud uses its provisioned grant key.

    Keep the new encrypted envelopes out of profile exports and snapshots.
    Opened only on demand, so an old installation needs no startup migration.
    """
    def __init__(self, settings, cloud):
        self.cloud = cloud
        if cloud:
            self.path = Path(settings.cloud_data_root).resolve() / 'draw-credentials.db'
            self.cipher = CredentialStore(self.path, key_path=settings.cloud_credentials_key_path or None)
        else:
            anchor = Path(settings.auth_store_path or settings.db_path)
            self.path = anchor.with_suffix('.arknights.credentials.json')
            self.cipher = CredentialStore(self.path)

    def read(self, owner):
        if not self.cloud:
            return self.cipher.load().get(_BINDING)
        if not self.path.exists():
            return None
        with closing(sqlite3.connect(self.path, timeout=3)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='passports'").fetchone():
                return None
            row = db.execute('SELECT version,sealed FROM passports WHERE owner=? AND scope=?',
                             (owner, _BINDING)).fetchone()
        return self.cipher.open_envelope(owner, _BINDING, *row) if row else None

    def revoke(self, owner, revision):
        # A late expiry report from another worker cannot revoke a replacement.
        if not self.cloud:
            if (self.read(owner) or {}).get('revision') != revision:
                return False
            self.cipher.save({})
            return True
        with closing(sqlite3.connect(self.path, timeout=3)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT version,sealed FROM passports WHERE owner=? AND scope=?',
                             (owner, _BINDING)).fetchone()
            if not row or self.cipher.open_envelope(owner, _BINDING, *row).get('revision') != revision:
                return False
            db.execute('DELETE FROM passports WHERE owner=? AND scope=?', (owner, _BINDING))
            return True

    def write(self, owner, value):
        if not self.cloud:
            self.cipher.save({_BINDING: value})
            return
        self.cipher._grant_key()  # Fail before creating an empty file if the configured key was lost.
        with closing(sqlite3.connect(self.path, timeout=3)) as db, db:
            db.execute(_PASSPORT_SCHEMA)
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT version FROM passports WHERE owner=? AND scope=?',
                             (owner, _BINDING)).fetchone()
            version = row[0] + 1 if row else 1
            sealed = self.cipher.seal_grant(owner, _BINDING, value, version)
            db.execute('INSERT OR REPLACE INTO passports VALUES (?,?,?,?)',
                       (owner, _BINDING, version, sealed))


def _qr(content):
    import qrcode
    out = io.BytesIO()
    qrcode.make(content, box_size=6, border=4).save(out, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(out.getvalue()).decode('ascii')


def _public(grant):
    return {key: grant[key] for key in _PUBLIC} if grant else None


def _marker(token):
    return hashlib.sha256(token.encode()).hexdigest()


class ArchivePassport:
    def __init__(self, settings, *, cloud=False, parent=None):
        self.settings = settings
        self.cloud = cloud
        self.vault = _Vault(settings, cloud)
        self.provider = EndfieldLoginProvider()
        self.pending = {}
        self.in_flight = set()
        self.started = {}
        self.starting = set()
        self.timers = set()
        # The cloud account service is only available during ASGI lifespan.
        self.parent = parent
        self.history_cache = HistoryCache()
        self.reading = set()

    def _later(self, delay, callback, *args):
        def run():
            self.timers.discard(handle)
            callback(*args)

        handle = asyncio.get_running_loop().call_later(delay, run)
        self.timers.add(handle)

    async def aclose(self):
        """Drop unfinished logins and cached history. Saved grants stay in the vault."""
        for handle in self.timers:
            handle.cancel()
        self.timers.clear()
        self.pending.clear()
        self.started.clear()
        self.history_cache.clear()

    def abandon(self, owner, session):
        """Forget transient data read for a website session that has since ended."""
        self.history_cache.discard(owner)
        if self.pending.get(owner, {}).get('session') == session:
            self.pending.pop(owner)

    def _reusable(self):
        # No second copy of another game's credential. A logout or replacement
        # immediately invalidates the reference, including across restarts.
        return '' if self.cloud or not self.settings.endfield_enabled else self.settings.endfield_hg_token

    def _token(self, owner, grant):
        if grant['source'] == 'scan':
            return grant['token']
        if grant['source'] == 'endfield' and self.cloud and self.parent:
            try:
                return self.parent().token(owner, grant['parent'])
            except CredentialStoreError:
                self.history_cache.discard(owner)
                raise HTTPException(409, '终末地通行证已变更或不可用，请重新连接明日方舟') from None
        token = self._reusable()
        if token and secrets.compare_digest(grant['marker'], _marker(token)):
            return token
        self.history_cache.discard(owner)
        raise HTTPException(409, '终末地的鹰角授权已变化，请重新连接明日方舟')

    def _drop(self, owner, attempt):
        if self.pending.get(owner, {}).get('attempt') == attempt:
            self.pending.pop(owner, None)

    @staticmethod
    def _selected(entry):
        return {'state': 'roles', 'roles': entry['roles'], 'attempt': entry['attempt']}

    async def _identify(self, owner, entry):
        roles = await arknights_roles(self._token(owner, entry))
        self._token(owner, entry)
        if not roles:
            raise HTTPException(422, '这个鹰角通行证没有可用的明日方舟角色，请检查游戏绑定')
        entry['roles'] = roles
        return self._selected(entry)

    async def _start(self, owner, session, action, source=None):
        now = time.monotonic()
        if self.started.get(owner, 0) > now:
            raise HTTPException(429, '请稍等几秒再发起授权')
        # Count starts still waiting for the publisher, not only finished ones.
        if len((self.pending.keys() | self.starting) - {owner}) >= 128:
            raise HTTPException(429, '登录请求较多，请稍后再试')
        self.started[owner] = now + 3
        self._later(3, self.started.pop, owner, None)
        self.pending.pop(owner, None)
        self.starting.add(owner)
        try:
            return await self._begin(owner, session, action, source)
        finally:
            self.starting.discard(owner)

    async def _begin(self, owner, session, action, source):
        attempt = secrets.token_urlsafe(24)
        entry = dict(session=session, attempt=attempt, source='scan' if action == 'start' else action)
        if action == 'endfield':
            entry['parent'] = source
            answer = await self._identify(owner, entry)
        elif action == 'reuse':
            token = self._reusable()
            if not token:
                raise HTTPException(409, '本机尚未登录终末地的鹰角通行证')
            entry['marker'] = _marker(token)
            answer = await self._identify(owner, entry)
        else:
            entry['scan'], url = await self.provider.scan_start()
            answer = dict(state='waiting', attempt=attempt, qr=_qr(url))
        entry['expires'] = time.monotonic() + 180
        self.pending[owner] = entry
        self._later(180, self._drop, owner, attempt)
        return answer

    async def _poll(self, owner, entry):
        if 'roles' in entry:
            return self._selected(entry)
        now = time.monotonic()
        if entry.get('next', 0) > now:
            return {'state': entry.get('state', 'waiting')}
        entry['next'] = now + 1.8
        state, code = await self.provider.scan_state(entry['scan'])
        if state in ('waiting', 'scanned'):
            entry['state'] = state
            return {'state': state}
        if state != 'confirmed' or not code:
            self.pending.pop(owner, None)
            raise HTTPException(409, _EXPIRED)
        try:
            entry['token'] = await self.provider.scan_token(code)
            return await self._identify(owner, entry)
        except BaseException:
            self.pending.pop(owner, None)
            raise

    def status(self, owner):
        grant = self.vault.read(owner)
        result = {'connection': _public(grant), 'reuse': bool(self._reusable())}
        if grant and grant['source'] in ('reuse', 'endfield'):
            try:
                self._token(owner, grant)
            except HTTPException:
                result['stale'] = True
        return result

    async def _handle(self, owner, session, action, body, principal, verify):
        if action == 'status':
            return self.status(owner)
        if action in ('sources', 'endfield'):
            if not self.cloud or not self.parent or not principal or principal.user_id != owner:
                raise HTTPException(400, _INVALID)
            if action == 'sources':
                return {'sources': self.parent().options(principal)}
            try:
                source = self.parent().choose(principal, body['account_id'], body['role_id'])
            except CredentialStoreError:
                raise HTTPException(409, '所选终末地账号不可用，请重新选择或扫码') from None
            return await self._start(owner, session, action, source)
        if action == 'reuse' and self.cloud:
            raise HTTPException(400, _INVALID)
        if action in ('start', 'reuse'):
            return await self._start(owner, session, action)
        if action in ('poll', 'cancel', 'bind'):
            entry = self.pending.get(owner)
            if (not entry or time.monotonic() >= entry['expires'] or entry['session'] != session
                    or entry['attempt'] != body['attempt']):
                raise HTTPException(409, _EXPIRED)
            if action == 'cancel':
                self.pending.pop(owner)
                return {'ok': True}
            if action == 'poll':
                return await self._poll(owner, entry)
            role = next((r for r in entry.get('roles', ()) if r['uid'] == body['uid']
                         and r['channel'] == body['channel']), None)
            if not role:
                raise HTTPException(400, '请在已验证的角色中选择 UID 和渠道')
            self._token(owner, entry)
            grant = {**role, 'revision': secrets.token_hex(16), 'source': entry['source'],
                     'authorized_at': datetime.now(timezone.utc).isoformat()}
            field = {'reuse': 'marker', 'scan': 'token', 'endfield': 'parent'}[entry['source']]
            grant[field] = entry[field]
            self.vault.write(owner, grant)
            self.history_cache.discard(owner)
            self.pending.pop(owner)
            return {'connection': _public(grant)}
        grant = self.vault.read(owner)
        if not grant or grant['revision'] != body['revision']:
            raise HTTPException(409, _CHANGED)
        if action == 'forget':
            if not self.vault.revoke(owner, grant['revision']):
                raise HTTPException(409, _CHANGED)
            self.pending.pop(owner, None)
            self.history_cache.discard(owner)
            return {'ok': True}
        if self.cloud and len(self.reading) >= 6:
            raise HTTPException(429, '正在刷新的账号较多，请稍后再试')
        if action == 'rescan':
            self.history_cache.discard(owner)
        self.reading.add(owner)
        try:
            doc = await arknights_history(self._token(owner, grant), grant['uid'], grant['channel'],
                                          cache=self.history_cache, owner=owner, revision=grant['revision'])
        except ArknightsSyncError as exc:
            if exc.expired:
                verify()
                self.vault.revoke(owner, grant['revision'])
                self.history_cache.discard(owner)
            raise
        finally:
            self.reading.discard(owner)
        self._token(owner, grant)
        if doc.get('uid') != grant['uid'] or _public(self.vault.read(owner)) != _public(grant):
            self.history_cache.discard(owner)
            raise HTTPException(409, _CHANGED)
        return {'history': doc}

    async def handle(self, owner, session, body, *, principal=None, verify=lambda: None):
        action = body.get('action')
        if (not isinstance(action, str) or action not in _INPUTS
                or set(body) != {'action', *_INPUTS[action]}
                or any(not isinstance(v, str) or not 1 <= len(v) <= 128 for v in body.values())):
            raise HTTPException(400, _INVALID)
        if owner in self.in_flight:
            raise HTTPException(429, '该账号已有授权或刷新请求，请稍后重试')
        self.in_flight.add(owner)
        try:
            # The session may have ended while the request body was arriving.
            verify()
            return await self._handle(owner, session, action, body, principal, verify)
        except HTTPException:
            raise
        except ArknightsSyncError as exc:
            raise HTTPException(409 if exc.expired else 422, str(exc)) from None
        except AuthError as exc:
            if exc.code == 401:
                raise HTTPException(409, _EXPIRED) from None
            if exc.code == 429:
                raise HTTPException(429, '扫码请求频繁，请稍后再试') from None
            raise HTTPException(502, '鹰角登录服务暂不可用，请稍后重试') from None
        except (CredentialStoreError, sqlite3.Error):
            raise HTTPException(503, '授权存储不可用，请检查密钥与文件权限，原档案已保留') from None
        except Exception:
            # Neither an upstream response nor a request URL may become a log or API error.
            raise HTTPException(502, '鹰角授权服务暂不可用，请稍后重试或重新扫码') from None
        finally:
            self.in_flight.discard(owner)

"""Cloud check-ins shared by the website, bot and periodic scheduler."""
import asyncio
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import json
import weakref

from game_assistant.accounts.service import transaction
from game_assistant.auth.service import LoginError
from game_assistant.identity.models import Principal

from . import platforms
from .platforms import Result, Target
from .store import Role, Store, GAMES, KINDS, digest, item

SHANGHAI = timezone(timedelta(hours=8))
SLOTS = {'night': 10, 'morning': 360, 'noon': 720, 'evening': 1080}
SUCCESS = ('signed', 'already')
REWARD_DELAYS = (1, 2, 5)


@dataclass(frozen=True)
class RewardCheck:
    role: Role
    target: Target
    link: str | None
    auto: bool
    recipient: str | None
    started: datetime
    due: datetime
    attempt: int = 0


def minute(now):
    return now.hour * 60 + now.minute


def retries(slot, last):
    return [hour * 60 for hour in (10, 14, 20)
            if hour * 60 >= SLOTS[slot] + 240 and minute(last) < hour * 60]


def selected(prefs, role, kind, auto):
    if role.account_id in prefs['excluded_accounts'] or (
            kind == 'game' and role.role_id in prefs['excluded_roles']):
        return False
    return not auto or (prefs['enabled'] and prefs['games'][role.game][kind]
                        and prefs['confirmed'][role.game][kind])


class CheckinService:
    def __init__(self, accounts, login, *, platform=platforms, projects=None, clock=None, app_id=''):
        self.accounts, self.login, self.platform = accounts, login, platform
        self.projects = projects or {}
        self.clock = clock or (lambda: datetime.now(SHANGHAI))
        self.store = Store(accounts, app_id)
        self.db = accounts.connection
        self._locks = weakref.WeakValueDictionary()
        self._active = Counter()
        self._checked = {}
        self._reward_checks = {}
        self._cleaned = None

    def _now(self):
        now = self.clock()
        return now.astimezone(SHANGHAI) if now.tzinfo else now.replace(tzinfo=SHANGHAI)

    def _refresh(self, game, kind):
        value = self.projects.get(f'{game}.{kind}')
        if (game, kind) == ('wuthering_waves', 'community'):
            return None
        return value if type(value) is int and 0 <= value < 1440 else None

    def _snapshot(self, user):
        prefs, origin, recipient = self.store.preferences(user)
        roles = [role for role, _ in self.store.roles(user)]
        caps = {}
        for game in GAMES:
            caps[game] = {}
            for kind in KINDS:
                refresh = self._refresh(game, kind)
                caps[game][kind] = dict(writable=refresh is not None, refresh_minute=refresh)
        # Scope is a set. Neither token versions nor display names are consent
        # inputs. Include the identities behind the opaque account/role IDs.
        scope = sorted((r.account_id, r.role_id, r.grant, r.key('game')) for r in roles)
        canonical = dict(prefs, excluded_accounts=sorted(prefs['excluded_accounts']),
                         excluded_roles=sorted(prefs['excluded_roles']), capabilities=caps)
        revision = digest(user, origin, recipient, scope, json.dumps(canonical, sort_keys=True))
        return dict(prefs, capabilities=caps, revision=revision), roles, recipient

    def settings(self, principal):
        self.accounts._user(principal)
        prefs, roles, _ = self._snapshot(principal.user_id)
        accounts = {}
        for role in roles:
            entry = accounts.setdefault(role.account_id, dict(account_id=role.account_id,
                game=role.game, channel=role.channel, server=role.server, roles=[]))
            entry['roles'].append(dict(role_id=role.role_id, display_name=role.name or ''))
        valid_roles = {r['role_id'] for a in accounts.values() for r in a['roles']}
        prefs['excluded_roles'] = [i for i in prefs['excluded_roles'] if i in valid_roles]
        prefs['excluded_accounts'] = [i for i in prefs['excluded_accounts'] if i in accounts]
        return dict(prefs, accounts=list(accounts.values()))

    def configure(self, principal, changes, *, link_id=None, web=False):
        user = principal.user_id
        with transaction(self.db):
            self.accounts._user(principal)
            prefs, origin, recipient = self.store.preferences(user)
            unchecked_active = (web and 'if_revision' not in changes and prefs['enabled']
                                and changes.get('enabled', True) is True)
            if web:
                changes = changes.copy()
                if 'if_revision' in changes or changes.get('enabled') is True or changes.get('confirm') is True:
                    revision = changes.pop('if_revision', None)
                    if not isinstance(revision, str) or revision != self._snapshot(user)[0]['revision']:
                        raise ValueError('confirmation_required')
            if link_id is not None and not self.store.recipient(user, link_id):
                raise ValueError('invalid_binding')
            if not isinstance(changes, dict) or changes.keys() - {
                    'enabled', 'slot', 'notify', 'games', 'excluded_accounts', 'excluded_roles', 'confirm'}:
                raise ValueError('invalid_settings')
            for key in ('enabled', 'confirm'):
                if key in changes and type(changes[key]) is not bool:
                    raise ValueError('invalid_settings')
            for key, choices in [('slot', tuple(SLOTS)), ('notify', ('daily', 'errors', 'silent'))]:
                if key in changes:
                    if changes[key] not in choices:
                        raise ValueError('invalid_settings')
                    prefs[key] = changes[key]
            if 'excluded_accounts' in changes or 'excluded_roles' in changes:
                roles = [r for r, _ in self.store.roles(user)]
                for key, valid in [('excluded_accounts', {r.account_id for r in roles}),
                                   ('excluded_roles', {r.role_id for r in roles})]:
                    if key in changes:
                        ids = changes[key]
                        known = valid.union(prefs[key])
                        if not isinstance(ids, list) or any(not isinstance(i, str) or i not in known for i in ids):
                            raise ValueError('invalid_scope')
                        if unchecked_active and (set(prefs[key]) & valid) - set(ids):
                            raise ValueError('confirmation_required')
                        prefs[key] = list(dict.fromkeys(i for i in ids if i in valid))
            games = changes.get('games', {})
            if not isinstance(games, dict):
                raise ValueError('invalid_games')
            for game, kinds in games.items():
                if game not in GAMES or not isinstance(kinds, dict):
                    raise ValueError('invalid_games')
                for kind, value in kinds.items():
                    if kind not in KINDS or type(value) is not bool:
                        raise ValueError('invalid_games')
                    if value and self._refresh(game, kind) is None and not prefs['games'][game][kind]:
                        raise ValueError('unavailable')
                    if unchecked_active and value and not prefs['games'][game][kind]:
                        raise ValueError('confirmation_required')
                    prefs['games'][game][kind] = value
            enabled = changes.get('enabled', prefs['enabled'])
            chosen = [(g, k) for g in GAMES for k in KINDS if prefs['games'][g][k]]
            if enabled and not prefs['enabled'] and not chosen:
                raise ValueError('confirmation_required')
            for game, kind in chosen:
                if changes.get('confirm') and self._refresh(game, kind) is not None:
                    prefs['confirmed'][game][kind] = True
                if enabled and not prefs['confirmed'][game][kind]:
                    raise ValueError('confirmation_required')
            if enabled and not prefs['enabled']:
                origin = link_id
                recipient = link_id or self.store.recipient(user)
            elif 'notify' in changes and recipient is None:
                recipient = link_id or self.store.recipient(user)
            prefs['enabled'] = enabled
            self.store.save(user, prefs, origin, recipient)
            self._checked.pop(user, None)
        return self.settings(principal)

    def history(self, principal, *, days=30):
        self.accounts._user(principal)
        if type(days) is not int or not 1 <= days <= 30:
            raise ValueError('invalid_days')
        today = self._now().date()
        return dict(today=today.isoformat(), items=self.store.history(principal.user_id, today, days))

    async def run(self, principal, *, games=None, kind=None, link_id=None, if_revision=None):
        self.accounts._user(principal)
        if games is not None and (not isinstance(games, (list, tuple)) or not games or
                                  any(not isinstance(g, str) or g not in GAMES for g in games)):
            raise ValueError('invalid_games')
        if kind is not None and kind not in KINDS:
            raise ValueError('invalid_kind')
        if link_id is not None and not self.store.recipient(principal.user_id, link_id):
            raise ValueError('invalid_binding')
        return await self._batch(principal, games or GAMES, (kind,) if kind else KINDS, link_id, False,
                                 if_revision=if_revision)

    def _due(self, user, prefs, now):
        start = SLOTS[prefs['slot']]
        spread = 120 if start != 10 else 110
        return minute(now) >= start + int(digest(user, str(now.date()))[:8], 16) % spread

    async def _batch(self, principal, games, kinds, link, auto, *, if_revision=None):
        # Private delivery shares this service on the cloud event loop. Hide
        # the entire batch, including gaps between targets and manual rechecks.
        user = principal.user_id
        self._active[user] += 1
        try:
            return await self._execute(principal, games, kinds, link, auto, if_revision)
        finally:
            self._active[user] -= 1
            if not self._active[user]:
                del self._active[user]

    async def _execute(self, principal, games, kinds, link, auto, if_revision):
        user = principal.user_id
        now = self._now()
        # Use exactly the checked selection, even if another client adds a
        # role while this request is waiting on a target lock or upstream.
        prefs, roles, recipient = self._snapshot(user)
        if if_revision is not None and if_revision != prefs['revision']:
            raise ValueError('confirmation_required')
        seen, results, renewed = set(), [], {}
        for role in roles:
            if role.game not in games:
                continue
            for kind in kinds:
                key = role.key(kind)
                refresh = self._refresh(role.game, kind)
                if key in seen or refresh is None or not selected(prefs, role, kind, auto):
                    continue
                if auto and minute(now) < refresh:
                    continue
                seen.add(key)
                day = (now - timedelta(minutes=refresh)).date().isoformat()
                target = role.target(kind, day)
                lock = self._locks.setdefault(key, asyncio.Lock())
                async with lock:
                    if role.grant in renewed:
                        role = replace(role, version=renewed[role.grant])
                    result = await self._one(principal, role, target, link, auto, recipient if auto else None, renewed)
                if result:
                    results.append(result)
        return dict(today=now.date().isoformat(), items=results)

    def _current(self, user, role, target, link, auto):
        prefs, origin, _ = self.store.preferences(user)
        if not selected(prefs, role, target.kind, auto) or (auto and origin != link):
            return None
        if link is not None and not self.store.recipient(user, link):
            return None
        now = self._now()
        refresh = self._refresh(role.game, target.kind)
        if refresh is None or (now - timedelta(minutes=refresh)).date().isoformat() != target.day:
            return None
        if auto and (now.date().isoformat() != target.day or not self._due(user, prefs, now)):
            return None
        return next((cred for r, cred in self.store.roles(user, role.role_id) if r == role), None)

    async def _call(self, target, cred, *, write=False):
        try:
            action = self.platform.submit if write else self.platform.probe
            result = await action(target, cred)
            if result.status in SUCCESS:
                if getattr(result, 'rewards_pending', False) is True:
                    return result
                return Result(result.status, tuple(result.rewards))
            if result.status in ('unknown', 'verify', 'expired', 'retryable', 'unavailable'):
                return Result(result.status)
            if not write and result.status == 'unsigned':
                return Result('unsigned')
        except Exception:
            # Even an exception before parsing may follow a successful submission.
            pass
        return Result('unknown')

    async def _one(self, principal, role, target, link, auto, recipient, renewed):
        user, day, key = principal.user_id, target.day, role.key(target.kind)

        def current():
            return self._current(user, role, target, link, auto)

        # The caller may have waited for a competing request. Check even
        # before returning a cached receipt to a now-unlinked caller.
        cred = current()
        if not cred:
            return None
        previous = self.store.previous(user, key, day)
        attempts = 0
        if previous:
            last = item(previous)
            if last['status'] in SUCCESS:
                return last if auto else dict(last, status='already', rewards=[])
            # Only a fresh authorization (pending -> active) detaches old
            # receipts. Token rotation also increments the grant version.
            if previous[-1] is not None:
                attempts = previous[-2]
                if auto:
                    slot = self.store.preferences(user)[0]['slot']
                    remaining = retries(slot, datetime.fromisoformat(last['executed_at']))
                    if (last['status'] not in ('retryable', 'unknown') or attempts >= 4
                            or not remaining or minute(self._now()) < remaining[0]):
                        return last
        if auto and self.store.paused(role, target.kind):
            return None

        result = await self._call(target, cred)
        if not current():
            return None
        if result.status == 'expired' and role.grant not in renewed and (role.game == 'nte' or cred.get('_parent')):
            try:
                if role.game == 'nte':
                    _, version = await self.login.renew(principal, role.grant, expected_version=role.version)
                else:
                    _, version = await self.login.renew_skland(principal, role.grant,
                        expected_version=role.version, role_id=role.uid, server_id=role.server)
                role = replace(role, version=version)
                renewed[role.grant] = version
                cred = current()
                if not cred:
                    return None
                result = await self._call(target, cred)
            except LoginError as error:
                result = Result('retryable' if error.error_kind == 'source_error' else 'expired')

        attempts += int(auto)
        claimed = False
        with transaction(self.db):
            if not current():
                return None
            if result.status == 'unsigned':
                claimed = self.db.execute('INSERT OR IGNORE INTO checkin_barriers VALUES(?,?)',
                                          (key, day)).rowcount == 1
                result = Result('unknown')
            # Commit the uncertain outcome before any platform write, including
            # cancellation or process death while waiting for a response.
            self.store.record(user, role, target, result, self._now(), attempts, None if claimed else recipient)
        if claimed:
            denied = False

            def guard():
                nonlocal denied
                denied = current() is None
                return not denied

            result = await self._call(target, dict(cred, _checkin_guard=guard), write=True)
            with transaction(self.db):
                if denied or result.status == 'retryable':
                    self.db.execute('DELETE FROM checkin_barriers WHERE target=? AND day=?', (key, day))
                if denied:
                    self.db.execute('DELETE FROM checkin_results WHERE user_id=? AND target=? AND day=?',
                                    (user, key, day))
                    return None
                if not current():
                    return None
                self.store.record(user, role, target, result, self._now(), attempts, recipient)
        if (target.game == 'wuthering_waves' and target.kind == 'game' and result.status in SUCCESS
                and getattr(result, 'rewards_pending', False) is True):
            now = self._now()
            self._reward_checks[user, key, day] = RewardCheck(
                role, target, link, auto, recipient, now, now + timedelta(minutes=REWARD_DELAYS[0]))
        return item(self.store.previous(user, key, day))

    def _reward_credentials(self, user, check):
        now = self._now()
        if now.date() != check.started.date() or now - check.started > timedelta(minutes=15):
            return None
        if check.recipient and not self.store.recipient(user, check.recipient):
            return None
        return self._current(user, check.role, check.target, check.link, check.auto)

    async def _refresh_rewards(self, now):
        # Best-effort enrichment only. Never retain credentials, resubmit a
        # check-in, replace the original receipt or create another delivery.
        for identity, check in list(self._reward_checks.items()):
            if now < check.due:
                continue
            user, key, day = identity
            lock = self._locks.setdefault(key, asyncio.Lock())
            async with lock:
                if self._reward_checks.get(identity) is not check:
                    continue
                cred = self._reward_credentials(user, check)
                if not cred:
                    del self._reward_checks[identity]
                    continue
                result = await self._call(check.target, cred)
                with transaction(self.db):
                    row = self.store.previous(user, key, day)
                    if not row or not self._reward_credentials(user, check) or row[-1] != check.role.version:
                        del self._reward_checks[identity]
                        continue
                    if result.status in SUCCESS:
                        rewards = item(row)['rewards']
                        extra = Counter(result.rewards) - Counter(rewards)
                        if extra:
                            rewards.extend(extra.elements())
                            self.db.execute("""UPDATE checkin_results SET rewards=?
                                WHERE user_id=? AND target=? AND day=? AND status IN ('signed','already')""",
                                (json.dumps(rewards), user, key, day))
                attempt = check.attempt + 1
                complete = result.status in SUCCESS and not getattr(result, 'rewards_pending', False)
                if complete or result.status in ('expired', 'verify', 'unavailable') or attempt >= len(REWARD_DELAYS):
                    del self._reward_checks[identity]
                else:
                    due = self._now() + timedelta(minutes=REWARD_DELAYS[attempt])
                    self._reward_checks[identity] = replace(check, due=due, attempt=attempt)

    @property
    def has_writable_projects(self):
        return any(self._refresh(g, k) is not None for g in GAMES for k in KINDS)

    def cleanup(self):
        now = self._now()
        if not self.has_writable_projects:
            self._reward_checks.clear()
        if self._cleaned != now.date():
            self.store.cleanup(now)
            self._cleaned = now.date()
            self._checked.clear()
        return now

    async def tick(self):
        now = self.cleanup()
        if not self.has_writable_projects:
            return
        await self._refresh_rewards(now)
        users = self.db.execute("""SELECT user_id,origin FROM checkin_settings JOIN users USING(user_id)
            WHERE enabled=1 AND disabled_at IS NULL""").fetchall()
        for user, origin in users:
            prefs = self.store.preferences(user)[0]
            if not self._due(user, prefs, now):
                continue
            # Only decrypt at new refresh/retry boundaries or after a grant
            # or settings change. Do not cache credentials or target lists.
            boundaries = [600, 840, 1200]
            boundaries.extend(self._refresh(g, k) or 0 for g in GAMES for k in KINDS)
            versions = tuple(self.db.execute("""SELECT grant_id,version FROM grants
                WHERE user_id=? AND state='active' ORDER BY grant_id""", (user,)))
            stamp = (max(t for t in boundaries if t <= minute(now)), versions, prefs, origin)
            if self._checked.get(user) == stamp:
                continue
            await self._batch(Principal(user, False), GAMES, KINDS, origin, True)
            self._checked[user] = stamp
            await asyncio.sleep(0)

    def notifications(self):
        day = self._now().date().isoformat()
        output = []
        users = self.db.execute('SELECT user_id,recipient FROM checkin_settings WHERE enabled=1 AND recipient IS NOT NULL')
        for user, link in users:
            if user in self._active:
                continue
            prefs, origin, _ = self.store.preferences(user)
            mode = prefs['notify']
            if mode == 'silent' or not self.store.recipient(user, link):
                continue
            if origin and not self.store.recipient(user, origin):
                continue
            items = []
            pending = False
            seen = set()
            for role, _ in self.store.roles(user):
                for kind in KINDS:
                    key = role.key(kind)
                    if key in seen or not selected(prefs, role, kind, True) or self._refresh(role.game, kind) is None:
                        continue
                    seen.add(key)
                    row = self.store.previous(user, key, day)
                    if not row:
                        pending |= not self.store.paused(role, kind)
                        continue
                    if not self.db.execute("""SELECT 1 FROM checkin_results WHERE user_id=? AND target=?
                            AND day=? AND recipient=?""", (user, key, day, link)).fetchone():
                        continue
                    entry = item(row)
                    if (user, key, day) in self._reward_checks:
                        pending = True
                        continue
                    if entry['status'] == 'retryable' and row[-2] < 4 and retries(
                            prefs['slot'], datetime.fromisoformat(entry['executed_at'])):
                        pending = True
                        continue
                    if mode == 'daily' or entry['status'] not in SUCCESS:
                        items.append(entry)
            if items and not (pending and mode == 'daily'):
                output.append(dict(user_id=user, link_id=link, day=day, notify=mode, items=items,
                                   key=digest(link, day, mode)))
        return output

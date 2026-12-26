import asyncio
import sqlite3
from datetime import datetime
from types import SimpleNamespace

import pytest

from game_assistant.checkin.service import CheckinService
from game_assistant.identity.models import Principal
from game_assistant.migrations.cloud_v4 import migrate_qq_redemption_schema
from game_assistant.migrations.current import initialize_cloud_schema
from game_assistant.migrations.offline import identity_schema_valid
from tests.test_account_auth import setup, authorize
from tests.test_cloud_skland_passport import cloud, parent, connect

A, B = Principal('a', False), Principal('b', False)
ENABLED = dict(enabled=True, confirm=True, games={'nte': {'game': True}})


def test_upgrade():
    for existing in (False, True):
        db = sqlite3.connect(':memory:')
        if existing:
            migrate_qq_redemption_schema(db)
        assert initialize_cloud_schema(db) == initialize_cloud_schema(db) == 5
        assert identity_schema_valid(db, 5)
    db = sqlite3.connect(':memory:')
    migrate_qq_redemption_schema(db)
    db.execute('CREATE TABLE checkin_delivery (bad TEXT)')
    with pytest.raises(sqlite3.OperationalError):
        initialize_cloud_schema(db)
    assert db.execute('PRAGMA user_version').fetchone() == (4,)
    assert not db.execute("SELECT name FROM sqlite_master WHERE name='checkin_settings'").fetchall()


class Fake:
    def __init__(self):
        self.writes = []
        self.probes = []
        self.state = 'unsigned'

    async def probe(self, target, credentials):
        self.probes.append(target)
        await asyncio.sleep(0)
        return SimpleNamespace(status=self.state, rewards=())

    async def submit(self, target, credentials):
        self.writes.append(target)
        await asyncio.sleep(0)
        return SimpleNamespace(status='signed', rewards=('bonus',))


@pytest.fixture
def svc(tmp_path):
    db, _, accounts, login = setup(tmp_path)
    initialize_cloud_schema(db)
    return CheckinService(accounts, login, platform=Fake(), projects={'nte.game': 0, 'nte.community': 0},
                          clock=lambda: datetime(2026, 12, 26, 9))


async def test_defaults(svc):
    row = await authorize(svc.login)
    settings = svc.settings(A)
    assert settings['enabled'] is False
    assert settings['slot'] == 'morning' and settings['notify'] == 'errors'
    with pytest.raises(ValueError, match='confirmation_required'):
        svc.configure(A, {**ENABLED, 'confirm': False})
    with pytest.raises(ValueError):
        svc.configure(B, {'excluded_accounts': [row['account_id']]})
    svc.configure(A, ENABLED)
    svc.configure(A, {'enabled': False})
    assert svc.configure(A, {'enabled': True})['games']['nte']['game']
    with pytest.raises(ValueError):
        svc.configure(A, {'games': {'nte': {'community': True}}})
    assert not svc.settings(B)['enabled']


async def test_scope(svc):
    svc.accounts.save_verified(A, 'tajiduo', dict(center_uid='a', role_id='1', server_id='x',
        roles=[dict(role_id='1', server_id='x'), dict(role_id='2', server_id='y')]))
    assert len((await svc.run(A))['items']) == 3
    assert [t.kind for t in svc.platform.writes].count('game') == 2
    assert [t.kind for t in svc.platform.writes].count('community') == 1
    first, second = svc.settings(A)['accounts']
    svc.configure(A, dict(excluded_accounts=[first['account_id']], excluded_roles=[second['roles'][0]['role_id']]))
    assert [i['kind'] for i in (await svc.run(A))['items']] == ['community']


async def test_race(svc):
    await authorize(svc.login)
    await authorize(svc.login, 'b')
    await asyncio.gather(*(svc.run(p, kind='game') for p in (A, B, A)))
    assert len(svc.platform.writes) == 1
    assert {svc.history(p)['items'][0]['status'] for p in (A,B)} == {'signed','unknown'}
    assert sum(bool(svc.history(p)['items'][0]['rewards']) for p in (A,B)) == 1


async def test_lost_reply(svc):
    await authorize(svc.login)

    async def lost(target, credentials):
        svc.platform.writes.append(target)
        raise TimeoutError('private')

    svc.platform.submit = lost
    assert (await svc.run(A, kind='game'))['items'][0]['status'] == 'unknown'
    reboot = CheckinService(svc.accounts, svc.login, platform=svc.platform, projects=svc.projects, clock=svc.clock)
    await reboot.run(A, kind='game')
    assert len(svc.platform.writes) == 1
    svc.platform.state = 'already'
    assert (await reboot.run(A, kind='game'))['items'][0]['status'] == 'already'


async def test_revoke(svc):
    row = await authorize(svc.login)
    await svc.run(A, kind='community')
    task = asyncio.create_task(svc.run(A, kind='game'))
    await asyncio.sleep(0)
    svc.accounts.revoke(A, row['account_id'])
    await task
    assert not svc.history(A)['items']
    assert len(svc.platform.writes) == 1


@pytest.mark.parametrize('slot,hour', [('night', 2), ('morning', 8), ('noon', 14), ('evening', 20)])
async def test_due(svc, slot, hour):
    await authorize(svc.login)
    svc.configure(A, {**ENABLED, 'slot': slot})
    svc.platform.state = 'retryable'
    for h in [0,hour,hour,10,14,20,23]:
        if h and h < hour:
            continue
        svc.clock = lambda: datetime(2026, 12, 26, h)
        await svc.tick()
    assert len(svc.platform.probes) == {'night':4, 'morning':4, 'noon':2, 'evening':1}[slot]
    svc.clock = lambda: datetime(2027, 1, 25, 0)
    await svc.tick()
    assert not svc.accounts.connection.execute('SELECT 1 FROM checkin_results').fetchall()


def bind(svc, link='qq', sender='12345', scene='group'):
    svc.store.app_id = 'onebot:test'
    group = 'g' if scene == 'group' else None
    with svc.db:
        svc.db.execute("INSERT INTO qq_link_codes VALUES(?,'a',?,'a','b',NULL,NULL)", (link, link))
        svc.db.execute("""INSERT INTO qq_link_attempts VALUES(?,?,'a','onebot:test',?,?,?,
                       'hash','a','b','confirmed')""", (link, link, scene, group, sender))
        svc.db.execute("""INSERT INTO qq_links VALUES(?,'a',?,'onebot:test',?,?,?,'a',NULL)""",
                       (link, link, scene, group, sender))


@pytest.mark.parametrize('mode', ['errors', 'daily'])
async def test_no_partial_delivery_during_submit(svc, mode):
    await authorize(svc.login)
    bind(svc)
    svc.configure(A, dict(enabled=True, confirm=True, notify=mode,
                          games={'nte': {'game': True, 'community': True}}))
    entered, release = asyncio.Event(), asyncio.Event()

    async def blocked(target, credentials):
        assert credentials['_checkin_guard']()
        if target.kind == 'community':
            entered.set()
            await release.wait()
        return SimpleNamespace(status='unknown', rewards=())

    svc.platform.submit = blocked
    task = asyncio.create_task(svc.tick())
    await asyncio.wait_for(entered.wait(), 3)
    try:
        assert svc.notifications() == []
    finally:
        release.set()
        await task
    notice, = svc.notifications()
    assert len(notice['items']) == 2 and notice['link_id'] == 'qq'
    assert notice['key'] == svc.notifications()[0]['key']


async def test_stale_exclusions(svc):
    first = await authorize(svc.login)
    second = await authorize(svc.login, mobile='13800000001')
    svc.configure(A, dict(excluded_accounts=[first['account_id']], excluded_roles=[second['role_id']]))
    svc.accounts.revoke(A, first['account_id'])
    new = svc.accounts.save_verified(A, 'tajiduo', dict(center_uid='13800000001', role_id='other'))
    settings = svc.settings(A)
    assert settings['excluded_roles'] == settings['excluded_accounts'] == []
    settings = svc.configure(A, dict(excluded_accounts=[first['account_id']],
                                     excluded_roles=[second['role_id'], new['role_id']]))
    assert settings['excluded_roles'] == [new['role_id']] and not settings['excluded_accounts']


async def test_qq_binding_is_pinned_and_revoke_preserves_other_receipts(svc):
    first = await authorize(svc.login)
    await authorize(svc.login, mobile='13800000001')
    bind(svc, scene='c2c')
    svc.configure(A, {**ENABLED, 'notify': 'daily'})
    await svc.tick()
    notice, = svc.notifications()
    assert len(notice['items']) == 2
    with svc.db:
        svc.db.execute("INSERT INTO checkin_delivery VALUES(?,'a','qq','token',1,'sent')", (notice['key'],))
    svc.accounts.revoke(A, first['account_id'])
    assert svc.db.execute('SELECT key FROM checkin_delivery').fetchone() == (notice['key'],)
    assert len(svc.history(A)['items']) == 1
    with svc.db:
        svc.db.execute("UPDATE qq_links SET revoked_at='now'")
    bind(svc, 'other')
    assert svc.settings(A)['enabled'] and not svc.notifications()
    svc.configure(A, {'enabled': False})
    svc.configure(A, {'enabled': True}, link_id='other')
    with svc.db:
        svc.db.execute("UPDATE qq_links SET revoked_at='now' WHERE link_id='other'")
    assert not svc.settings(A)['enabled']
    with pytest.raises(ValueError):
        await svc.run(A, link_id='other')


async def test_guard_prevents_write_after_disable(svc):
    await authorize(svc.login)
    svc.configure(A, ENABLED)
    checked = []

    async def submit(target, credentials):
        svc.configure(A, {'enabled': False})
        checked.append(credentials['_checkin_guard']())
        return SimpleNamespace(status='unavailable', rewards=())

    svc.platform.submit = submit
    await svc.tick()
    assert checked == [False] and not svc.history(A)['items']
    assert not svc.db.execute('SELECT * FROM checkin_barriers').fetchall()


async def test_derived_grant(cloud):
    db, store, accounts, login = cloud
    initialize_cloud_schema(db)
    svc = CheckinService(accounts, login, platform=Fake(), projects={'endfield.game': 0})
    hg = parent(accounts)
    assert not svc.settings(A)['accounts']
    await connect(login, hg)
    await svc.run(A)
    assert [t.game_uid for t in svc.platform.writes] == ['role']
    accounts.revoke(A, hg['account_id'])
    assert not svc.settings(A)['accounts'] and not svc.history(A)['items']


async def test_probe_renewal_and_refresh_boundary(svc):
    row = await authorize(svc.login)
    svc.configure(A, {**ENABLED, 'slot': 'night'})
    svc.projects['nte.game'] = 300
    svc.clock = lambda: datetime(2026, 12, 26, 4, 59)
    await svc.tick()
    assert not svc.platform.probes
    svc.clock = lambda: datetime(2026, 12, 26, 5)
    original = svc.platform.probe

    async def expired(target, credentials):
        svc.platform.state = 'unsigned' if credentials['access_token'] == 'renewed' else 'expired'
        return await original(target, credentials)

    svc.platform.probe = expired
    await svc.tick()
    assert len(svc.platform.probes) == 2 and len(svc.platform.writes) == 1
    assert svc.accounts.grant_versions(A, 'tajiduo')[row['grant_id']] == 2
    assert (await svc.run(A, kind='community'))['items'][0]['status'] == 'signed'


async def test_operator_defaults_and_kuro_block(svc):
    await authorize(svc.login)
    svc.projects = {'wuthering_waves.community': 0}
    assert not any(cap['writable'] for kinds in svc.settings(A)['capabilities'].values() for cap in kinds.values())
    await svc.run(A)
    assert not svc.platform.probes


async def test_disabled_scheduler_cleanup_has_independent_clock(svc, tmp_path):
    from game_assistant.config import Settings
    from game_assistant.scheduler import AccountPollingScheduler

    svc.projects = {}
    scheduler = AccountPollingScheduler(svc.accounts, SimpleNamespace(), Settings(), tmp_path, checkin=svc)
    with svc.db:
        svc.db.execute("INSERT INTO checkin_barriers VALUES('expired','2026-11-26')")
    try:
        scheduler.clock = lambda: 100
        await scheduler.tick()
        assert not scheduler._pending and not scheduler._tasks
        assert not svc.db.execute('SELECT 1 FROM checkin_barriers').fetchone()
        assert scheduler._due == {} and scheduler._checkin_due == 160
        scheduler.clock = lambda: 159
        await scheduler.tick()
        assert scheduler._checkin_due == 160
    finally:
        await scheduler.shutdown()


async def test_revision_tracks_scope_but_not_credential_rotation(svc):
    first = await authorize(svc.login)
    original = svc.settings(A)['revision']
    await svc.login.renew(A, first['grant_id'])
    assert svc.settings(A)['revision'] == original
    second = await authorize(svc.login, mobile='13800000001')
    expanded = svc.settings(A)['revision']
    assert expanded != original
    excluded = svc.configure(A, {'excluded_roles': [second['role_id']]})['revision']
    assert excluded != expanded
    svc.projects['nte.game'] = 300
    changed = svc.settings(A)['revision']
    assert changed != excluded
    preselected = svc.configure(A, {'games': ENABLED['games']})['revision']
    confirmed = svc.configure(A, {'confirm': True})['revision']
    assert len({changed, preselected, confirmed}) == 3
    svc.accounts.revoke(A, first['account_id'])
    assert svc.settings(A)['revision'] != confirmed


async def test_renewal_does_not_drop_other_targets(svc):
    await authorize(svc.login)
    original = svc.platform.probe

    async def probe(target, credentials):
        svc.platform.state = 'unsigned' if credentials['access_token'] == 'renewed' else 'expired'
        return await original(target, credentials)

    svc.platform.probe = probe
    assert [i['status'] for i in (await svc.run(A))['items']] == ['signed', 'signed']
    assert len(svc.platform.probes) == 3


async def test_verified_safe_submit_retry(svc):
    await authorize(svc.login)
    svc.configure(A, ENABLED)
    original = svc.platform.submit

    async def safe(target, credentials):
        svc.platform.submit = original
        return SimpleNamespace(status='retryable', rewards=())

    svc.platform.submit = safe
    await svc.tick()
    assert svc.history(A)['items'][0]['status'] == 'retryable'
    svc.clock = lambda: datetime(2026, 12, 26, 10)
    await svc.tick()
    assert len(svc.platform.writes) == 1 and svc.history(A)['items'][0]['status'] == 'signed'


async def test_pause_survives_cleanup_until_reauthorization(svc):
    row = await authorize(svc.login)
    svc.configure(A, ENABLED)
    svc.platform.state = 'verify'
    await svc.tick()
    await svc.login.renew(A, row['grant_id'])
    await svc.tick()
    assert len(svc.platform.probes) == 1
    svc.clock = lambda: datetime(2027, 1, 25, 9)
    await svc.tick()
    assert len(svc.platform.probes) == 1 and not svc.history(A)['items']
    svc.accounts.save_verified(A, 'tajiduo', dict(center_uid='13800000000', role_id='77'))
    svc.platform.state = 'unsigned'
    await svc.tick()
    assert len(svc.platform.writes) == 1


async def test_repeated_manual_does_not_claim_previous_reward(svc):
    await authorize(svc.login)
    bind(svc)
    svc.configure(A, {**ENABLED, 'notify': 'daily'})
    await svc.tick()
    original, = svc.history(A)['items']
    assert original['status'] == 'signed' and original['rewards'] == ['bonus']
    repeated, = (await svc.run(A, kind='game'))['items']
    assert repeated == dict(original, status='already', rewards=[])
    assert svc.history(A)['items'] == svc.notifications()[0]['items'] == [original]
    assert len(svc.platform.writes) == 1


async def test_renewal_does_not_reset_attempts(svc):
    row = await authorize(svc.login)
    svc.configure(A, ENABLED)
    svc.platform.state = 'retryable'
    for hour in (9, 10, 14, 20):
        svc.clock = lambda: datetime(2026, 12, 26, hour)
        await svc.tick()
        await svc.login.renew(A, row['grant_id'])
        await svc.tick()
    assert len(svc.platform.probes) == 4
    assert svc.db.execute('SELECT attempts FROM checkin_results').fetchone()[0] == 4


async def test_ambiguous_sender_and_late_unlink(svc):
    await authorize(svc.login)
    bind(svc)
    bind(svc, 'second', '23456')
    with pytest.raises(ValueError, match='invalid_binding'):
        svc.configure(A, ENABLED, link_id='qq')
    with svc.db:
        svc.db.execute("UPDATE qq_links SET revoked_at='now' WHERE link_id='second'")
    svc.configure(A, ENABLED, link_id='qq')
    original = svc.platform.probe

    async def unlink(target, cred):
        with svc.db:
            svc.db.execute("UPDATE qq_links SET revoked_at='now' WHERE link_id='qq'")
        return await original(target, cred)

    svc.platform.probe = unlink
    await svc.tick()
    assert not svc.platform.writes and not svc.settings(A)['enabled']

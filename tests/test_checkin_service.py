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

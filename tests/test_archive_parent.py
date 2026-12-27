"""Real cloud account ownership and encrypted grant store, entirely synthetic data."""
import json
from types import SimpleNamespace

from fastapi import HTTPException
import pytest

from game_assistant import archive_passport
from game_assistant.archive_parent import ArchiveParent
from game_assistant.auth.service import LoginError
from game_assistant.auth.store import CredentialStoreError
from game_assistant.identity.models import Principal
from tests.test_account_auth import setup


OWNER = Principal('a', False)
ADMIN = Principal('b', True)
TOKEN = 'synthetic-private-passport'
SUBJECT = 'synthetic-private-subject'
ERROR = '终末地鹰角授权已改变或不可用，请重新选择账号'


@pytest.fixture
def cloud(tmp_path):
    db, store, accounts, _ = setup(tmp_path)
    try:
        yield db, store, accounts, ArchiveParent(accounts)
    finally:
        db.close()


def save(accounts, principal=OWNER, **changes):
    data = {'uid': SUBJECT, 'role_id': '100001', 'server_id': '1', 'channel': 'official',
            'hg_token': TOKEN, 'nickname': '测试角色'}
    return accounts.save_verified(principal, 'hypergryph', {**data, **changes})


def choose(parent, role, principal=OWNER):
    return parent.choose(principal, role['account_id'], role['role_id'])


def denied(function, *args):
    with pytest.raises(CredentialStoreError) as exc:
        function(*args)
    assert str(exc.value) == ERROR and 'private' not in repr(exc.value)


def test_safe_projection_is_owner_only_and_does_not_reuse_another_provider(cloud, monkeypatch):
    db, store, accounts, parent = cloud
    assert parent.options(OWNER) == []
    grant = save(accounts)
    foreign = save(accounts, ADMIN, nickname='其他人')
    community = accounts.save_verified(OWNER, 'skland', {
        'user_id': 'community', 'role_id': '100001', 'server_id': '1', 'cred': 'synthetic-private-cred',
    })
    other = accounts.save_verified(OWNER, 'tajiduo', {'center_uid': 'other', 'role_id': '200002'})
    original = store.load_grant
    reads = []

    def record(owner, grant_id):
        reads.append((owner, grant_id))
        return original(owner, grant_id)

    monkeypatch.setattr(store, 'load_grant', record)
    before = db.total_changes
    assert parent.options(OWNER) == [{
        'account_id': grant['account_id'], 'role_id': grant['role_id'], 'display_name': '测试角色',
        'game_uid': '100001', 'channel': 'official',
    }]
    assert reads == [('a', grant['grant_id'])]
    reads.clear()
    binding = choose(parent, grant)
    assert reads == [('a', grant['grant_id'])]
    reads.clear()
    assert set(binding) == {'account_id', 'role_id', 'game_uid', 'channel', 'grant_id',
                            'subject', 'server', 'authorization_id'}
    assert binding['subject'] == SUBJECT and binding['game_uid'] == '100001'
    assert TOKEN not in json.dumps(binding)
    assert parent.token('a', binding) == TOKEN
    denied(choose, parent, grant, ADMIN)
    denied(choose, parent, foreign)
    denied(choose, parent, community)
    denied(choose, parent, other)
    denied(parent.token, 'b', binding)
    assert reads == [('a', grant['grant_id'])]
    assert db.total_changes == before


async def test_same_passport_source_for_archive_and_skland_without_opening_other_providers(cloud, monkeypatch):
    db, store, accounts, parent = cloud
    grant = save(accounts)
    login = accounts.login
    reads, original = [], store.load_grant

    def record(owner, grant_id):
        reads.append((grant_id, db.in_transaction))
        return original(owner, grant_id)

    async def exchange(credentials, role_id, server_id):
        assert credentials['hg_token'] == TOKEN
        return {'cred': 'community-cred', 'user_id': 'community', 'role_id': role_id, 'server_id': server_id}

    monkeypatch.setattr(store, 'load_grant', record)
    monkeypatch.setattr(login, '_exchange_skland', exchange)
    linked = await login.connect_skland_passport(OWNER, grant['account_id'], grant['role_id'])
    # Once before contacting SKLand, then again inside the account write transaction.
    assert reads == [(grant['grant_id'], False), (grant['grant_id'], True)]
    derived = store.load_grant('a', linked['grant_id'])
    assert derived['_parent'] == choose(parent, grant)

    monkeypatch.setattr(store, 'load_grant', lambda *_: pytest.fail('opened an unrelated credential'))
    with pytest.raises(LookupError):
        await login.connect_skland_passport(OWNER, linked['account_id'], linked['role_id'])
    with pytest.raises(LookupError):
        await login.connect_skland_passport(ADMIN, grant['account_id'], grant['role_id'])


async def test_disabling_owner_during_skland_exchange_still_reports_authorization_change(cloud, monkeypatch):
    db, _, accounts, _ = cloud
    grant = save(accounts)

    async def exchange(credentials, role_id, server_id):
        db.execute("UPDATE users SET disabled_at='2026-01-01' WHERE user_id='a'")
        db.commit()
        return {'cred': 'community-cred', 'user_id': 'community', 'role_id': role_id, 'server_id': server_id}

    monkeypatch.setattr(accounts.login, '_exchange_skland', exchange)
    with pytest.raises(LoginError) as error:
        await accounts.login.connect_skland_passport(OWNER, grant['account_id'], grant['role_id'])
    assert error.value.status == 409 and error.value.error_kind == 'authorization_changed'
    assert db.execute("SELECT count(*) FROM grants WHERE provider='skland'").fetchone() == (0,)


def test_same_subject_on_different_website_users_remains_isolated(cloud):
    _, _, accounts, parent = cloud
    owned = save(accounts)
    other = save(accounts, ADMIN, hg_token='synthetic-private-other')
    assert parent.options(OWNER)[0]['account_id'] == owned['account_id']
    assert parent.options(ADMIN)[0]['account_id'] == other['account_id']
    assert parent.token('b', choose(parent, other, ADMIN)) == 'synthetic-private-other'
    denied(parent.token, 'b', choose(parent, owned))


def test_one_default_choice_per_grant_but_every_explicit_verified_role_is_checked(cloud):
    _, _, accounts, parent = cloud
    grant = save(accounts, roles=[
        {'role_id': '100002', 'server_id': '1', 'nickname': '其他角色'},
        {'role_id': '100001', 'server_id': '1', 'nickname': '已选角色'},
        {'role_id': '100003', 'server_id': '2', 'channel': 'bilibili', 'nickname': '渠道角色'},
    ])
    options = parent.options(OWNER)
    assert len(options) == 1 and options[0]['display_name'] == '已选角色'
    primary = next(a for a in accounts.list_accounts(OWNER) if a['account_id'] == grant['account_id'])
    sibling = next(r for r in primary['roles'] if r['game_uid'] == '100002')
    accounts.select_role(OWNER, primary['account_id'], sibling['role_id'])
    assert parent.options(OWNER)[0]['game_uid'] == '100002'

    other = save(accounts, uid='subject-two', role_id='100004', channel='bilibili')
    assert len(parent.options(OWNER)) == 2
    assert choose(parent, other)['channel'] == 'bilibili'
    denied(parent.choose, OWNER, other['account_id'], grant['role_id'])


@pytest.mark.parametrize('change', ['replace', 'revoke', 'expire', 'disable', 'roles', 'channel', 'missing-token'])
def test_revalidate_after_replacement_revocation_disable_or_identity_change(cloud, change):
    db, store, accounts, parent = cloud
    grant = save(accounts)
    old = choose(parent, grant)
    if change == 'replace':
        updated = save(accounts)
        assert updated['grant_id'] == grant['grant_id']
        assert choose(parent, updated)['authorization_id'] != old['authorization_id']
    elif change == 'revoke':
        accounts.revoke(OWNER, grant['account_id'])
    elif change == 'expire':
        db.execute("UPDATE grants SET state='expired'")
        db.commit()
    elif change == 'disable':
        db.execute("UPDATE users SET disabled_at='2026-02-01' WHERE user_id='a'")
        db.commit()
    else:
        credentials = store.load_grant('a', grant['grant_id'])
        if change == 'roles':
            credentials['_verified_roles'] = []
        elif change == 'channel':
            credentials['_verified_roles'][0]['channel'] = 'bilibili'
        else:
            credentials.pop('hg_token')
        store.save_grant('a', grant['grant_id'], credentials, grant['version'])
    denied(parent.token, 'a', old)
    if change != 'replace':
        denied(choose, parent, grant)
        if change == 'disable':
            denied(parent.options, OWNER)
        else:
            assert parent.options(OWNER) == []


@pytest.mark.parametrize('field', [
    'grant_id', 'authorization_id', 'subject', 'account_id', 'role_id', 'server', 'game_uid', 'channel',
    'unexpected',
])
def test_parent_metadata_is_exact_not_body_controlled(cloud, field):
    _, _, accounts, parent = cloud
    binding = choose(parent, save(accounts))
    denied(parent.token, 'a', {**binding, field: 'synthetic-private-invalid'})
    denied(parent.token, 'a', None)
    if field in binding:
        binding.pop(field)
        denied(parent.token, 'a', binding)


def test_legacy_grant_supported_without_writes_and_new_login_invalidates_it(cloud):
    db, store, accounts, parent = cloud
    grant = save(accounts)
    saved = store.load_grant('a', grant['grant_id'])
    saved.pop('_authorization_id')
    store.save_grant('a', grant['grant_id'], saved, grant['version'])
    before = db.total_changes
    binding = choose(parent, grant)
    assert binding['authorization_id'] == 'legacy:' + grant['grant_id']
    assert parent.token('a', binding) == TOKEN
    assert db.total_changes == before
    save(accounts)
    denied(parent.token, 'a', binding)


def test_disappeared_role_cannot_win_deduplication_or_keep_parent_alive(cloud):
    _, _, accounts, parent = cloud
    previous = save(accounts, role_id='100001')
    old_binding = choose(parent, previous)
    # The previous default account still exists, but its role vanished from
    # the new verified list. A later account of the same grant remains usable.
    newer = save(accounts, role_id='100005', server_id='2', nickname='新角色')
    assert newer['grant_id'] == previous['grant_id']
    denied(choose, parent, previous)
    denied(parent.token, 'a', old_binding)
    [option] = parent.options(OWNER)
    assert option['account_id'] == newer['account_id']
    assert option['game_uid'] == '100005'


def test_same_authorization_is_reread_on_each_use_without_copying_the_token(cloud):
    _, store, accounts, parent = cloud
    grant = save(accounts)
    binding = choose(parent, grant)
    saved = store.load_grant('a', grant['grant_id'])
    assert parent.token('a', binding) == TOKEN
    updated = 'synthetic-private-rotated'
    store.save_grant('a', grant['grant_id'], {**saved, 'hg_token': updated}, grant['version'])
    assert parent.token('a', binding) == updated
    assert updated not in json.dumps(binding) and TOKEN not in json.dumps(binding)


@pytest.mark.parametrize('value', [None, '', 123, True, '  ', 'private\r\nunsafe', '100001',
                                   'space inside', '非 ASCII', pytest.param('x' * 8193, id='too-long')])
def test_missing_or_invalid_tokens_are_not_offered(cloud, value):
    _, _, accounts, parent = cloud
    grant = save(accounts, hg_token=value)
    assert parent.options(OWNER) == []
    denied(choose, parent, grant)


def test_unavailable_cloud_envelope_never_falls_back_to_the_local_installation(cloud, monkeypatch):
    _, store, accounts, parent = cloud
    grant = save(accounts)
    binding = choose(parent, grant)
    monkeypatch.setattr(store, 'load', lambda: pytest.fail('attempted to read local credentials'))
    monkeypatch.setattr(store, 'key_path', None)
    assert parent.options(OWNER) == []
    denied(choose, parent, grant)
    denied(parent.token, 'a', binding)


def test_corrupt_grant_cannot_hide_valid_options_or_leak_details(cloud):
    db, _, accounts, parent = cloud
    grant = save(accounts)
    other = save(accounts, uid='other', role_id='200001', nickname=TOKEN)
    binding = choose(parent, grant)
    db.execute('UPDATE grants SET encrypted_payload=? WHERE grant_id=?', (TOKEN.encode(), grant['grant_id']))
    db.commit()
    denied(choose, parent, grant)
    denied(parent.token, 'a', binding)
    options = parent.options(OWNER)
    assert [entry['account_id'] for entry in options] == [other['account_id']]
    assert TOKEN not in json.dumps(options)


@pytest.mark.parametrize('when', ['lookup', 'bind', 'refresh'])
async def test_revoke_while_connecting_or_refreshing_blocks_returned_data(cloud, tmp_path, monkeypatch, when):
    _, store, accounts, parent = cloud
    grant = save(accounts)
    settings = SimpleNamespace(cloud_data_root=tmp_path, cloud_credentials_key_path=store.key_path)
    service = archive_passport.ArchivePassport(settings, cloud=True, parent=lambda: parent)
    role = {'uid': '888888', 'channel': 'official', 'display_name': '测试博士'}

    async def roles(token):
        assert token == TOKEN
        if when == 'lookup':
            accounts.revoke(OWNER, grant['account_id'])
        return [role]

    async def history(token, uid, channel, **kwargs):
        assert (token, uid, channel) == (TOKEN, role['uid'], role['channel'])
        discarded.clear()
        accounts.revoke(OWNER, grant['account_id'])
        return {'uid': uid, 'list': [{'charName': 'blocked-result'}]}

    discarded = []
    monkeypatch.setattr(service.history_cache, 'discard', discarded.append)
    monkeypatch.setattr(archive_passport, 'arknights_roles', roles)
    monkeypatch.setattr(archive_passport, 'arknights_history', history)

    async def call(action, **fields):
        return await service.handle('a', 'session', {'action': action, **fields}, principal=OWNER)

    with pytest.raises(HTTPException) as error:
        result = await call('endfield', account_id=grant['account_id'], role_id=grant['role_id'])
        assert when != 'lookup'
        if when == 'bind':
            accounts.revoke(OWNER, grant['account_id'])
        result = await call('bind', attempt=result['attempt'], uid=role['uid'], channel=role['channel'])
        assert when == 'refresh'
        await call('refresh', revision=result['connection']['revision'])

    assert error.value.status_code == 409
    if when == 'refresh':
        assert discarded == [OWNER.user_id]
    assert not any(value in str(error.value.detail) for value in (TOKEN, SUBJECT, 'blocked-result'))
    assert await call('sources') == {'sources': []}
    status = await call('status')
    if when == 'refresh':
        assert status['stale'] and not service.reading
    else:
        assert status['connection'] is None

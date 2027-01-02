"""Exercise online backups with synthetic identities and an offline Hypergryph."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

from game_assistant.archive_passport import ArchivePassport
from game_assistant.cloud_app import create_cloud_app
from game_assistant.identity.store import IdentityStore
from game_assistant.snapshots import SnapshotStore
from scripts.cloud.backup import OperationError, backup, digest
from scripts.cloud.restore import restore
from tests.test_account_queries import cloud_settings
from tests.test_archive_passport import OWNER, SITE, UID, authorize, hg, login, request as call, safe


def test_bound_passport_refreshes_after_isolated_restore_and_stays_forgotten(tmp_path, hg):
    settings = cloud_settings(tmp_path)
    app = create_cloud_app(settings, start_scheduler=False)
    owner = app.state.identity.bootstrap_admin(OWNER['username'], OWNER['password'])
    root, key = Path(settings.cloud_data_root), Path(settings.cloud_credentials_key_path)
    with TestClient(app, base_url=SITE) as client:
        login(client, owner)
        connection = authorize(client)
        manifest = backup(root, settings.cloud_db_path, tmp_path / 'backup', key)
    assert manifest['credential_readability'] == 'verified' and not manifest['key_included']
    assert 'data/draw-credentials.db' in {row['path'] for row in manifest['files']}
    safe(manifest)
    restored = tmp_path / 'restored'
    report = restore(tmp_path / 'backup', restored, key, live_root=root)
    assert report['credential_readability'] == 'verified'
    safe(report)
    for base in (tmp_path / 'backup', restored):
        raw = (base / 'data/draw-credentials.db').read_bytes()
        safe(raw)
        assert UID.encode() not in raw
    isolated = settings.model_copy(update={
        'cloud_db_path': str(restored / 'identity.db'),
        'cloud_data_root': str(restored / 'data'),
    })
    with TestClient(create_cloud_app(isolated, start_scheduler=False), base_url=SITE) as client:
        login(client, owner)
        assert call(client, 'status')['connection'] == connection
        assert call(client, 'refresh', revision=connection['revision'])['history']['uid'] == UID
        assert hg.start.call_count == hg.exchange.call_count == 1
        call(client, 'forget', revision=connection['revision'])
        manifest = backup(isolated.cloud_data_root, isolated.cloud_db_path, tmp_path / 'after', key)
    assert manifest['credential_readability'] == 'no_active_grants'
    report = restore(tmp_path / 'after', tmp_path / 'forgotten', key)
    assert report['credential_readability'] == 'no_active_grants'
    after = isolated.model_copy(update={'cloud_data_root': str(tmp_path / 'forgotten/data')})
    assert ArchivePassport(after, cloud=True).status(owner.user_id)['connection'] is None
    assert ArchivePassport(settings, cloud=True).status(owner.user_id)['connection'] == connection


@pytest.fixture
def site(tmp_path):
    settings = cloud_settings(tmp_path)
    root = Path(settings.cloud_data_root)
    root.mkdir()
    SnapshotStore(str(root / 'snapshots.db'))._conn.close()
    with IdentityStore(settings.cloud_db_path).connect(write=True) as db:
        db.executemany("INSERT INTO users(user_id, username, password_hash) VALUES(?, ?, 'synthetic')",
                       [('a', 'alice'), ('b', 'bob')])
    return root, settings.cloud_db_path, settings.cloud_credentials_key_path, ArchivePassport(settings, cloud=True).vault


@pytest.mark.parametrize('empty_file', [False, True])
def test_backup_before_first_binding_or_after_interrupted_database_creation(tmp_path, site, empty_file):
    root, identity, key, vault = site
    if empty_file:
        vault.path.touch()
    manifest = backup(root, identity, tmp_path / 'backup', key)
    report = restore(tmp_path / 'backup', tmp_path / 'restored', key)
    assert manifest['credential_readability'] == report['credential_readability'] == 'no_active_grants'
    assert (tmp_path / 'restored/data/draw-credentials.db').exists() is empty_file
    assert vault.path.exists() is empty_file


@pytest.mark.parametrize('phase', ['backup', 'restore'])
@pytest.mark.parametrize('fault,code', [
    ('swap', 'credential_readability_failed'),
    ('missing_owner', 'auxiliary_scope_not_found'),
    ('wrong_scope', 'auxiliary_scope_not_found'),
    ('version', 'credential_readability_failed'),
    ('schema', 'unsupported_auxiliary_schema'),
])
def test_passport_ownership_and_ciphertext_rechecked_at_both_boundaries(tmp_path, site, phase, fault, code):
    root, identity, key, vault = site
    vault.write('a', {'token': 'synthetic-a'})
    vault.write('b', {'token': 'synthetic-b'})
    path = vault.path
    if phase == 'restore':
        manifest = backup(root, identity, tmp_path / 'backup', key)
        path = tmp_path / 'backup/data/draw-credentials.db'
    with closing(sqlite3.connect(path)) as db, db:
        if fault == 'swap':
            a, b = db.execute('SELECT sealed FROM passports ORDER BY owner').fetchall()
            db.execute("UPDATE passports SET sealed = CASE owner WHEN 'a' THEN ? ELSE ? END", (b[0], a[0]))
        elif fault == 'missing_owner':
            db.execute("UPDATE passports SET owner = 'missing' WHERE owner = 'a'")
        elif fault == 'wrong_scope':
            db.execute("UPDATE passports SET scope = 'other'")
        elif fault == 'version':
            db.execute("UPDATE passports SET version = version + 1")
        else:
            db.execute('CREATE TABLE unexpected(value TEXT)')
    if phase == 'restore':
        # Recompute the ordinary digest to exercise the independent authorization check.
        row = next(row for row in manifest['files'] if row['path'] == 'data/draw-credentials.db')
        row.update(sha256=digest(path), size=path.stat().st_size)
        (tmp_path / 'backup/manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    with pytest.raises(OperationError, match=code):
        if phase == 'backup':
            backup(root, identity, tmp_path / 'output', key)
        else:
            restore(tmp_path / 'backup', tmp_path / 'output', key)
    assert not (tmp_path / 'output').exists()

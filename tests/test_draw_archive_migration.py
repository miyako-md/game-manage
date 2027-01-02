"""Offline archive migrations only touch synthetic, quiescent databases."""
from contextlib import closing
import json
import sqlite3

import pytest

from game_assistant.draw_archive import DrawArchive, LOCAL
from game_assistant.migrations import cli
from game_assistant.migrations.current import initialize_cloud_schema
from game_assistant.snapshots import SnapshotStore
from tests.test_cloud_migration import case as history_case


AK, RAIL = 'arknights', 'star_rail'
UID = '00900123456789012345'
DATABASE = 'assistant.db'
PLAN = dict(target='合成试验目标', goal=90, tickets=7, currency=4800, extra=5, income=12)


def mapping_row(game=AK, uid=UID, user='alice-id', database=DATABASE):
    return dict(kind='draw_archive', owner='local', database=database, game=game, uid=uid, user_id=user)


def save(path, game=AK, uid=UID, owner=LOCAL, name='演示角色'):
    store = DrawArchive(path)
    draw = dict(id='9250000000000000001', pool='normal' if game == AK else '11',
                rank=6 if game == AK else 5, name=name, time='2026-01-02 03:04:05', banner='模拟卡池', order=0)
    data = dict(uid=uid, timezone=8 if game == AK else -5, records=[draw], plan=PLAN)
    preview = store.change(owner, game, 'preview', data)
    store.change(owner, game, 'import', dict(data, preview_id=preview['preview_id']))
    return store.profile(owner, game, uid)


@pytest.fixture
def migration(tmp_path):
    source = tmp_path / 'legacy'
    source.mkdir()
    identity = tmp_path / 'identity.db'
    with closing(sqlite3.connect(identity)) as db, db:
        initialize_cloud_schema(db)
        db.executemany("INSERT INTO users(user_id,username,password_hash) VALUES(?,?,'synthetic')",
                       [('alice-id', 'alice'), ('bob-id', 'bob'), ('disabled-id', 'disabled')])
        db.execute("UPDATE users SET disabled_at='2026-01-01' WHERE user_id='disabled-id'")
    SnapshotStore(str(source / DATABASE))._conn.close()
    return source, dict(version=1, identity_database=str(identity), datasets=[]), tmp_path / 'new'


def refused(case, code):
    source, mapping, target = case
    report = cli.preview(source, mapping)
    assert not report['ready']
    assert code in {issue['code'] for issue in report['issues']}
    assert UID not in json.dumps(report) and '演示角色' not in json.dumps(report, ensure_ascii=False)
    with pytest.raises(cli.MigrationError, match='migration_requires_manual_review'):
        cli.apply(source, mapping, target)
    assert not target.exists()


def test_profiles_migrate_by_exact_game_and_uid_without_a_game_grant(migration):
    source, mapping, target = migration
    path = source / DATABASE
    one = save(path)
    two = save(path, RAIL)
    three = save(path, AK, '8765')
    mapping['datasets'] = [mapping_row(), mapping_row(RAIL, user='bob-id'), mapping_row(AK, '8765', 'bob-id')]
    source_bytes = path.read_bytes()
    preview = cli.preview(source, mapping)
    assert preview['ready'] and preview['migrated'] == 3
    assert not target.exists()
    report = cli.apply(source, mapping, target)
    assert report['checks']['reconciled'] and not report['reauthorization_required']
    assert path.read_bytes() == source_bytes
    assert cli.apply(source, mapping, target)['already_applied']
    cloud = DrawArchive(target / 'snapshots.db')
    assert cloud.profile('alice-id', AK, UID) == one
    assert cloud.profile('bob-id', RAIL, UID) == two
    assert cloud.profile('bob-id', AK, '8765') == three
    assert cloud.profiles('alice-id', RAIL) == cloud.profiles(LOCAL, AK) == []
    assert [row['uid'] for row in cloud.profiles('bob-id', AK)] == ['8765']
    raw = (target / 'report.json').read_text(encoding='utf-8')
    assert all(value not in raw for value in (UID, '演示角色', PLAN['target'], one['revision']))
    with closing(sqlite3.connect(target / 'cloud.db')) as db:
        for table in ('grants', 'accounts', 'roles'):
            assert db.execute('SELECT count(*) FROM ' + table).fetchone() == (0,)
    assert not (target / 'private').exists()


def test_empty_archive_preserves_existing_mapping_and_unknown_tables_still_block(migration):
    source, mapping, _ = migration
    path = source / DATABASE
    with DrawArchive(path).connection(write=True):
        pass
    report = cli.preview(source, mapping)
    assert report['ready'] and not report['migrated']
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE private_extra(x TEXT)')
    refused(migration, 'unknown_private_table')


@pytest.mark.parametrize('change', [
    {'owner': 'cloud-user'}, {'user_id': 'unknown'}, {'user_id': 'disabled-id'},
    {'user_id': ''}, {'game': 'endfield'}, {'uid': 123}, {'uid': '*'}, {'account_id': 'synthetic'},
])
def test_invalid_or_unowned_mapping_cannot_be_applied(migration, change):
    source, mapping, _ = migration
    save(source / DATABASE)
    mapping['datasets'] = [{**mapping_row(), **change}]
    refused(migration, 'invalid_or_unowned_dataset_mapping')


def test_unmapped_ambiguous_excluded_and_unused_profiles_are_blocked(migration):
    source, mapping, _ = migration
    save(source / DATABASE)
    save(source / DATABASE, AK, '222')
    mapping['datasets'] = [mapping_row()]
    refused(migration, 'unmapped_owner')
    mapping['datasets'].append(mapping_row(AK, '222'))
    mapping['datasets'].append(mapping_row(user='bob-id'))
    refused(migration, 'ambiguous_owner')
    mapping['datasets'][-1] = mapping_row(AK, '333')
    refused(migration, 'dataset_file_or_tables_missing')
    mapping['datasets'].pop()
    mapping['exclude_tables'] = [dict(database=DATABASE, table='draw_archive', reason='synthetic')]
    refused(migration, 'invalid_table_exclusion')


def test_existing_cloud_owner_is_never_reassigned(migration):
    source, mapping, _ = migration
    save(source / DATABASE, owner='bob-id')
    mapping['datasets'] = [mapping_row()]
    refused(migration, 'unmapped_owner')


@pytest.mark.parametrize('column,value', [
    ('records', 'not-json'), ('records', '[{"id":"untrusted"}]'), ('plan', '{"goal":0}'),
    ('high', 2), ('total', 3), ('latest', '2026-06-01 10:00:00'),
    ('timezone', 0), ('updated_at', 'not-a-date'), ('revision', 'unknown'),
])
def test_invalid_archive_data_blocks_publication(migration, column, value):
    source, mapping, _ = migration
    save(source / DATABASE)
    mapping['datasets'] = [mapping_row()]
    with closing(sqlite3.connect(source / DATABASE)) as db, db:
        db.execute('UPDATE draw_archive SET ' + column + '=?', (value,))
    refused(migration, 'invalid_legacy_payload')


def test_empty_archive_still_requires_exact_schema(migration):
    source, _, _ = migration
    with DrawArchive(source / DATABASE).connection(write=True) as db:
        db.execute('ALTER TABLE draw_archive ADD COLUMN private_note TEXT')
    refused(migration, 'legacy_schema_mismatch')


def test_existing_role_history_and_archive_in_the_same_source(history_case):
    source, _, mapping, target = history_case
    expected = save(source / 'legacy.db')
    mapping['datasets'].append(mapping_row(user='u', database='legacy.db'))
    report = cli.apply(source, mapping, target)
    assert report['migrated'] == 2 and report['checks']['reconciled']
    assert {group['kind'] for group in report['reconciliation']} == {'wuwa_history', 'draw_archive'}
    assert DrawArchive(target / 'snapshots.db').profile('u', AK, UID) == expected


def test_multiple_backups_count_exact_copies_and_reject_conflicts_or_split_ownership(migration):
    source, mapping, _ = migration
    profile = save(source / DATABASE)
    with closing(sqlite3.connect(source / DATABASE)) as original, closing(sqlite3.connect(source / 'copy.db')) as copy:
        original.backup(copy)
    mapping['datasets'] = [mapping_row(), mapping_row(database='copy.db')]
    report = cli.preview(source, mapping)
    assert report['ready'] and report['duplicates'] == 1 and report['migrated'] == 1
    mapping['datasets'][1]['user_id'] = 'bob-id'
    refused(migration, 'ambiguous_owner')
    mapping['datasets'][1]['user_id'] = 'alice-id'
    DrawArchive(source / 'copy.db').change(LOCAL, AK, 'plan', dict(
        uid=UID, revision=profile['revision'], plan=dict(PLAN, goal=120)))
    refused(migration, 'duplicate_content_conflict')


def test_profile_limit_holds_across_multiple_source_files(migration):
    source, mapping, _ = migration
    for index in range(21):
        database = DATABASE if index < 20 else 'second.db'
        save(source / database, uid=str(index))
        mapping['datasets'].append(mapping_row(uid=str(index), database=database))
    refused(migration, 'archive_profile_limit')


def test_valid_summary_does_not_excuse_an_invalid_draw(migration):
    source, mapping, _ = migration
    profile = save(source / DATABASE)
    mapping['datasets'] = [mapping_row()]
    profile['records'][0]['rank'] = 7
    raw = json.dumps(profile['records'], ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    with closing(sqlite3.connect(source / DATABASE)) as db, db:
        db.execute('UPDATE draw_archive SET records=?, high=0', (raw,))
    refused(migration, 'invalid_legacy_payload')


def test_cli_relative_mapping_and_redacted_reports(migration, tmp_path, capsys):
    source, mapping, target = migration
    profile = save(source / DATABASE)
    mapping.update(identity_database='identity.db', datasets=[mapping_row()])
    config, report = tmp_path / 'mapping.json', tmp_path / 'preview.json'
    config.write_text(json.dumps(mapping), encoding='utf-8')
    args = ['--source', str(source), '--mapping', str(config)]
    assert cli.main(['preview', *args, '--output', str(report)]) == 0
    assert cli.main(['apply', *args, '--destination', str(target)]) == 0
    out = capsys.readouterr()
    emitted = out.out + out.err + report.read_text(encoding='utf-8')
    for file in ('report.json', 'migration-manifest.json'):
        emitted += (target / file).read_text(encoding='utf-8')
    assert all(value not in emitted for value in (UID, 'alice-id', '演示角色', PLAN['target'], profile['revision']))
    assert DrawArchive(target / 'snapshots.db').profile('alice-id', AK, UID) == profile


def test_duplicate_json_owner_key_cannot_silently_change_the_destination(migration, tmp_path):
    source, mapping, target = migration
    save(source / DATABASE)
    mapping['datasets'] = [mapping_row()]
    config = tmp_path / 'mapping.json'
    raw = json.dumps(mapping).replace('"user_id": "alice-id"', '"user_id": "alice-id", "user_id": "bob-id"')
    config.write_text(raw, encoding='utf-8')
    assert cli.main(['apply', '--source', str(source), '--mapping', str(config), '--destination', str(target)]) == 2
    assert not target.exists()

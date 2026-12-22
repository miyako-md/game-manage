"""Restore drill of a pulled set with a separately kept key. Synthetic data only."""
import base64
import json
import sqlite3

import pytest

from scripts.cloud import local_restore_drill as drill
from scripts.cloud import nightly_backup as nightly
from tests.test_cloud_operations import fixture

OLD, NEW = '20261013T000000Z-12345678', '20261014T000000Z-12345678'
KEY = base64.b64encode(b'k' * 32).decode()


@pytest.fixture
def sets(tmp_path):
    live, identity, key, _ = fixture(tmp_path)
    qq = tmp_path / 'qq.db'
    with sqlite3.connect(qq) as db:
        db.execute('CREATE TABLE sent(id INTEGER)')
    root = tmp_path / 'backups' / 'data'
    stage = root / NEW
    stage.mkdir(parents=True)
    nightly.build_set(stage, live, identity, key, qq)
    (root / OLD).mkdir()  # an older, unusable set must not be chosen
    return root


def run(monkeypatch, root, text):
    monkeypatch.setattr(drill.getpass, 'getpass', lambda prompt: text)
    return drill.main(['--root', str(root)])


def test_newest_set_restores_with_the_typed_key_and_leaves_nothing_behind(sets, monkeypatch, capsys):
    before = sorted(path.relative_to(sets) for path in sets.rglob('*'))
    assert run(monkeypatch, sets, f'  {KEY}\n') == 0
    output = capsys.readouterr()
    report = json.loads(output.out)
    assert (report['status'], report['set'], report['credential_readability']) == ('restored', NEW, 'verified')
    assert report['stale'] is True and report['databases'] >= 3
    assert KEY not in output.out + output.err
    assert [path.name for path in sets.parent.iterdir()] == ['data']
    assert sorted(path.relative_to(sets) for path in sets.rglob('*')) == before


@pytest.mark.parametrize('text,code', [(base64.b64encode(b'x' * 32).decode(), 'key_mismatch'),
                                       ('not a key', 'key_format_invalid'), (base64.b64encode(b'k' * 31).decode(), 'key_format_invalid')])
def test_a_wrong_key_fails_and_is_cleaned_up(sets, monkeypatch, capsys, text, code):
    assert run(monkeypatch, sets, text) == 2
    output = capsys.readouterr()
    assert output.err.strip() == 'restore_drill_failed ' + code and text not in output.out + output.err
    assert [path.name for path in sets.parent.iterdir()] == ['data']


def test_a_damaged_set_is_refused(sets, monkeypatch, capsys):
    with (sets / NEW / 'cloud/identity.db').open('ab') as target:
        target.write(b'x')
    assert run(monkeypatch, sets, KEY) == 2
    assert 'restore_drill_failed' in capsys.readouterr().err
    assert [path.name for path in sets.parent.iterdir()] == ['data']


def test_no_set_is_reported(tmp_path, monkeypatch, capsys):
    root = tmp_path / 'data'
    root.mkdir()
    assert run(monkeypatch, root, KEY) == 2
    assert capsys.readouterr().err.strip() == 'restore_drill_failed no_local_set'

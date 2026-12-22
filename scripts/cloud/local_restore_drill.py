"""Prove that a pulled backup restores with the key kept in the password manager.

Reads the newest local set, asks for the key (hidden input, never the DPAPI copy),
restores into a new private directory, checks every database and deletes only
what it created. It needs the project environment and never contacts the server.
"""
import argparse
import base64
import binascii
from contextlib import closing
import getpass
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

from scripts.cloud import local_pull_remote as remote
from scripts.cloud.local_pull import DEFAULT_ROOT, is_stale, safe_path


def newest_set(root):
    names = sorted(entry.name for entry in root.iterdir() if remote.NAME.fullmatch(entry.name))
    if not names:
        raise ValueError('no_local_set')
    return root / names[-1]


def decode_key(text):
    try:
        key = base64.b64decode(text.strip(), validate=True)
    except (binascii.Error, ValueError):
        raise ValueError('key_format_invalid') from None
    if len(key) != 32:
        raise ValueError('key_format_invalid')
    return key


def drill(root, key):
    from scripts.cloud.restore import restore
    root = safe_path(root)
    source = newest_set(root)
    remote.inspect_set(source, verify_hashes=True)
    # Beside the data root, on the same protected disk; owner-only.
    work = Path(tempfile.mkdtemp(prefix='restore-drill-', dir=root.parent))
    try:
        key_path = work / 'key' / 'grants.key'
        key_path.parent.mkdir(mode=0o700)
        with os.fdopen(os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600), 'wb') as output:
            output.write(key)
        result = restore(source / 'cloud', work / 'restored', key_path, live_root=root)
        databases = [path for path in (work / 'restored').rglob('*') if path.suffix in ('.db', '.sqlite3')]
        for path in (*databases, source / 'qq-state.db'):
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
                if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                    raise ValueError('database_integrity_failed')
        return {'status': 'restored', 'set': source.name, 'stale': is_stale(source.name),
                'databases': len(databases) + 1, 'credential_readability': result['credential_readability']}
    finally:
        shutil.rmtree(work)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default=DEFAULT_ROOT, help='Local data root of the pulled sets')
    args = parser.parse_args(argv)
    try:
        key = decode_key(getpass.getpass('请粘贴密码管理器里的密钥（不会显示）：'))
        print(json.dumps(drill(args.root, key)))
        return 0
    except Exception as error:
        # Only our fixed codes; other messages may carry paths or rows.
        code = str(error) if isinstance(error, ValueError) and str(error).replace('_', '').isalpha() and str(error).isascii() else 'unexpected_error'
        print('restore_drill_failed ' + code, file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

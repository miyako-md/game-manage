"""Cloud-only check-in settings, outcomes and write barriers."""
from .cloud_v4 import migrate_qq_redemption_schema

STATEMENTS = (
    """CREATE TABLE checkin_settings (
        user_id TEXT PRIMARY KEY NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        preferences TEXT NOT NULL, enabled INTEGER NOT NULL, origin TEXT, recipient TEXT)""",
    """CREATE TABLE checkin_results (
        user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        target TEXT NOT NULL, day TEXT NOT NULL,
        account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
        role_id TEXT REFERENCES roles(role_id) ON DELETE CASCADE,
        game TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, rewards TEXT NOT NULL,
        executed_at TEXT NOT NULL, attempts INTEGER NOT NULL, version INTEGER, recipient TEXT,
        PRIMARY KEY(user_id, target, day))""",
    """CREATE TABLE checkin_barriers (
        target TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY(target,day))""",
    """CREATE TABLE checkin_pauses (
        grant_id TEXT NOT NULL REFERENCES grants(grant_id) ON DELETE CASCADE,
        target TEXT NOT NULL, PRIMARY KEY(grant_id,target))""",
    """CREATE TRIGGER checkin_clear_pause AFTER UPDATE OF state ON grants
        WHEN NEW.state!='active'
        BEGIN
          DELETE FROM checkin_pauses WHERE grant_id=NEW.grant_id;
        END""",
    """CREATE TABLE checkin_delivery (
        key TEXT PRIMARY KEY NOT NULL, user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        link_id TEXT NOT NULL, token TEXT NOT NULL UNIQUE, attempted INTEGER NOT NULL, status TEXT NOT NULL)""",
    """CREATE TRIGGER checkin_revoke AFTER UPDATE OF state ON grants
        WHEN NEW.state NOT IN ('active','pending')
        BEGIN
          DELETE FROM checkin_results WHERE account_id IN
            (SELECT account_id FROM accounts WHERE grant_id=NEW.grant_id);
        END""",
    """CREATE TRIGGER checkin_reauthorize AFTER UPDATE OF state ON grants
        WHEN NEW.state='pending'
        BEGIN
          UPDATE checkin_results SET recipient=NULL,version=NULL WHERE account_id IN
            (SELECT account_id FROM accounts WHERE grant_id=NEW.grant_id);
        END""",
    """CREATE TRIGGER checkin_unlink AFTER UPDATE OF revoked_at ON qq_links
        WHEN NEW.revoked_at IS NOT NULL
        BEGIN
          DELETE FROM checkin_delivery WHERE link_id=NEW.link_id;
          UPDATE checkin_settings SET recipient=NULL WHERE recipient=NEW.link_id;
          UPDATE checkin_settings SET enabled=0, origin=NULL WHERE origin=NEW.link_id;
        END""",
)


def migrate_checkin_schema(connection):
    from game_assistant.accounts.service import transaction

    if not connection.in_transaction:
        connection.execute('PRAGMA foreign_keys=ON')
    if not connection.execute('PRAGMA foreign_keys').fetchone()[0]:
        raise RuntimeError('Check-in migration requires foreign keys')
    with transaction(connection):
        version = connection.execute('PRAGMA user_version').fetchone()[0]
        exists = connection.execute("SELECT 1 FROM sqlite_master WHERE name='schema_migrations'").fetchone()
        ledger = connection.execute('SELECT COALESCE(MAX(version),0) FROM schema_migrations').fetchone()[0] if exists else 0
        if max(version, ledger) > 5:
            raise RuntimeError('Cloud database schema is newer than this application supports')
        if version != ledger:
            raise RuntimeError('Cloud migration ledger mismatch')
        if version < 5:
            migrate_qq_redemption_schema(connection)
            for statement in STATEMENTS:
                connection.execute(statement)
            connection.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(5,strftime('%Y-%m-%dT%H:%M:%fZ','now'))")
            connection.execute('PRAGMA user_version=5')
    return 5

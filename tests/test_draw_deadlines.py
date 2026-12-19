"""Offline coverage for role-scoped draw deadline inbox delivery."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from game_assistant.cloud_app import create_cloud_app
from game_assistant.config import Settings
from game_assistant.draw_plans import Update, _access
from game_assistant.reminder_policy import ReminderRule
from game_assistant.scheduler import AccountPollingScheduler
from game_assistant.scoped_reminders import ReminderStore, ScopedReminderService
from tests.test_account_queries import cloud_settings, query_fixture
from tests.test_identity import write

NOW = datetime(2026, 10, 14, 8, tzinfo=timezone.utc)


def plan(*goals):
    return dict(balances=dict(currency=0, limited=None, standard=0, weapon=1),
                calibratedAt=int(NOW.timestamp()*1000), useMoon=False, income=[],
                targets=[dict(name=name, pool='limited', pulls=10,
                              deadline=int((NOW+timedelta(hours=hours)).timestamp()*1000))
                         for name, hours in goals])


def test_routes_opt_in_independent_of_stamina_quiet_revoke_and_no_external_delivery(tmp_path):
    app = create_cloud_app(cloud_settings(tmp_path), start_scheduler=False)
    principal = app.state.identity.bootstrap_admin('admin', 'Admin-password-123')
    with TestClient(app, base_url='https://cloud.example') as client:
        write(client, '/api/identity/login', dict(username='admin', password='Admin-password-123'))
        row = client.portal.call(app.state.accounts.save_verified, principal, 'tajiduo',
                                 dict(center_uid='subject', role_id='r', nickname='本人角色'))
        root = f"/api/accounts/{row['account_id']}/roles/{row['role_id']}"
        service = app.state.reminders
        service.clock = lambda: NOW
        path = root + '/reminders'
        inbox = path + '/inbox'
        def configure(**fields):
            response = write(client, path, fields, 'put')
            assert response.status_code == 200
            return response.json()['rule']
        budget = root + '/draw-plan'
        initial = client.get(budget).json()
        assert write(client, budget, dict(initial, plan=plan(('甲',24), ('乙',0), ('丙',-1), ('丁',25))), 'put').status_code == 200
        assert client.get(path).json()['rule']['draw_deadline_hours'] is None
        assert client.get(inbox).json()['messages'] == []
        for bad in (0, 169, True, '12'):
            assert write(client, path, dict(draw_deadline_hours=bad), 'put').status_code == 422
        configure(enabled=True, threshold_percent=80, quiet_start='15:00', quiet_end='17:00')
        rule = configure(draw_deadline_hours=24)
        assert rule['threshold_percent'] == 80 and rule['quiet_start'] == '15:00'
        assert client.get(inbox).json()['messages'] == []
        # An old client changing stamina leaves the independent draw rule on.
        assert configure(enabled=False)['draw_deadline_hours'] == 24
        messages = client.get(inbox).json()['messages']
        assert len(messages) == 1
        assert messages[0]['title'] == '卡池即将截止'
        assert '异环 · 甲' in messages[0]['body'] and '2026-10-15 16:00' in messages[0]['body']
        service.clock = lambda: NOW + timedelta(hours=2)
        assert client.get(inbox).json()['messages'] == messages
        configure(draw_deadline_hours=None)
        assert client.get(inbox).json()['messages'] == messages
        configure(draw_deadline_hours=24)
        assert len(client.get(inbox).json()['messages']) == 2
        assert service.store.pending(100, NOW) == []
        write(client, f"/api/accounts/{row['account_id']}/authorization", method='delete')
        assert client.get(inbox).status_code == 404
        assert client.get(path).json()['rule']['draw_deadline_hours'] is None
        assert write(client, path, dict(draw_deadline_hours=1), 'put').status_code == 404
        assert configure(draw_deadline_hours=None)['draw_deadline_hours'] is None


async def test_scheduler_evaluates_without_fetch_and_deduplicates_on_restart(tmp_path):
    import json
    accounts, scope, snapshots, query = await query_fixture(tmp_path)
    owner = snapshots, (scope.user_id, scope.account_id, scope.role_id, 'nte'), ('grant',1)
    def save(*goals):
        revision = json.loads(_access(owner).body)['revision']
        _access(owner, Update(revision=revision, plan=plan(*goals)))
    save(('甲', 25))
    path = tmp_path/'notices.db'
    service = ScopedReminderService(ReminderStore(path), accounts, snapshots=snapshots, clock=lambda: NOW)
    service.set_rule(scope, ReminderRule(draw_deadline_hours=24))
    assert service.inbox(scope) == []
    scheduler = AccountPollingScheduler(accounts, query, Settings(), tmp_path, reminders=service)
    scheduler.clock = lambda: 0
    scheduler._paused = lambda s: True
    service.clock = lambda: NOW + timedelta(hours=1)
    await scheduler.tick()
    assert len(service.inbox(scope)) == 1
    service.close()
    service = ScopedReminderService(ReminderStore(path), accounts, snapshots=snapshots,
                                    clock=lambda: NOW + timedelta(hours=12))
    service.check_draw_deadlines(scope)
    assert len(service.inbox(scope)) == 1
    save(('乙', 26), ('甲', 25))
    service.check_draw_deadlines(scope)
    assert len(service.inbox(scope)) == 2
    save(('甲', 27))
    service.check_draw_deadlines(scope)
    assert len(service.inbox(scope)) == 3
    service.close()

"""No real accounts, browser profiles, login requests or external HTTP."""
import asyncio
import json
import os
import sys
import threading
from types import ModuleType

import pytest

from game_assistant import star_rail_portal as rail
from game_assistant.star_rail_summary import POOL_LABELS


CN = '100000001'
OS = '600000001'


def request(action='login', region='cn', uid=''):
    return {'action': action, 'region': region, 'expected_uid': uid}


def sample(uid=CN):
    return {'uid': uid, 'pools': [{'label': '角色活动跃迁', 'pity': 14, 'records': []}], 'recent': []}


@pytest.fixture
def local(tmp_path, monkeypatch):
    root = tmp_path / 'portal'
    monkeypatch.setattr(rail, '_home', lambda _: root)
    monkeypatch.setattr(rail, '_available', lambda: True)
    calls = []

    async def visit(directory, region, login, expected_uid):
        assert directory.is_dir() and directory.parent == root
        calls.append((directory, region, login, expected_uid))
        return sample(CN if region == 'cn' else OS)

    monkeypatch.setattr(rail, '_visit', visit)
    return rail.Portal(tmp_path / 'test.db'), root, calls


def test_status_is_pure_and_contains_no_paths(local):
    portal, root, calls = local
    status = portal.status()
    assert status['available'] and not status['busy']
    assert status['regions']['cn'] == status['regions']['os'] == {'bound': False, 'saved': False, 'uid': ''}
    assert str(root) not in str(status)
    assert not root.exists() and not calls


@pytest.mark.parametrize('body', [
    None, [], {}, {'action': 'anything', 'region': 'cn'},
    {'action': 'refresh', 'region': 'cn'}, {'action': 'forget', 'region': 'os'},
    request(region='../'), request(region=[]), request(action={}), request(uid=123456789),
    request(uid='not a uid'), {**request(), 'profile': 'private'}, {**request(), 'url': 'https://private.invalid'},
])
async def test_only_known_region_actions_and_explicit_uid_checks(local, body):
    portal, root, calls = local
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(body)
    assert exc.value.reason == 'invalid'
    assert not root.exists() and not calls


async def test_only_explicit_login_creates_browser_data_and_refresh_never_creates(local):
    portal, root, calls = local
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request('refresh'))
    assert exc.value.reason == 'login'
    await portal.handle(request('forget'))
    assert not root.exists() and not calls
    result = await portal.handle({'action': 'login', 'region': 'cn'})
    assert result['summary'] == sample() and not result['busy']
    assert result['regions']['cn'] == dict(uid=CN, bound=True, saved=True)
    first = calls[0][0]
    assert calls == [(first, 'cn', True, '')]
    assert str(root) not in str(result)
    resumed = rail.Portal(root.parent / 'test.db')
    assert resumed.status()['regions']['cn'] == result['regions']['cn']
    refreshed = await resumed.handle(request('refresh', uid=CN))
    assert refreshed['summary'] == sample()
    assert calls[-1] == (first, 'cn', False, CN)
    assert 'summary' not in resumed.status()


async def test_forget_only_removes_selected_profile_and_works_after_uninstall(local, monkeypatch):
    portal, root, calls = local
    await portal.handle(request())
    await portal.handle(request(region='os'))
    cn, overseas = calls[0][0], calls[1][0]
    sibling = root / 'not-owned'
    sibling.mkdir()
    sentinel = sibling / 'untouched'
    sentinel.write_text('keep', encoding='utf-8')
    (cn / 'nested').mkdir()
    (cn / 'nested' / 'synthetic.txt').write_text('synthetic')
    monkeypatch.setattr(rail, '_available', lambda: False)
    status = await portal.handle(request('forget', uid=CN))
    assert not status['regions']['cn']['saved']
    assert status['regions']['os']['uid'] == OS
    assert not cn.exists() and overseas.is_dir() and sentinel.read_text() == 'keep'
    assert len(calls) == 2
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request())
    assert exc.value.reason == 'unavailable'


@pytest.mark.parametrize('action', ['login', 'refresh', 'forget'])
@pytest.mark.parametrize('uid', ['', OS])
async def test_stale_tab_cannot_reuse_overwrite_or_delete_new_binding(local, action, uid):
    portal, root, calls = local
    await portal.handle(request())
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request(action, uid=uid))
    assert exc.value.reason == 'mismatch'
    assert len(calls) == 1 and calls[0][0].exists()
    assert portal.status()['regions']['cn']['uid'] == CN


async def test_role_switch_during_a_refresh_keeps_existing_binding(local, monkeypatch):
    portal, _, calls = local
    await portal.handle(request())

    async def wrong_role(*args):
        return sample(OS)

    monkeypatch.setattr(rail, '_visit', wrong_role)
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request('refresh', uid=CN))
    assert exc.value.reason == 'mismatch'
    assert portal.status()['regions']['cn']['uid'] == CN
    assert calls[0][0].exists()


@pytest.mark.parametrize('failure, reason', [
    (rail.SummaryError('login'), 'login'), (rail.SummaryError('unsupported'), 'unsupported'),
    (TimeoutError('private'), 'timeout'), (RuntimeError('private'), 'failed'),
])
async def test_errors_are_redacted_and_unsuccessful_first_login_clears_profile(local, monkeypatch, failure, reason):
    portal, root, _ = local
    created = []

    async def fail(directory, *args):
        created.append(directory)
        raise failure

    monkeypatch.setattr(rail, '_visit', fail)
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request())
    assert exc.value.reason == reason
    assert 'private' not in str(exc.value) and str(root) not in str(exc.value)
    assert not created[0].exists() and not portal.status()['regions']['cn']['saved']


async def failed_login(portal, monkeypatch, reason='closed'):
    async def fail(*args):
        raise rail.PortalError(reason)

    monkeypatch.setattr(rail, '_visit', fail)
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request())
    return exc.value.reason


async def test_cleanup_waits_for_files_edge_still_holds(local, monkeypatch):
    portal, root, _ = local
    remove, attempts = rail.shutil.rmtree, []

    def busy(directory, *args, **kwargs):
        attempts.append(directory)
        if len(attempts) < 3:
            raise PermissionError('synthetic lock')
        remove(directory, *args, **kwargs)

    monkeypatch.setattr(rail, '_CLEANUP_DELAYS', (0, 0, 0))
    monkeypatch.setattr(rail.shutil, 'rmtree', busy)
    assert await failed_login(portal, monkeypatch) == 'closed'
    assert len(attempts) == 3 and not attempts[0].exists()
    assert not (root / 'cn.json').exists()


@pytest.mark.parametrize('reason', ['closed', 'timeout'])
async def test_failed_cleanup_keeps_the_login_error_and_leaves_no_empty_binding(local, monkeypatch, reason):
    portal, root, calls = local

    def locked(*args, **kwargs):
        raise PermissionError('synthetic lock')

    with monkeypatch.context() as patch:
        patch.setattr(rail, '_CLEANUP_DELAYS', (0,))
        patch.setattr(rail.shutil, 'rmtree', locked)
        assert await failed_login(portal, patch, reason) == reason
    assert not (root / 'cn.json').exists() and not portal.status()['regions']['cn']['saved']
    assert (await portal.handle(request()))['summary'] == sample()


async def test_an_explicit_disconnect_reports_a_lock_and_can_be_repeated(local, monkeypatch):
    portal, _, calls = local
    await portal.handle(request())

    def locked(*args, **kwargs):
        raise PermissionError('synthetic lock')

    with monkeypatch.context() as patch:
        patch.setattr(rail, '_CLEANUP_DELAYS', (0,))
        patch.setattr(rail.shutil, 'rmtree', locked)
        with pytest.raises(rail.PortalError) as exc:
            await portal.handle(request('forget', uid=CN))
    assert exc.value.reason == 'storage' and portal.status()['regions']['cn']['uid'] == CN
    await portal.handle(request('forget', uid=CN))
    assert not calls[0][0].exists()


async def test_concurrent_calls_are_rejected_and_cancellation_closes_the_worker(local, monkeypatch):
    portal, root, _ = local
    started, stopped = threading.Event(), threading.Event()

    async def block(*args):
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    monkeypatch.setattr(rail, '_visit', block)
    active = asyncio.create_task(portal.handle(request()))
    try:
        assert await asyncio.to_thread(started.wait, 5)
        assert portal.status()['busy']
        with pytest.raises(rail.PortalError) as exc:
            await rail.Portal(root.parent / 'test.db').handle(request('forget'))
        assert exc.value.reason == 'busy'
    finally:
        active.cancel()
        with pytest.raises(asyncio.CancelledError):
            await active
    assert stopped.is_set()
    assert not portal.status()['busy'] and not portal.status()['regions']['cn']['saved']


@pytest.mark.parametrize('action', ['refresh', 'forget'])
@pytest.mark.parametrize('problem', ['forged_id', 'replaced', 'linked_file', 'wrong_owner'])
async def test_disowned_or_redirected_directories_are_never_opened_or_removed(local, action, problem):
    portal, root, calls = local
    await portal.handle(request())
    directory = calls[0][0]
    unrelated = root / 'unrelated.txt'
    unrelated.write_text('keep')
    marker = root / 'cn.json'
    if problem == 'replaced':
        assert directory.is_absolute() and directory.parent == root
        directory.rename(root / 'old')
        directory.mkdir()
        (directory / 'outsider').write_text('not ours')
    elif problem == 'linked_file':
        os.link(unrelated, directory / 'nested')
    else:
        data = json.loads(marker.read_text())
        data.update({'id': '../unrelated.txt'} if problem == 'forged_id' else {'owner': 'other'})
        marker.write_text(json.dumps(data))
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request(action, uid=CN))
    assert exc.value.reason == 'storage'
    assert directory.exists() and unrelated.read_text() == 'keep' and marker.exists()
    assert len(calls) == 1


async def test_reparse_parent_refused_before_any_write(local, monkeypatch):
    portal, root, calls = local
    monkeypatch.setattr(rail, 'through_link', lambda path: path == root)
    with pytest.raises(rail.PortalError) as exc:
        await portal.handle(request())
    assert exc.value.reason == 'storage'
    assert not root.exists() and not calls


@pytest.mark.skipif(sys.platform != 'win32', reason='Uses the Windows lock on the shared profile root')
async def test_another_open_file_lock_also_blocks_a_new_portal(local):
    portal, root, calls = local
    root.mkdir()
    with rail._exclusive(root):
        with pytest.raises(rail.PortalError) as exc:
            await portal.handle(request())
    assert exc.value.reason == 'busy'
    assert not calls
    assert (await portal.handle(request()))['summary'] == sample()


async def test_no_marker_never_adopts_a_preexisting_folder(local):
    portal, root, calls = local
    foreign = root / ('edge-cn-' + 'a' * 32)
    foreign.mkdir(parents=True)
    sentinel = foreign / 'not-ours'
    sentinel.write_text('untouched')
    assert not portal.status()['regions']['cn']['saved']
    await portal.handle(request())
    assert calls[0][0] != foreign
    await portal.handle(request('forget', uid=CN))
    assert sentinel.read_text() == 'untouched'


class PublicView:
    """Minimal visible-text-only page. It offers no cookies, storage or network APIs."""

    url = rail._PAGES['cn'] + '#/index-pc'
    closed = False
    login_overlay = False
    current = 0
    uid = CN
    switch_role = False
    overlay_after_click = False
    slow_details = False
    role_collapsed = False
    menu_open = False
    menu_toggles = 0
    empty_shell = False

    def __init__(self):
        self.clicks = []

    def is_closed(self):
        return self.closed

    def get_by_text(self, pattern):
        assert pattern is rail._VISIBLE_UID
        return VisibleFields(self, 'role')

    def locator(self, selector):
        assert ':visible' in selector
        return VisibleFields(self, selector)


class VisibleFields:
    def __init__(self, page, selector):
        self.page, self.selector = page, selector

    async def count(self):
        if self.selector == rail._ROLE_MENU:
            return 1
        assert self.selector == 'iframe:visible'
        return int(self.page.login_overlay)

    def filter(self, *, visible=False, has_text=None):
        if self.selector == 'role':
            assert visible
        else:
            assert self.selector == rail._TABS
            self.index = next(i for i, label in enumerate(POOL_LABELS) if has_text.fullmatch(label))
        return self

    async def click(self, *, timeout):
        if self.selector == rail._ROLE_MENU:
            assert not self.page.login_overlay
            self.page.menu_open = not self.page.menu_open
            self.page.menu_toggles += 1
            return
        assert self.selector == rail._TABS and not self.page.login_overlay
        assert not self.page.menu_open
        self.page.current = self.index
        self.page.clicks.append(self.index)
        if self.page.switch_role:
            self.page.uid = OS
        if self.page.overlay_after_click:
            self.page.login_overlay = True

    async def all_inner_texts(self):
        index = self.page.current
        if self.selector == 'role':
            if self.page.role_collapsed and not self.page.menu_open:
                return []
            return ['UID: ' + self.page.uid] if self.page.uid else []
        if self.selector == rail._TABS:
            return list(POOL_LABELS)
        if self.selector == rail._SELECTED:
            return [POOL_LABELS[index]]
        if self.selector == '.header-bar__title:visible, .recent-five-star:visible':
            return ['跃迁记录统计', '最近获取5星汇总（最多15个）\n黄泉']
        assert self.selector == '.five-star-record:visible'
        if self.page.empty_shell:
            return ['5星获取记录\n可查看最近12个月的获取记录\n无5星获取记录']
        if index == 1 and self.page.slow_details:
            index = 0
        period = 24 if index in (2, 3) else 12
        return [f'5星获取记录\n可查看最近{period}个月的获取记录\n已跃迁\n{index + 4}\n黄泉\n37']


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setattr(rail, '_POLL', .001)
    monkeypatch.setattr(rail, '_SWITCH_TIMEOUT', .06)
    return PublicView()


async def test_only_confirmed_ui_tabs_are_clicked_and_only_counts_and_names_leave_the_page(page):
    result = await rail._collect(page, 'cn', False, CN)
    assert page.clicks == [1, 2, 3, 4, 5]
    assert result['uid'] == CN and result['recent'] == [{'name': '黄泉'}]
    assert [row['label'] for row in result['pools']] == list(POOL_LABELS)
    assert [row['pity'] for row in result['pools']] == [4, 5, 6, 7, 8, 9]
    assert all(row['records'] == [{'name': '黄泉', 'count': 37}] for row in result['pools'])
    assert page.menu_toggles == 0


async def test_verified_data_can_reveal_role_menu_but_never_selects_a_role(page):
    page.role_collapsed = True
    result = await rail._collect(page, 'cn', False, CN)
    assert result['uid'] == CN and len(result['pools']) == 6
    assert page.menu_toggles == 12 and not page.menu_open


async def test_empty_shell_without_account_never_triggers_a_login_click(page):
    page.uid = ''
    page.empty_shell = True
    with pytest.raises(rail.SummaryError) as exc:
        await rail._snapshot(page, 'cn', CN)
    assert exc.value.reason == 'unsupported'
    assert page.menu_toggles == 0 and not page.clicks


async def test_role_menu_without_visible_uid_never_uses_stored_identity(page):
    page.uid = ''
    with pytest.raises(rail.SummaryError) as exc:
        await rail._collect(page, 'cn', False, CN)
    assert exc.value.reason == 'unsupported'
    assert page.menu_toggles == 1 and not page.clicks


async def test_delayed_content_is_not_attributed_to_a_different_tab(page):
    page.slow_details = True
    result = await rail._collect(page, 'cn', False, CN)
    assert [r['pity'] for r in result['pools']] == [4, 6, 7, 8, 9]
    assert all(r['label'] != '光锥活动跃迁' for r in result['pools'])


@pytest.mark.parametrize('attr,value,reason', [
    ('closed', True, 'closed'), ('login_overlay', True, 'login'), ('uid', '', 'unsupported'),
    ('uid', OS, 'mismatch'), ('url', 'https://private.invalid', 'unsupported'),
    ('url', rail._PAGES['os'], 'unsupported'), ('url', rail._PAGES['cn'] + '?private', 'unsupported'),
    ('url', rail._PAGES['cn'] + '#/other', 'unsupported'),
])
async def test_no_access_on_changed_url_overlay_missing_role_or_closed_window(page, attr, value, reason):
    setattr(page, attr, value)
    with pytest.raises((rail.PortalError, rail.SummaryError)) as exc:
        await rail._snapshot(page, 'cn', CN)
    assert exc.value.reason == reason and not page.clicks
    assert 'private' not in str(exc.value)


@pytest.mark.parametrize('attr,reason', [('switch_role', 'mismatch'), ('overlay_after_click', 'login')])
async def test_changed_identity_mid_refresh_rejects_entire_result(page, attr, reason):
    setattr(page, attr, True)
    with pytest.raises(rail.SummaryError) as exc:
        await rail._collect(page, 'cn', False, CN)
    assert exc.value.reason == reason and page.clicks == [1]


@pytest.mark.parametrize('login', [True, False])
@pytest.mark.parametrize('region', ['cn', 'os'])
@pytest.mark.parametrize('timeout', [True, False])
async def test_driver_uses_only_owned_profile_and_fixed_pages_and_always_closes(
        page, monkeypatch, tmp_path, login, region, timeout):
    class FakeDriverError(Exception):
        pass

    class FakeTimeout(FakeDriverError):
        pass

    class FakeBrowser:
        chromium = property(lambda self: self)
        pages = [page]
        closed = False

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            assert self.closed

        async def launch_persistent_context(self, directory, **options):
            assert directory == str(tmp_path)
            assert options['headless'] is not login and options['chromium_sandbox']
            assert not options['accept_downloads'] and options['channel'] == 'msedge'
            assert not {'proxy', 'storage_state', 'extra_http_headers', 'user_agent'} & options.keys()
            return self

        async def close(self):
            self.closed = True

    async def goto(url, **kwargs):
        assert url == rail._PAGES[region]
        assert kwargs['wait_until'] == 'commit'
        if timeout:
            raise FakeTimeout('private login URL')
        page.url = url + '#/index-pc'

    async def wait_for(self, *, timeout):
        assert self.selector == rail._SELECTED and timeout < 60000

    page.goto = goto
    monkeypatch.setattr(VisibleFields, 'first', property(lambda self: self), raising=False)
    monkeypatch.setattr(VisibleFields, 'wait_for', wait_for, raising=False)
    api = ModuleType('playwright.async_api')
    api.Error, api.TimeoutError, api.async_playwright = FakeDriverError, FakeTimeout, FakeBrowser
    monkeypatch.setitem(sys.modules, 'playwright.async_api', api)
    if timeout:
        with pytest.raises(rail.PortalError) as exc:
            await rail._visit(tmp_path, region, login, CN)
        assert exc.value.reason == 'timeout' and 'private' not in str(exc.value)
    else:
        result = await rail._visit(tmp_path, region, login, CN)
        assert result['uid'] == CN and len(result['pools']) == 6


@pytest.mark.parametrize('close_error', ['driver', 'timeout'])
async def test_closing_an_already_closed_window_does_not_change_the_reason(page, monkeypatch, tmp_path, close_error):
    class FakeDriverError(Exception):
        pass

    class FakeBrowser:
        chromium = property(lambda self: self)
        pages = [page]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def launch_persistent_context(self, directory, **options):
            return self

        async def close(self):
            raise FakeDriverError('context already closed') if close_error == 'driver' else TimeoutError()

    async def goto(url, **kwargs):
        page.closed = True
        raise FakeDriverError('page closed')

    page.goto = goto
    api = ModuleType('playwright.async_api')
    api.Error, api.TimeoutError = FakeDriverError, type('FakeTimeout', (FakeDriverError,), {})
    api.async_playwright = FakeBrowser
    monkeypatch.setitem(sys.modules, 'playwright.async_api', api)
    with pytest.raises(rail.PortalError) as exc:
        await rail._visit(tmp_path, 'cn', True, '')
    assert exc.value.reason == 'closed'

"""Optional, local-only Edge session for Star Rail's official statistics page.

The browser owns its profile. Game Assistant stores only a directory identity
and the confirmed UID beside it. No cookies, storage state, form fields,
network responses or page source are imported or exported.
"""
import asyncio
from contextlib import contextmanager
from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import threading
import time
from uuid import uuid4

from .paths import through_link
from .star_rail_summary import SummaryError, parse_summary


_PAGES = {region: f'https://act.{host}.com/sr/event/gt-aio/gacha-records/index.html'
          for region, host in (('cn', 'mihoyo'), ('os', 'hoyolab'))}
_UID = re.compile(r'[1-9][0-9]{8,9}')
_VISIBLE_UID = re.compile(r'^UID\s*[:：]?\s*[0-9*]{9,10}$', re.I)
_TABS = '.gacha-record-tabs__title:visible'
_SELECTED = '.gacha-record-tabs__title--active:visible'
_ROLE_MENU = '.header-bar-popover__trigger:visible'
_VISIBLE_COUNT = re.compile(r'^(?:已跃迁|Warps Made)[\s:：]*[0-9]{1,2}(?:\s|次|抽|$)', re.M)
_POLL = .45
_SWITCH_TIMEOUT = 4
_CLEANUP_DELAYS = (.1, .2, .4, .8)  # Edge can hold files briefly after it closes.
_ACTIVE = threading.Lock()
_OWNER = 'game-assistant-star-rail-v1'
_ERRORS = {
    'invalid': (400, '请核对服务器、操作和已绑定的 UID'),
    'unavailable': (503, '本机直连需要 Windows、Microsoft Edge 和 Playwright，可直接查看官方统计页'),
    'busy': (409, '正在处理星铁官方统计，请稍后重试'),
    'login': (409, '请在本机打开官方登录窗口，完成登录并选择角色'),
    'mismatch': (409, '已绑定的角色与当前 UID 不一致，请刷新页面并核对角色'),
    'unsupported': (422, '无法核对官方页面的 UID 或统计格式，请在官方页面查看'),
    'timeout': (504, '星铁官方页面等待超时，请稍后再试'),
    'closed': (409, '官方登录窗口已关闭，本次操作已停止'),
    'storage': (500, '无法安全访问专用浏览器资料，请关闭对应窗口后重试'),
    'failed': (502, '本次未能读取星铁统计，请稍后重试或直接查看官方页面'),
}


class PortalError(ValueError):
    def __init__(self, reason):
        self.reason = reason
        self.status, message = _ERRORS[reason]
        super().__init__(message)


class _CollapsedRole(SummaryError):
    """A statistics tab has rendered but its UID may be in the public account menu."""


def _home(db_path):
    if sys.platform != 'win32':
        return None
    parent = Path(os.environ.get('LOCALAPPDATA', ''))
    if not parent.is_absolute() or parent.drive.startswith('\\') or '..' in parent.parts:
        return None
    key = os.path.normcase(os.path.abspath(db_path))
    workspace = sha256(key.encode('utf-8')).hexdigest()[:24]
    return parent / 'GameAssistant' / 'StarRailPortal' / workspace


def _available():
    if sys.platform != 'win32':
        return False
    spec = find_spec('playwright')
    if not spec or not spec.origin or not (Path(spec.origin).parent / 'async_api' / '__init__.py').is_file():
        return False
    for key in ('ProgramFiles(x86)', 'ProgramFiles'):
        directory = Path(os.environ.get(key, ''))
        if (directory.is_absolute() and not directory.drive.startswith('\\')
                and (directory / 'Microsoft/Edge/Application/msedge.exe').is_file()):
            return True
    return False


def _check(path):
    if through_link(path):
        raise PortalError('storage')


def _check_tree(directory):
    """Inspect file metadata only. No symlink, junction or shared file may redirect Edge or cleanup."""
    _check(directory)
    pending = [directory]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for item in entries:
                # DirEntry.stat() reports st_nlink=0 on Windows. Use the
                # path-based metadata call so NTFS hard links are rejected.
                meta = os.stat(item.path, follow_symlinks=False)
                if (stat.S_ISLNK(meta.st_mode) or getattr(meta, 'st_file_attributes', 0)
                        & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)):
                    raise PortalError('storage')
                if stat.S_ISDIR(meta.st_mode):
                    pending.append(item.path)
                elif not stat.S_ISREG(meta.st_mode) or meta.st_nlink > 1:
                    raise PortalError('storage')


def _directory(root, region, binding):
    # The record contains a random identifier, never a filesystem path.
    return root / ('edge-' + region + '-' + binding['id'])


def _file_id(directory):
    meta = directory.stat(follow_symlinks=False)
    if not stat.S_ISDIR(meta.st_mode) or not meta.st_ino:
        raise PortalError('storage')
    return [meta.st_dev, meta.st_ino]


def _read(root, region):
    marker = root / (region + '.json')
    _check(marker)
    if not marker.exists():
        return None
    meta = marker.stat(follow_symlinks=False)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_size > 1024:
        raise PortalError('storage')
    binding = json.loads(marker.read_bytes())
    if (not isinstance(binding, dict) or set(binding) != {'owner', 'id', 'uid', 'directory'}
            or binding['owner'] != _OWNER or not isinstance(binding['id'], str)
            or not re.fullmatch('[a-f0-9]{32}', binding['id']) or not isinstance(binding['uid'], str)
            or binding['uid'] and not _UID.fullmatch(binding['uid'])):
        raise PortalError('storage')
    directory = _directory(root, region, binding)
    _check(directory)
    if _file_id(directory) != binding['directory']:
        raise PortalError('storage')
    return binding


def _write(root, region, binding):
    marker = root / (region + '.json')
    _check(marker)
    with tempfile.NamedTemporaryFile(mode='w', encoding='ascii', dir=root, delete=False) as tmp:
        json.dump(binding, tmp)
    try:
        os.replace(tmp.name, marker)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _create(root, region):
    binding = {'owner': _OWNER, 'id': uuid4().hex, 'uid': ''}
    directory = _directory(root, region, binding)
    directory.mkdir(mode=0o700)
    try:
        binding['directory'] = _file_id(directory)
        _write(root, region, binding)
    except Exception:
        directory.rmdir()  # Only the new, still empty directory.
        raise
    return binding


def _forget(root, region, binding):
    directory = _directory(root, region, binding)
    if (not directory.is_absolute() or _read(root, region) != binding
            or directory.resolve(strict=True).parent != root.resolve(strict=True)):
        raise PortalError('storage')
    for delay in (*_CLEANUP_DELAYS, None):
        try:
            _check_tree(directory)
            if _file_id(directory) != binding['directory']:
                raise PortalError('storage')
            _check(directory)
            shutil.rmtree(directory)
            break
        except OSError:
            if not os.path.lexists(directory):
                break
            if delay is None:
                raise
            time.sleep(delay)
    (root / (region + '.json')).unlink()


def _discard_new(root, region, binding):
    """Clean up a failed first login without replacing the reason it failed."""
    try:
        _forget(root, region, binding)
    except (OSError, ValueError, RecursionError):
        # Never leave an unconfirmed binding behind, nor remove another one.
        marker = root / (region + '.json')
        try:
            _check(marker)
            if json.loads(marker.read_bytes()) == binding:
                marker.unlink()
        except (OSError, ValueError, RecursionError):
            pass


@contextmanager
def _exclusive(root):
    """Serialize desktop processes, including forget while a profile is open."""
    if sys.platform != 'win32':
        yield
        return
    import msvcrt
    path = root / '.portal.lock'
    _check(path)
    if path.exists() and (not path.is_file() or path.stat().st_nlink != 1):
        raise PortalError('storage')
    with path.open('a+b') as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise PortalError('busy') from None
        yield  # Closing the descriptor releases the lock.


def _check_page(page, region):
    if page.is_closed():
        raise PortalError('closed')
    # The official desktop layout uses a hash route. No other origin, path
    # or caller-controlled URL is ever used for reading or clicking.
    address, _, route = page.url.partition('#')
    if address != _PAGES[region] or route not in ('', '/index-pc'):
        raise PortalError('unsupported')


async def _snapshot(page, region, uid, *, verified_tab=False):
    _check_page(page, region)
    if await page.locator('iframe:visible').count():
        raise SummaryError('login')
    # The signed-out document already has an empty statistics view. A visible
    # game UID is mandatory on every sample, including after switching tabs.
    roles = await page.get_by_text(_VISIBLE_UID).filter(visible=True).all_inner_texts()
    selected = await page.locator(_SELECTED).all_inner_texts()
    tabs = await page.locator(_TABS).all_inner_texts()
    top = await page.locator('.header-bar__title:visible, .recent-five-star:visible').all_inner_texts()
    detail = await page.locator('.five-star-record:visible').all_inner_texts()
    _check_page(page, region)
    if (len(selected) != 1 or len(tabs) != 6 or selected[0] not in tabs or len(top) != 2
            or len(detail) != 1 or await page.locator(_SELECTED).all_inner_texts() != selected):
        raise SummaryError()
    if not roles:
        # The logged-out shell contains neither a confirmed tab nor an
        # explicit "Warps Made" count. Never click its sign-in control.
        if (top[0] in ('跃迁记录统计', 'Warp Records Statistics')
                and (verified_tab or _VISIBLE_COUNT.search(detail[0]))):
            raise _CollapsedRole()
        raise SummaryError()
    text = '\n'.join([*roles, *top, *tabs, detail[0]])
    summary = parse_summary(text, uid, selected[0], includes_footer=False)
    return summary, selected[0], tabs, detail[0]


async def _toggle_role_menu(page, region):
    _check_page(page, region)
    if await page.locator('iframe:visible').count():
        raise SummaryError('login')
    trigger = page.locator(_ROLE_MENU)
    if await trigger.count() != 1:
        raise SummaryError()
    await trigger.click(timeout=2500)


async def _stable(page, region, uid, *, login=False, target='', previous=''):
    """Require two consistent samples. Never assign a previous tab's delayed response."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + (145 if login else _SWITCH_TIMEOUT if target else 10)
    last = None
    menu_open = False
    reason = 'unsupported'
    while True:
        try:
            current = await _snapshot(page, region, uid, verified_tab=bool(target))
            if (not target or target == current[1]) and current == last:
                # Two tabs can look identical. Without a visible change there
                # is no evidence they have finished switching, so omit this tab.
                if previous != current[3] or loop.time() >= deadline:
                    if menu_open:
                        await _toggle_role_menu(page, region)
                    return current if previous != current[3] else None
            last = current
        except _CollapsedRole:
            if menu_open:
                raise SummaryError() from None
            await _toggle_role_menu(page, region)
            menu_open = True
            last = None
        except SummaryError as exc:
            if exc.reason == 'mismatch':
                raise
            if not login and exc.reason == 'login':
                raise
            last, reason = None, exc.reason
        if loop.time() >= deadline:
            raise SummaryError(reason)
        await asyncio.sleep(_POLL)


async def _collect(page, region, login, uid):
    summary, active, tabs, previous = await _stable(page, region, uid, login=login)
    uid = summary['uid']
    for label in tabs:
        if label == active:
            continue
        _check_page(page, region)
        if await page.locator('iframe:visible').count():
            raise SummaryError('login')
        await page.locator(_TABS).filter(has_text=re.compile('^' + re.escape(label) + '$')).click(timeout=3500)
        snapshot = await _stable(page, region, uid, target=label, previous=previous)
        if snapshot is None:
            continue
        other, _, _, previous = snapshot
        if other['uid'] != uid or other['recent'] != summary['recent']:
            raise SummaryError('mismatch')
        summary['pools'].extend(other['pools'])
    return summary


async def _visit(directory, region, login, uid):
    # Import lazily so normal use and the status endpoint never start a driver.
    from playwright.async_api import Error, TimeoutError as PlaywrightTimeout, async_playwright

    try:
        async with async_playwright() as driver:
            context = await driver.chromium.launch_persistent_context(
                str(directory), channel='msedge', headless=not login, chromium_sandbox=True,
                locale='zh-CN', accept_downloads=False, timeout=20000,
            )
            try:
                page = context.pages[0] if context.pages else await context.new_page()
                try:
                    # Wait for the page itself and its visible tab, rather than
                    # slow, unrelated resources in the surrounding site.
                    await page.goto(_PAGES[region], wait_until='commit', timeout=30000)
                    _check_page(page, region)
                    await page.locator(_SELECTED).first.wait_for(timeout=18000)
                    return await _collect(page, region, login, uid)
                except Error:
                    if page.is_closed():
                        raise PortalError('closed') from None
                    raise
            finally:
                # A window closed by the user must keep its own reason.
                # Leaving the driver ends any browser that did not close.
                try:
                    async with asyncio.timeout(8):
                        await context.close()
                except (Error, TimeoutError):
                    pass
    except PlaywrightTimeout:
        raise PortalError('timeout') from None
    except Error:
        raise PortalError('failed') from None


async def _timed(directory, region, login, uid, cancel):
    task = asyncio.create_task(_visit(directory, region, login, uid))
    try:
        async with asyncio.timeout(180 if login else 60):
            while not task.done():
                if cancel.is_set():
                    raise PortalError('closed')
                await asyncio.wait({task}, timeout=.2)
            return task.result()
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


class Portal:
    def __init__(self, db_path):
        self._root = _home(db_path)

    def available(self):
        try:
            return self._root is not None and _available()
        except (ImportError, OSError, ValueError):
            return False

    def status(self):
        regions = {}
        for region in _PAGES:
            try:
                binding = _read(self._root, region) if self._root else None
            except (OSError, ValueError, RecursionError):
                binding = None
            uid = binding['uid'] if binding else ''
            regions[region] = {'bound': bool(uid), 'uid': uid, 'saved': bool(binding)}
        return {'available': self.available(), 'busy': _ACTIVE.locked(), 'regions': regions}

    def _change(self, action, region, expected, cancel):
        root = self._root
        if not root or (action != 'forget' and not self.available()):
            raise PortalError('unavailable')
        _check(root)
        if not root.exists():
            if expected:
                raise PortalError('mismatch')
            if action == 'refresh':
                raise PortalError('login')
            if action == 'forget':
                return None
            root.mkdir(parents=True, mode=0o700, exist_ok=True)
            _check(root)
        with _exclusive(root):
            binding = _read(root, region)
            uid = binding['uid'] if binding else ''
            if expected is not None and expected != uid:
                raise PortalError('mismatch')
            if action == 'forget':
                if binding:
                    _forget(root, region, binding)
                return None
            if action == 'refresh' and not uid:
                raise PortalError('login')
            new = binding is None
            if new:
                binding = _create(root, region)
            directory = _directory(root, region, binding)
            _check_tree(directory)
            try:
                # uvicorn may use a selector loop without subprocess support on Windows.
                factory = asyncio.ProactorEventLoop if sys.platform == 'win32' else None
                with asyncio.Runner(loop_factory=factory) as runner:
                    result = runner.run(_timed(directory, region, action == 'login', uid, cancel))
                if cancel.is_set():
                    raise PortalError('closed')
                if not isinstance(result.get('uid'), str) or not _UID.fullmatch(result['uid']):
                    raise PortalError('unsupported')
                if uid and uid != result['uid']:
                    raise PortalError('mismatch')
                if binding != _read(root, region):
                    raise PortalError('storage')
                if not uid:
                    _write(root, region, {**binding, 'uid': result['uid']})
                return result
            except BaseException:
                if new:
                    _discard_new(root, region, binding)
                raise

    def _worker(self, action, region, expected, cancel):
        if not _ACTIVE.acquire(blocking=False):
            raise PortalError('busy')
        try:
            summary = self._change(action, region, expected, cancel)
            response = self.status()
            response['busy'] = False
            if summary is not None:
                if response['regions'][region]['uid'] != summary['uid']:
                    raise PortalError('mismatch')
                response.update(region=region, summary=summary)
            return response
        except PortalError:
            raise
        except SummaryError as exc:
            raise PortalError(exc.reason) from None
        except TimeoutError:
            raise PortalError('timeout') from None
        except (OSError, ValueError, RecursionError):
            raise PortalError('storage') from None
        except Exception:
            raise PortalError('failed') from None
        finally:
            _ACTIVE.release()

    async def handle(self, body: dict) -> dict:
        if not isinstance(body, dict) or set(body) - {'action', 'region', 'expected_uid'}:
            raise PortalError('invalid')
        action, region, uid = body.get('action'), body.get('region'), body.get('expected_uid')
        if (action not in ('login', 'refresh', 'forget') or not isinstance(region, str) or region not in _PAGES
                or ('expected_uid' in body or action != 'login') and
                (not isinstance(uid, str) or uid and not _UID.fullmatch(uid))):
            raise PortalError('invalid')
        if _ACTIVE.locked():
            raise PortalError('busy')
        cancel = threading.Event()
        work = asyncio.create_task(asyncio.to_thread(self._worker, action, region, uid, cancel))
        try:
            return await asyncio.shield(work)
        except asyncio.CancelledError:
            cancel.set()
            await asyncio.gather(work, return_exceptions=True)
            raise

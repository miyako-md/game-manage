"""Same bounded JSON endpoints, different authenticated owner at each entrypoint."""
import asyncio
import json
import sqlite3

from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from .draw_archive import ArchiveAdapter, ArchiveError, DrawArchive, GAMES, LOCAL, MAX_BODY
from .api_security import _loopback
from .auth.store import CredentialStoreError


def _on_device(request):
    return (request.client and _loopback(request.client.host)
            and _loopback(request.url.hostname or ''))


async def _body(request, maximum):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > maximum:
            raise HTTPException(413, '文件过大，请拆分后再导入')
        raw.extend(chunk)
    try:
        data = json.loads(raw)
    except (UnicodeError, ValueError, RecursionError):
        data = None
    if not isinstance(data, dict):
        raise HTTPException(400, '请提供有效的 JSON 记录')
    return data


def install_draw_archive(app, path, *, cloud=False):
    router = APIRouter(prefix='/api/draw-archive')
    store = DrawArchive(path)
    enabled = GAMES if cloud else {a.game_id for a in app.state.registry.all() if isinstance(a, ArchiveAdapter)}

    def owner(request, game):
        if game not in enabled:
            raise HTTPException(404, '此游戏未启用')
        if not cloud:
            return LOCAL
        # A sibling tab can replace the session cookie while this page still
        # holds a different user's draft or file. Only the session grants access.
        user = request.state.identity_session.principal.user_id
        if request.headers.get('x-archive-user') != user:
            raise HTTPException(401, 'archive_session_changed')
        return user

    @router.get('/{game}/profiles')
    async def profiles(request: Request, game: str):
        user = owner(request, game)
        result = {'profiles': await run_in_threadpool(store.profiles, user, game)}
        if game == 'arknights' and (cloud or _on_device(request)):
            try:
                # Validation of an explicitly linked cloud account must use
                # the same event-loop thread as the website's account store.
                status = passport.status(user)
                if status['connection'] or status['reuse']:
                    result['passport'] = status
            except (CredentialStoreError, sqlite3.Error, KeyError, OSError):
                # A locked vault must never block reading previously saved draws.
                result['passport'] = {'unavailable': True}
        if game == 'star_rail' and not cloud and _on_device(request):
            try:
                status = await run_in_threadpool(portal.status)
                if any(region['saved'] for region in status['regions'].values()):
                    result['portal'] = status
            except (PortalError, OSError):
                pass
        return result

    @router.get('/{game}/profiles/{uid}')
    def profile(request: Request, game: str, uid: str):
        try:
            return store.profile(owner(request, game), game, uid)
        except ArchiveError as error:
            raise HTTPException(error.status, str(error)) from None

    async def update(request: Request, game: str):
        user = owner(request, game)
        action = request.url.path.rsplit('/', 1)[1]
        data = await _body(request, MAX_BODY if action in ('preview', 'import') else 4096)
        try:
            result = await run_in_threadpool(store.change, user, game, action, data)
        except ArchiveError as error:
            raise HTTPException(error.status, str(error)) from None
        if action == 'delete' and game == 'arknights':
            passport.history_cache.discard(user)
        return result

    for action in ('preview', 'import', 'plan', 'delete'):
        router.add_api_route('/{game}/' + action, update, methods=['POST'], name='archive_' + action)

    if 'arknights' in enabled:
        from .archive_passport import ArchivePassport
        parent = None
        if cloud:
            from .archive_parent import ArchiveParent

            def parent():
                return ArchiveParent(app.state.accounts)

        passport = app.state.archive_passport = ArchivePassport(app.state.settings, cloud=cloud, parent=parent)

        @router.post('/arknights/connection')
        async def connection(request: Request):
            user = owner(request, 'arknights')
            if not cloud and not _on_device(request):
                raise HTTPException(403, '请在本机打开游戏管家')
            session = request.state.identity_session if cloud else None
            body = await _body(request, 2048)

            def verify():
                if session and request.app.state.identity.authenticate(session.token) != session:
                    passport.abandon(user, session.session_id)
                    raise HTTPException(401, 'archive_session_changed')

            result = await passport.handle(user, session.session_id if session else LOCAL,
                                           body, verify=verify,
                                           principal=session.principal if session else None)
            verify()
            return result

    if cloud:
        from .cloud_app import allow_cloud_route
        for route in router.routes:
            large = route.path.endswith(('/preview', '/import'))
            allow_cloud_route(app, route.path, route.methods, body_limit=MAX_BODY if large else None)
    elif 'star_rail' in enabled:
        from .star_rail_portal import Portal, PortalError
        portal = app.state.archive_portal = Portal(path)
        lock = asyncio.Lock()

        @router.post('/star_rail/portal')
        async def official_summary(request: Request):
            if not _on_device(request):
                raise HTTPException(403, '本机模式请在这台电脑上使用')
            body = await _body(request, 1024)
            try:
                if body == {'action': 'status'}:
                    return portal.status()
                return await portal.handle(body)
            except PortalError as error:
                raise HTTPException(error.status, str(error)) from None
            except Exception:
                raise HTTPException(502, '本机无法读取官方统计，可改用内嵌官方页') from None

        @router.post('/star_rail/link')
        async def read_link(request: Request):
            from .star_rail_link import load_history
            if not _on_device(request):
                raise HTTPException(403, '请在本机打开游戏管家')
            data = await _body(request, 16384)
            if set(data) != {'url'} or not isinstance(data['url'], str):
                raise HTTPException(400, '请提供本人官方跃迁记录链接')
            if lock.locked():
                raise HTTPException(429, '已有一项跃迁记录正在读取')
            async with lock:
                try:
                    return await load_history(data['url'])
                except ValueError as error:
                    raise HTTPException(400, str(error)) from None

    app.include_router(router)

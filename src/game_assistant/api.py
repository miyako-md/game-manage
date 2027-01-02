import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException

from game_assistant.config import Settings
from game_assistant.models import Capability
from game_assistant.notify.wechat_push import build_notifier
from game_assistant.registry import build_default_registry
from game_assistant.reminder import ReminderEngine
from game_assistant.reminder_store import ReminderDedup
from game_assistant.scheduler import PollingScheduler, interval_for
from game_assistant.snapshots import SnapshotStore


def _stale(fetched_at: str, interval_seconds: int) -> bool:
    dt = datetime.fromisoformat(fetched_at)
    age = (datetime.now(timezone.utc) - dt).total_seconds()
    return age > 2 * max(interval_seconds, 60)


def create_app(registry=None, store=None, scheduler=None, notifier=None,
               settings: Settings | None = None,
               start_scheduler: bool = True, auth_service=None, bilibili_login_service=None) -> FastAPI:
    settings = settings or Settings.load()
    if auth_service is None:
        from game_assistant.auth.service import LoginService
        from game_assistant.auth.store import CredentialStore
        auth_path = settings.auth_store_path or str(Path(settings.db_path).with_suffix('.credentials.json'))
        auth_service = LoginService(settings, CredentialStore(auth_path))
    app = FastAPI(title="Game Assistant")
    app.state.settings = settings
    app.state.registry = registry if registry is not None else build_default_registry(settings)
    if store is None:
        Path(settings.db_path).parent.mkdir(parents=True, exist_ok=True)
        store = SnapshotStore(settings.db_path)
    app.state.store = store
    app.state.auth = auth_service
    auth_service.attach(app.state.registry, store)
    from game_assistant.auth.routes import install_auth_routes
    install_auth_routes(app, auth_service)
    from game_assistant.nte_gacha_routes import install_nte_gacha_routes
    install_nte_gacha_routes(app, settings)
    from .draw_archive_routes import install_draw_archive
    install_draw_archive(app, settings.db_path)
    from game_assistant.endfield_gacha_routes import install_endfield_gacha_routes
    install_endfield_gacha_routes(app, settings)
    from game_assistant.endfield_blueprint_routes import install_endfield_blueprint_routes
    install_endfield_blueprint_routes(app, settings)
    from game_assistant.endfield_public_routes import install_endfield_public_routes
    install_endfield_public_routes(app, settings)
    from game_assistant.endfield_skland_routes import install_endfield_skland_routes
    install_endfield_skland_routes(app, settings)
    for adapter in app.state.registry.all():
        if adapter.game_id == 'endfield':
            adapter._public = app.state.endfield_public
    from game_assistant.nte_guides_routes import install_nte_guides_routes
    install_nte_guides_routes(app, settings)
    from game_assistant.wuwa_guide_updates import install_wuwa_guide_updates
    install_wuwa_guide_updates(app, settings)
    from game_assistant.wuwa_tower_guides import install_wuwa_tower_guides
    install_wuwa_tower_guides(app, settings)
    from game_assistant.adapters.wuthering_waves.routes import install_wuwa_routes
    install_wuwa_routes(app)
    from game_assistant.wuwa_archive_routes import install_wuwa_archive_routes
    install_wuwa_archive_routes(app)
    from game_assistant.assessment_routes import install_assessment_routes
    assessments = install_assessment_routes(app)
    from .role_scoring.catalog import build_lookup
    app.state.role_progress = build_lookup(settings.role_scoring_profiles, preferences=assessments)
    from .draw_plans import install_local_draw_plans
    install_local_draw_plans(app)
    from game_assistant.sources.bilibili_service import BilibiliService
    from game_assistant.sources.bilibili_routes import install_bilibili_routes
    from game_assistant.sources.public_content import MOBILE_GAMES
    sources = {game: str(uid) for game, uid in settings.bilibili_sources.items()
               if game in {a.game_id for a in app.state.registry.all()
                           if not getattr(a, 'manual_only', False)} and str(uid).isdigit()}
    bili = BilibiliService(settings, sources) if sources else None
    app.state.bilibili = bili
    from game_assistant.auth.bilibili_service import BilibiliLoginService
    from game_assistant.auth.bilibili_routes import install_bilibili_auth_routes
    bili_auth = bilibili_login_service if bilibili_login_service is not None else BilibiliLoginService(bili)
    app.state.bilibili_auth = bili_auth
    install_bilibili_auth_routes(app, bili_auth)
    install_bilibili_routes(app, bili, bili_auth)
    # main.py 走默认路径时不传 notifier：在此统一解析，保证 state 与 scheduler
    # 持同一 notifier 实例，/api/status 不会恒报"未配置"
    notifier = notifier or build_notifier(settings)
    app.state.notifier = notifier

    from game_assistant.system_update import install_system_update
    install_system_update(app, settings)

    @app.get("/api/health")
    async def health() -> dict:
        ready = False
        try:
            app.state.store._conn.execute('SELECT 1').fetchone()
            ready = app.state.running_version.ready
        except Exception:
            # Liveness retains its existing HTTP/status contract; updater checks ready separately.
            pass
        body = {"status": "ok", "service": "game-assistant",
                "version": app.state.running_version.health(), "ready": bool(ready)}
        if app.state.system_update.background_start_error:
            body.update(ready=False, background_start="failed")
        return body

    def poll_status(game_id: str, capability: str, snap=None) -> dict:
        observed_at = datetime.now(timezone.utc).isoformat()
        stored = app.state.store.get_poll_status(game_id, capability)
        if stored is not None:
            return {**stored, "observed_at": observed_at}
        snap = snap or app.state.store.get(game_id, capability)
        return {"game_id": game_id, "capability": capability, "state": "never",
                "last_attempt_at": None, "last_success_at": snap["fetched_at"] if snap else None,
                "consecutive_failures": 0, "error": None, "error_kind": None, "observed_at": observed_at}

    @app.get("/api/games")
    async def games() -> list[dict]:
        def capabilities(adapter):
            caps = [c.value for c in adapter.capabilities]
            if adapter.game_id in sources and adapter.game_id in MOBILE_GAMES:
                caps = [c for c in caps if c != 'announcement']
                caps += [c for c in ('news', 'events') if c not in caps]
            return caps
        return [{
            "game_id": a.game_id, "display_name": a.display_name,
            "section": a.section,
            "capabilities": capabilities(a),
            "credentials_configured": a.credentials_configured,
        } for a in app.state.registry.all()]

    def read_snapshot(game_id: str, capability: str) -> dict:
        try:
            app.state.registry.get(game_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="未注册的游戏")
        snap = app.state.store.get(game_id, capability)
        source_status = poll_status(game_id, capability, snap)
        if game_id in MOBILE_GAMES and capability in ('news', 'events'):
            from game_assistant.sources.public_snapshot import read_public_snapshot
            return {'game_id': game_id, 'capability': capability,
                    **read_public_snapshot(app.state.store, game_id, capability, settings, bili)}
        if snap is None:
            return {"game_id": game_id, "capability": capability,
                    "payload": None, "fetched_at": None, "stale": False,
                    "poll_status": source_status}
        try:
            interval = interval_for(Capability(capability), settings)
        except (KeyError, ValueError):
            interval = 3600
        return {"game_id": game_id, "capability": capability,
                "payload": json.loads(snap["payload"]),
                "fetched_at": snap["fetched_at"],
                "stale": _stale(snap["fetched_at"], interval) or source_status["state"] in ("error", "auth_expired"),
                "poll_status": source_status}

    @app.get("/api/games/{game_id}/snapshot/{capability}")
    async def snapshot(game_id: str, capability: str) -> dict:
        # An archive is already durable. Derive the latest summary on demand,
        # without duplicating private state in the automated polling tables.
        if capability == "gacha":
            from .draw_archive import ArchiveAdapter
            try:
                adapter = app.state.registry.get(game_id)
            except KeyError:
                raise HTTPException(status_code=404, detail="未注册的游戏") from None
            if isinstance(adapter, ArchiveAdapter):
                summary = (await adapter.fetch_gacha()).payload
                return {"game_id": game_id, "capability": capability, "payload": summary,
                        "fetched_at": summary["updated_at"], "stale": False, "poll_status": None}
        response = read_snapshot(game_id, capability)
        lookup = getattr(app.state, 'role_progress', None)
        if game_id == 'nte' and capability == 'roles' and callable(lookup):
            from .role_scoring.web import local_progress
            adapter = app.state.registry.get(game_id)
            if adapter.credentials_configured:
                return local_progress(response, lookup, game_id, adapter._settings.nte_role_id, 'official')
        return response

    @app.get("/api/status")
    async def status() -> dict:
        notifier = app.state.notifier
        enabled = bool(notifier and notifier.send_key)
        provider = None if notifier is None else notifier.provider
        collection = []
        for adapter in app.state.registry.all():
            if getattr(adapter, 'manual_only', False):
                continue
            caps = [cap.value for cap in adapter.capabilities]
            public = bool(bili and adapter.game_id in sources and adapter.game_id in MOBILE_GAMES)
            if public:
                caps += [cap for cap in ('news', 'events') if cap not in caps]
            for cap in caps:
                # Use the same source selection and status as the served data.
                # Native poll records remain available as source diagnostics.
                collection.append(read_snapshot(adapter.game_id, cap)['poll_status']
                                  if public and cap in ('news', 'events') else
                                  poll_status(adapter.game_id, cap))
        return {"notify": {"enabled": enabled, "provider": provider}, "collection": collection}

    if scheduler is None and start_scheduler:
        # 默认路径：notifier → 提醒引擎 → 调度器（引擎随每轮轮询评估提醒规则）
        engine = ReminderEngine(ReminderDedup(settings.db_path), notifier,
                                settings)
        scheduler = PollingScheduler(app.state.registry, app.state.store,
                                     settings, reminder=engine)
    app.state.scheduler = scheduler

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        from .system_update import background_start_after_maintenance
        def start_background():
            if app.state.scheduler:
                app.state.scheduler.start()
            if bili and start_scheduler:
                bili.start()
        try:
            async with background_start_after_maintenance(app.state.system_update, start_background):
                yield
        finally:
            if app.state.scheduler:
                await app.state.scheduler.shutdown()
            passport = getattr(app.state, 'archive_passport', None)
            if passport:
                await passport.aclose()
            await bili_auth.aclose()
            if bili:
                await bili.close()
            app.state.endfield_public.close()
            app.state.assessments.close()

    @app.post("/api/games/{game_id}/refresh")
    async def refresh(game_id: str) -> dict:
        try:
            adapter = app.state.registry.get(game_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="未注册的游戏")
        adapter.prepare_refresh()
        if bili and game_id in sources and game_id in MOBILE_GAMES:
            bili.trigger(game_id)
        results = {}
        for cap in adapter.capabilities:
            if app.state.scheduler:
                r = await app.state.scheduler.poll_once(game_id, cap)
            else:
                r = await adapter.fetch(cap)
            results[cap.value] = {"ok": r.ok, "error": r.error, "error_kind": r.error_kind}
        if bili and game_id in sources and game_id in MOBILE_GAMES:
            # Refresh results describe the same effective source as snapshots.
            # Keep native failures inspectable without promoting them to UI faults.
            native_results = dict(results)
            for cap in ('news', 'events'):
                effective = read_snapshot(game_id, cap)['poll_status']
                results[cap] = {'ok': effective['state'] == 'ok',
                                'error': effective.get('error'), 'error_kind': effective.get('error_kind')}
            return {'results': results, 'source_results': {'community': native_results}}
        return {"results": results}

    app.router.lifespan_context = lifespan

    from game_assistant.web_ui import install_web_ui
    install_web_ui(app)

    # Install last so malformed Host values are rejected before route middleware.
    from game_assistant.api_security import install_api_security
    install_api_security(app, settings)

    return app

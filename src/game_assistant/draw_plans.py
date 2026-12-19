"""Manually maintained draw budgets. Never mix these with collected snapshots."""
import asyncio
import hashlib
import json
import secrets
import time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.responses import JSONResponse

from .accounts.store import AccountNotFoundError
from .draw_decisions import budget, decide, rulebook
from .draw_odds import validate_state
from .identity.dependencies import require_user

GAMES = {'wuwa': 'wuthering_waves', 'nte': 'nte', 'endfield': 'endfield'}
PROVIDERS = {'wuthering_waves': 'kuro', 'nte': 'tajiduo', 'endfield': 'hypergryph'}
Timestamp = Annotated[int, Field(ge=0, le=253402271999999)]
Amount = Annotated[int, Field(ge=0, le=100_000_000)]
Resource = Literal['currency', 'limited', 'standard', 'weapon', 'moon']


class _Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')


class Balances(_Strict):
    currency: Amount | None
    limited: Amount | None
    standard: Amount | None
    weapon: Amount | None
    moon: Amount | None = None


class Target(_Strict):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    pool: Literal['limited', 'standard', 'weapon']
    pulls: int = Field(ge=1, le=100_000)
    deadline: Timestamp


class Income(_Strict):
    resource: Resource
    amount: int = Field(ge=1, le=100_000_000)
    at: Timestamp


Pool = Literal['limited', 'standard', 'weapon']


class PityState(_Strict):
    pity: int
    guaranteed: bool = False
    progress: int = 0
    used: bool = False


class Plan(_Strict):
    pity: dict[Pool, PityState] | None = None
    balances: Balances
    calibratedAt: Timestamp | None
    useMoon: bool
    targets: list[Target] = Field(max_length=20)
    income: list[Income] = Field(max_length=50)


class Update(_Strict):
    rules: dict | None = None  # Older clients echo GET. Never trust client rules.
    revision: str = Field(pattern='^[0-9a-f]{64}$')
    plan: Plan | None


class Preview(Update):
    pool: Pool
    pulls: int = Field(ge=1, le=500)
    simulate: bool = False


def _payload(plan):
    if plan is None:
        return None
    data = plan.model_dump(exclude={'pity'})
    if plan.pity is not None:
        data['pity'] = {key: value.model_dump(exclude_unset=True) for key, value in plan.pity.items()}
    return data


def _revision(key, generation, version):
    # Bind even an empty form to the identity that opened it. A late local
    # PUT after switching roles must not create a plan for the new role.
    return hashlib.sha256(json.dumps([key, generation, version]).encode()).hexdigest()


def _read_row(db, key):
    # Do not add a private table to legacy installations during reads.
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='draw_plans'").fetchone():
        return db.execute('SELECT version,payload FROM draw_plans WHERE '
                          'user_id=? AND account_id=? AND role_id=? AND game=?', key).fetchone()
    return None


def read_scoped_plan(snapshots, scope, game):
    """Read only the already authorized role. Callers check the current grant."""
    with snapshots._lock:
        row = _read_row(snapshots._conn, (scope.user_id, scope.account_id, scope.role_id, game))
    return json.loads(row[1]) if row else None


def summarize_plan(game, plan, now_ms):
    """Same first active goal as draw-plan.js. Later goals cannot take its funds."""
    available, uncertain, targets = budget(game, plan, now_ms)
    target = targets[0] if targets else None
    if target:
        target.pop('index')
    return dict(available=available, uncertainPools=uncertain, calibratedAt=plan['calibratedAt'], target=target)


def _access(owner, update=None):
    snapshots, key, generation = owner
    with snapshots._lock, snapshots._conn as db:
        if update is not None:
            db.execute('BEGIN IMMEDIATE')
            # Like historical ledgers, plans survive logout and reauthorization.
            # They are not capabilities and cannot be served as public snapshots.
            db.execute(
                "CREATE TABLE IF NOT EXISTS draw_plans ("
                " user_id TEXT NOT NULL, account_id TEXT NOT NULL, role_id TEXT NOT NULL,"
                " game TEXT NOT NULL, version TEXT NOT NULL, payload TEXT NOT NULL,"
                " PRIMARY KEY(user_id, account_id, role_id, game))")
        row = _read_row(db, key)
        revision = _revision(key, generation, row[0] if row else None)
        if update is None:
            plan = json.loads(row[1]) if row else None
        else:
            if update.revision != revision:
                raise HTTPException(409, 'draw_plan_changed')
            plan = _payload(update.plan)
            if plan is not None and 'pity' not in update.plan.model_fields_set and row:
                previous = json.loads(row[1]) or {}
                if 'pity' in previous:
                    plan['pity'] = previous['pity']
            version = secrets.token_hex(16)
            # Keep the version after clearing to reject stale first writes.
            db.execute('INSERT INTO draw_plans VALUES(?,?,?,?,?,?) '
                       'ON CONFLICT(user_id,account_id,role_id,game) DO UPDATE SET '
                       'version=excluded.version,payload=excluded.payload',
                       (*key, version, json.dumps(plan, ensure_ascii=False)))
            revision = _revision(key, generation, version)
    return JSONResponse({'revision': revision, 'plan': plan, 'rules': rulebook(key[-1])},
                        headers={'Cache-Control': 'no-store'})


def _router(path, owner, *, cloud=False):
    async def resolve(request: Request, principal=Depends(require_user) if cloud else None):
        current = owner(request, principal)
        return current, principal

    router = APIRouter()

    @router.get(path)
    async def read(auth=Depends(resolve)):
        return _access(auth[0])

    @router.post(path)
    @router.put(path)
    async def save(request: Request, auth=Depends(resolve)):
        current, principal = auth
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > 32768:
                raise HTTPException(413, 'request_too_large')
            raw.extend(chunk)
        try:
            model = Preview if request.method == 'POST' else Update
            update = model.model_validate_json(raw)
            if update.plan:
                for pool, state in (update.plan.pity or {}).items():
                    validate_state(current[1][-1], pool, state.model_dump(exclude_unset=True))
        except ValueError:
            raise HTTPException(422, 'invalid_draw_plan') from None
        if current != owner(request, principal):
            raise HTTPException(409, 'authorization_changed')
        plan = update.plan
        if plan and current[1][-1] != 'wuthering_waves' and (
                plan.balances.moon is not None or plan.useMoon or any(i.resource == 'moon' for i in plan.income)):
            raise HTTPException(422, 'invalid_draw_plan')
        if isinstance(update, Preview):
            def check_revision():
                snapshots, key, generation = current
                with snapshots._lock:
                    row = _read_row(snapshots._conn, key)
                if update.revision != _revision(key, generation, row[0] if row else None):
                    raise HTTPException(409, 'draw_plan_changed')

            check_revision()
            try:
                result = await asyncio.to_thread(
                    decide, current[1][-1], _payload(plan), int(time.time() * 1000),
                    pool=update.pool, pulls=update.pulls, simulate=update.simulate)
            except ValueError:
                raise HTTPException(422, 'invalid_draw_plan') from None
            if current != owner(request, principal):
                raise HTTPException(409, 'authorization_changed')
            check_revision()
            return JSONResponse(result, headers={'Cache-Control': 'no-store'})
        return _access(current, update)

    return router


def install_cloud_draw_plans(bundle, app):
    from .private_routes import PREFIX

    def owner(request, principal):
        scope = bundle.accounts.require_scope(principal, request.path_params['account_id'],
                                              request.path_params['role_id'])
        info = bundle.accounts.describe(scope)
        game = info['game']
        if PROVIDERS.get(game) != info['provider']:
            raise AccountNotFoundError()
        key = (scope.user_id, scope.account_id, scope.role_id, game)
        return bundle.snapshots, key, (info['grant_id'], info['version'])

    bundle.include(app, _router(PREFIX + '/draw-plan', owner, cloud=True))


def install_local_draw_plans(app):
    def owner(request, principal):
        game = GAMES[request.url.path.split('/')[-2]]
        try:
            adapter = app.state.registry.get(game)
        except KeyError:
            raise HTTPException(404, 'game_not_available') from None
        settings = app.state.settings
        if game == 'wuthering_waves':
            role, server = settings.wuwa_role_id, settings.wuwa_server_id
        elif game == 'nte':
            role, server = settings.nte_role_id, 'official'
        else:
            role = settings.endfield_role_id
            server = json.dumps([settings.endfield_channel or 'official', settings.endfield_server_id or 'official'])
        if not adapter.credentials_configured or not role or not server:
            raise HTTPException(401, 'account_required')
        return app.state.store, ('local', str(server), str(role), game), app.state.auth.account_generation(game)

    for short in GAMES:
        app.include_router(_router(f'/api/{short}/draw-plan', owner))

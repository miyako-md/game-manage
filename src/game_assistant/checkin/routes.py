"""Website routes. Caller identity is supplied only by the cloud boundary."""
from fastapi import APIRouter, Depends, HTTPException, Query

from game_assistant.cloud_app import allow_cloud_route
from game_assistant.identity.dependencies import require_user


def install_checkin_routes(app):
    router = APIRouter(prefix='/api/checkin')
    service = app.state.checkin

    @router.get('/settings')
    async def settings(principal=Depends(require_user)):
        return service.settings(principal)

    @router.post('/settings')
    async def configure(changes: dict, principal=Depends(require_user)):
        try:
            return service.configure(principal, changes, web=True)
        except ValueError as error:
            raise HTTPException(400, str(error)) from None

    @router.get('/history')
    async def history(days: int = Query(30, ge=1, le=30), principal=Depends(require_user)):
        return service.history(principal, days=days)

    @router.post('/run')
    async def run(body: dict, principal=Depends(require_user)):
        revision = body.pop('if_revision', None)
        if not isinstance(revision, str):
            raise HTTPException(400, 'confirmation_required')
        if body.keys() - {'games', 'kind'} or any(value is None for value in body.values()):
            raise HTTPException(400, 'invalid_scope')
        try:
            return await service.run(principal, **body, if_revision=revision)
        except ValueError as error:
            if str(error) == 'confirmation_required':
                raise HTTPException(400, 'confirmation_required') from None
            raise HTTPException(400, 'invalid_scope') from None

    for route in router.routes:
        allow_cloud_route(app, route.path, route.methods)
    app.include_router(router)

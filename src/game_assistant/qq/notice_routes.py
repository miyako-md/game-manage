"""Service-only pull queue of group bot notices (see game_assistant.bot_notices).

The bot plugin polls ``GET /internal/qq/notices/pending`` through its tunnel,
sends each notice to the group and then acknowledges it. A notice with a
``card`` gets that game's card rendered on the spot; rendering failure leaves
the text alone. Acknowledging is idempotent so a retried ACK never looks failed.
"""
from datetime import datetime, timezone

from fastapi import HTTPException, Query, Request

from .models import QqIdentity

CARD_BUDGET_SECONDS = 8
# Public cards read no binding; this fixed identity only names the caller.
NOTICE_GROUP = 'bot-notices'


def install_qq_notice_routes(app, store, service, *, app_id, clock=None):
    from game_assistant.cloud_app import allow_cloud_route
    now = clock or (lambda: datetime.now(timezone.utc))

    def authorized(request):
        if not getattr(request.state, 'service_principal', False):
            raise HTTPException(401, 'service_auth_required')

    async def pending(request: Request, limit: int = Query(default=10, ge=1, le=50)):
        authorized(request)
        app.state.last_notice_pull = now()
        identity = QqIdentity(app_id, 'group', NOTICE_GROUP, NOTICE_GROUP)
        cards = {}
        notices = []
        for row in store.pending(limit, now()):
            # created_at lets the bot plugin merge notices queued close together.
            notice = {key: row[key] for key in ('id', 'kind', 'game_id', 'text', 'card', 'created_at', 'expires_at', 'attempts')}
            card = row['card']
            if card == 'events':
                # One render per game and pull, so the request stays bounded by the game count.
                if (card, row['game_id']) not in cards:
                    try:
                        reply = await service.query_reply(identity, 'events', row['game_id'], image_requested=True,
                                                          budget_seconds=CARD_BUDGET_SECONDS)
                    except Exception:
                        reply = {}
                    cards[(card, row['game_id'])] = reply.get('image') if isinstance(reply, dict) else None
                if cards[(card, row['game_id'])]:
                    notice['image'] = cards[(card, row['game_id'])]
            notices.append(notice)
        return {'notices': notices}

    async def ack(notice_id: int, request: Request):
        authorized(request)
        if not store.ack(notice_id, now()):
            raise HTTPException(404, 'notice_not_found')
        return {'ok': True}

    app.add_api_route('/internal/qq/notices/pending', pending, methods=['GET'])
    app.add_api_route('/internal/qq/notices/{notice_id}/ack', ack, methods=['POST'])
    allow_cloud_route(app, '/internal/qq/notices/pending', {'GET'}, access='service')
    allow_cloud_route(app, '/internal/qq/notices/{notice_id}/ack', {'POST'}, access='service')

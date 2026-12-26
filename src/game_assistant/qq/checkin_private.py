"""Private-only, at-most-once check-in notices, independent of draw reminders."""
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .checkin import render, results
from .draw_private import Receipt
from .bindings import identity_of


class PrivateCheckinDelivery:
    def __init__(self, state, replies):
        self.state = state
        self.replies = replies

    @property
    def store(self):
        # Query-only installations can register QQ routes without a binding store.
        bindings = getattr(self.state, 'qq_bindings', None)
        return getattr(bindings, 'store', None)

    def ack(self, token, status):
        store = self.store
        if store is None:
            return False
        with store.connect(write=True) as db:
            db.execute("UPDATE checkin_delivery SET status=? WHERE token=? AND status='claimed'", (status, token))
            return db.execute('SELECT 1 FROM checkin_delivery WHERE token=? AND status=?',
                              (token, status)).fetchone() is not None

    async def claim(self):
        service = getattr(self.state, 'checkin', None)
        rules = getattr(self.state, 'qq_draw_rules', None)
        store = self.store
        if service is None or rules is None or store is None:
            return None
        for notice in service.notifications():
            user, link, key = notice['user_id'], notice['link_id'], notice['key']
            daily = notice['notify'] == 'daily'
            if not link or (not daily and notice['notify'] != 'errors'):
                continue
            items = [x for x in notice['items'] if x['day'] == notice['day'] and
                     (daily or x['status'] not in ('signed', 'already'))]
            if not items:
                continue
            with store.connect() as db:
                if db.execute('SELECT 1 FROM checkin_delivery WHERE key=?', (key,)).fetchone():
                    continue
                row = db.execute('SELECT * FROM qq_links WHERE link_id=? AND user_id=? AND revoked_at IS NULL',
                                 (link, user)).fetchone()
            recipient = rules._recipient(user, link)
            if not row or not recipient:
                continue
            card = results('签到日报' if daily else '签到异常', items, private=daily)
            reply = await render(self.replies, identity_of(row), card, daily, 4, user)
            # Rendering yields to revocation, relinking and competing pollers. Re-read the
            # full notice (including its key and results) and pin before handing it off.
            if notice not in service.notifications():
                continue
            stamp = int(time.time())
            token = uuid.uuid4().hex
            with store.connect(write=True) as db:
                if rules._recipient(user, link) != recipient:
                    continue
                inserted = db.execute("""INSERT INTO checkin_delivery(key,user_id,link_id,token,attempted,status)
                    VALUES(?,?,?,?,?,'claimed') ON CONFLICT(key) DO NOTHING""", (key, user, link, token, stamp))
                if not inserted.rowcount:
                    continue
            result = dict(id=token, user_id=recipient[1], text=reply['text'], expires_at=stamp + 60)
            if reply.get('image'):
                result['image'] = reply['image']
            return result
        return None


def install_private_checkin_routes(app, replies):
    from ..cloud_app import allow_cloud_route
    delivery = PrivateCheckinDelivery(app.state, replies)

    async def authorized(request: Request, response: Response):
        if not getattr(request.state, 'service_principal', False):
            raise HTTPException(401, 'service_auth_required')
        response.headers['Cache-Control'] = 'no-store'

    router = APIRouter(prefix='/internal/qq/checkin-private', dependencies=[Depends(authorized)])

    @router.post('/claim')
    async def claim():
        return {'notice': await delivery.claim()}

    @router.post('/{token}/ack')
    async def ack(token: str, receipt: Receipt):
        if not delivery.ack(token, receipt.status):
            raise HTTPException(404, 'notice_not_found')
        return {'ok': True}

    app.include_router(router)
    for route in router.routes:
        allow_cloud_route(app, route.path, route.methods, access='service')

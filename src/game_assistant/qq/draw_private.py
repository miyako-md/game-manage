"""Pull one due private reminder at a time. Never enqueue in the group outbox."""
from datetime import datetime, timedelta
import hashlib
import json
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict

from ..draw_plans import read_scoped_plan
from ..reminder_policy import SHANGHAI, in_quiet_time

GAMES = {'wuthering_waves': '鸣潮', 'nte': '异环', 'endfield': '终末地'}
POOLS = {'limited': '限定角色', 'standard': '常驻角色', 'weapon': '武器'}


class Receipt(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['sent', 'failed', 'unknown']


def delivery_limit(rule, now):
    # Bound time in transit, including a quiet period starting during transit.
    limit = now + timedelta(seconds=60)
    if rule.quiet_start != rule.quiet_end:
        hour, minute = map(int, rule.quiet_start.split(':'))
        local = now.astimezone(SHANGHAI)
        start = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
        limit = min(limit, start if start > local else start + timedelta(days=1))
    return limit.timestamp()


class PrivateDrawDelivery:
    def __init__(self, reminders, rules):
        self.reminders = reminders
        self.store = reminders.store
        self.rules = rules
        with self.store.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS qq_draw_delivery(
                key TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL, deadline REAL NOT NULL,
                attempted REAL NOT NULL, attempts INTEGER NOT NULL, status TEXT NOT NULL)""")

    def reserve(self, key, deadline, stamp):
        # A lost response or ACK is ambiguous. Only explicit transport rejection
        # can release a claim, with a fresh token to fence out late ACKs.
        token = uuid.uuid4().hex
        with self.store.transaction() as db:
            result = db.execute("""INSERT INTO qq_draw_delivery VALUES(?,?,?,?,1,'claimed')
                ON CONFLICT(key) DO UPDATE SET token=excluded.token, attempted=excluded.attempted,
                    attempts=attempts+1, status='claimed'
                WHERE status='failed' AND attempts<3 AND attempted<=?""",
                (key, token, deadline, stamp, stamp - 300))
            return token if result.rowcount else None

    def ack(self, token, status):
        with self.store.transaction() as db:
            db.execute("UPDATE qq_draw_delivery SET status=? WHERE token=? AND status='claimed'",
                       (status, token))
            return db.execute('SELECT 1 FROM qq_draw_delivery WHERE token=? AND status=?',
                              (token, status)).fetchone() is not None

    def claim(self):
        now = self.reminders.clock()
        stamp = now.timestamp()
        with self.store.transaction() as db:
            db.execute('DELETE FROM qq_draw_delivery WHERE deadline<?', (stamp - 86400,))
        for scope, rule, sender in self.rules.active():
            if rule.quiet_start != rule.quiet_end and in_quiet_time(rule, now):
                continue
            info = self.reminders.accounts.describe(scope)
            game = info['game']
            plan = read_scoped_plan(self.reminders.snapshots, scope, game)
            if not plan:
                continue
            _, generation = self.reminders.accounts.snapshot_bounds(scope)
            for target in sorted(plan['targets'], key=lambda t: t['deadline']):
                deadline = target['deadline'] / 1000
                if not stamp < deadline <= stamp + rule.hours * 3600:
                    continue
                name = ' '.join(target['name'].split())
                pool = target['pool']
                identity = (*self.store.scope_key(scope), generation, pool, name, target['deadline'])
                key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
                token = self.reserve(key, deadline, stamp)
                if token:
                    moment = datetime.fromtimestamp(deadline, SHANGHAI)
                    text = (f"【{GAMES[game]} · 卡池即将截止】\n{POOLS[pool]}「{name}」"
                            f"将于 {moment:%Y-%m-%d %H:%M}（北京时间）截止。")
                    return dict(id=token, user_id=sender, text=text,
                                expires_at=min(deadline, delivery_limit(rule, now)))
        return None


def install_private_draw_routes(app, reminders, rules):
    from ..cloud_app import allow_cloud_route
    delivery = PrivateDrawDelivery(reminders, rules)

    async def authorized(request: Request, response: Response):
        if not getattr(request.state, 'service_principal', False):
            raise HTTPException(401, 'service_auth_required')
        response.headers['Cache-Control'] = 'no-store'

    router = APIRouter(prefix='/internal/qq/draw-private', dependencies=[Depends(authorized)])

    @router.post('/claim')
    async def claim():
        return {'notice': delivery.claim()}

    @router.post('/{token}/ack')
    async def ack(token: str, receipt: Receipt):
        if not delivery.ack(token, receipt.status):
            raise HTTPException(404, 'notice_not_found')
        return {'ok': True}

    app.include_router(router)
    for route in router.routes:
        allow_cloud_route(app, route.path, route.methods, access='service')

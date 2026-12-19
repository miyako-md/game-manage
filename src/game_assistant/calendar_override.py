"""Per-event public calendar corrections, independent of collected snapshots."""
import hashlib
import json
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

from .identity.dependencies import require_user
from .calendar_feed import _boundary, BJ, GAMES


class Correction(BaseModel):
    game: str = Field(max_length=32)
    event_key: str = Field(pattern=r'^[a-f0-9]{64}$')
    end_at: str | None = Field(..., max_length=40)


def event_key(game, row):
    # A newly confirmed source boundary supersedes a correction; a recalculated
    # estimate must never supersede one. Keep repeated phases separate.
    parts = [game, row.get('version'), row.get('name'), row.get('category'),
             row.get('start_at') or row.get('start_date'), row.get('start_text')]
    parts.append(None if row.get('end_estimated') else row.get('end_at') or row.get('end_date'))
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def corrected_rows(store, game, rows):
    corrections = store.calendar_corrections(game)
    result = []
    for row in rows:
        if row.get('phases') or not (row.get('start_at') or row.get('start_date')) or row.get('permanent') or row.get('end_precision') == 'permanent':
            result.append(row)
            continue
        key = event_key(game, row)
        item = dict(row, event_key=key)
        if key in corrections:
            item.update(original_deadline=None if row.get('end_estimated') or row.get('end_basis') or row.get('end_precision') == 'version_end' else row.get('end_at') or row.get('end_date'),
                        end_at=corrections[key], end_date=corrections[key][:10], end_precision='manual',
                        end_estimated=False, end_basis='管理员修正，恢复自动后重新采用来源排期')
        result.append(item)
    return result


def install_corrections(app, public, cache):
    from .cloud_app import allow_cloud_route

    @app.post('/api/admin/calendar-override')
    async def correct(data: Correction, principal=Depends(require_user)):
        if not principal.is_admin:
            raise HTTPException(403, 'admin_required')
        if data.game not in GAMES or data.game not in public.sources:
            raise HTTPException(404, 'game_unavailable')
        rows = public.read(data.game, 'events').payload or []
        row = next((r for r in rows if r.get('event_key') == data.event_key), None)
        if row is None:
            raise HTTPException(409, 'calendar_changed')
        end = None
        if data.end_at is not None:
            try:
                start = _boundary(row, 'start')
                stamp = datetime.fromisoformat(data.end_at)
                if not stamp.tzinfo or not start < stamp <= start + timedelta(days=366):
                    raise ValueError
                end = stamp.astimezone(BJ).isoformat()
            except (ValueError, TypeError, OverflowError, KeyError):
                raise HTTPException(422, 'invalid_calendar_range') from None
        public.snapshots.set_calendar_correction(data.game, data.event_key, end)
        cache.clear()
        return {'ok': True}

    allow_cloud_route(app, '/api/admin/calendar-override', ['POST'])

"""Project only positive public recommendations, never an inventory or missing list."""
from functools import lru_cache
import json
from pathlib import Path


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name('guide-fit.json').read_text(encoding='utf-8'))


def guide_fit(game, guide, roles):
    index = catalog().get(game, {})
    data = (guide if game == 'endfield' or guide.get('image_review') or guide.get('supplement_url')
            else index.get('guides', {}).get(str(guide.get('id'))))
    if not data or not roles:
        return None
    names, equipment = set(), set()
    for role in roles:
        if not isinstance(role, dict):
            continue
        key = next((str(role[k]) for k in ('character_id', 'role_id', 'id') if role.get(k) is not None), '')
        raw = str(role.get('name') or role.get('role_name') or '').strip()
        name = index.get('ids', {}).get(key) or index.get('aliases', {}).get(raw, raw)
        if name:
            names.add(name)
        weapon = role.get('weapon') if isinstance(role.get('weapon'), dict) else {}
        detail = role.get('weapon_data')
        item = detail.get('weapon') if isinstance(detail, dict) else None
        equipped = ((item.get('weapon_name') if isinstance(item, dict) else None)
                    or weapon.get('name') or weapon.get('weapon_name') or role.get('weapon_name'))
        if isinstance(equipped, str) and equipped.strip():
            equipped = equipped.strip()
            if game=='nte' and equipped.startswith('「') and equipped.endswith('」'):
                equipped = equipped[1:-1]
            equipment.add(equipped)
    team = next((t for t in data.get('teams', []) if t and names.issuperset(t)), [])
    weapon = next((w for w in data.get('weapons', []) if w in equipment), '')
    return dict(team=team, weapon=weapon) if team or weapon else None

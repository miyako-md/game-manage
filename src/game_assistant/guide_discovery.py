"""Anonymous guide directory checks. New names are candidates, never game IDs."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re

import httpx


ROOT = 'https://gachage.win/zh/endfield/characters/'
WUWA_ROOT = 'https://gachage.win/zh/wuwa/characters/'
CATALOG = Path(__file__).with_name('endfield_guides.json')


class _Index(HTMLParser):
    def __init__(self, game):
        super().__init__()
        self.path = re.compile(rf'/zh/{game}/characters/([a-z0-9-]{{1,64}})/')
        self.roles = {}

    def handle_starttag(self, tag, attrs):
        if tag != 'a':
            return
        values = dict(attrs)
        href = values.get('href') or ''
        match = self.path.fullmatch(href)
        words = (values.get('data-name') or '').split()
        if match and words and re.fullmatch(r'[\u3400-\u9fff·A-Za-z0-9]{1,24}', words[0]):
            self.roles[match[1]] = words[0]


def discover(html, game='endfield'):
    if game == 'wuwa':
        from .guide_jobs import guide_roster
        root = WUWA_ROOT
        # The external index combines both Rover genders per element.
        names = {r['name'] + ('·'+r['attribute'] if r['name']=='漂泊者' else '')
                 for r in guide_roster()}
    elif game == 'endfield':
        root = ROOT
        reviewed = json.loads(CATALOG.read_text(encoding='utf-8'))['guides']
        names = {row['name'] for row in reviewed}
    else:
        raise ValueError('unknown_guide_index')
    index = _Index(game)
    index.feed(html)
    index.close()
    if len(names.intersection(index.roles.values())) < len(names) // 2:
        raise ValueError('incomplete_guide_index')
    return [dict(title=f'{name} · 养成与配装', name=name, url=f'{root}{slug}/',
                 published_at=None) for slug, name in index.roles.items() if name not in names][:50]


async def _read(root):
    async with httpx.AsyncClient(timeout=8, follow_redirects=False, trust_env=False) as client:
        async with client.stream('GET', root) as response:
            response.raise_for_status()
            data = bytearray()
            async for chunk in response.aiter_bytes(chunk_size=16384):
                data.extend(chunk)
                if len(data) > 512 * 1024:
                    raise ValueError('oversize_guide_index')
    return data.decode('utf-8')


async def check_index():
    return discover(await _read(ROOT))


async def check_wuwa_index():
    return discover(await _read(WUWA_ROOT), 'wuwa')

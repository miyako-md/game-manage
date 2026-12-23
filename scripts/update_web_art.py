"""Refresh the official picture addresses in web_art.json. Run by hand when a game adds a character.

  python scripts/update_web_art.py          show what would change
  python scripts/update_web_art.py --write  save it

Only addresses are stored: the pictures belong to the publishers and never enter this repository.
A new character is listed with its id; add its name and crop to the manifest by hand.
"""
import json
from pathlib import Path
import re
import sys
import urllib.request

MANIFEST = Path(__file__).resolve().parents[1] / 'src/game_assistant/web_art.json'
WUWA_PAGE = 'https://wutheringwaves.kurogames.com/zh/main/'
# Our kind of picture: the folder and the file-name ending on the official site.
WUWA_KINDS = {'full': ('desktop/role/lihui/', ''), 'smoke': ('desktop/role/detail/lihui-bg/', ''), 'scene': ('mobile/role/body/', '-super')}


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'game-manage-web-art/1'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode('utf-8')


def wuwa_addresses(script):
    """{character id: {kind: address}} from the site's own asset table."""
    urls = dict(re.findall(r'([\w$]+)="(https://wutheringwaves\.kurogames\.com/[^"]+\.(?:png|webp|jpg))"', script))
    values = dict(re.findall(r'(__vite_glob_\d+_\d+)=Object\.freeze\(Object\.defineProperty\(\{__proto__:null,default:([\w$]+)\}', script))
    found = {}
    for path, variable in re.findall(r'"[./]*assets/images/([^"]+)":(__vite_glob_\d+_\d+)', script):
        for kind, (folder, ending) in WUWA_KINDS.items():
            name = path.removeprefix(folder).rsplit('.', 1)[0]
            if path.startswith(folder) and '/' not in name and name.endswith(ending) and values.get(variable) in urls:
                found.setdefault(name.removesuffix(ending) if ending else name, {})[kind] = urls[values[variable]]
    return found


def main():
    page = fetch(WUWA_PAGE)
    script = fetch(re.search(r'src="(https://[^"]+/index-(?!legacy)[^"]+\.js)"', page)[1])
    addresses = wuwa_addresses(script)
    if not addresses:
        raise SystemExit('The official page has changed: no character pictures were recognised.')
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    roles, changed = manifest['wuwa']['roles'], 0
    for role in roles.values():
        for kind, url in addresses.get(role['id'], {}).items():
            if role.get(kind) != url:
                role[kind] = url
                changed += 1
    known = {role['id'] for role in roles.values()}
    print(f'{changed} addresses changed. New characters: {", ".join(sorted(set(addresses) - known)) or "none"}')
    if '--write' in sys.argv and changed:
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()

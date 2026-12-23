"""Build cloud frontend explicitly and mark the resulting pages for hosting."""
import argparse
import os
from pathlib import Path
import re
import subprocess

# The updater builds under a 320 MiB soft limit, where an unbounded heap once stalled
# for 30 minutes. A smaller heap collects earlier and gives the same files. CI builds
# with this script too, so a heap that has become too small fails there first.
NODE_HEAP = '--max-old-space-size=128'

# Two interfaces are published side by side until the former one is removed:
#   trial     /  current site     /next.html  redesigned site
#   switched  /  redesigned site  /next.html  redesigned site  /classic.html  former site
# The updater never installs an older commit, so going back is setting this to 'trial' again.
STAGE = 'switched'

CLOUD_MARK = 'data-service-mode="cloud"'
ENTRY_ASSET = re.compile(r'(?:src|href)="/assets/([^"]+)"')


def entry_pages(current, redesigned, stage):
    """Page name -> HTML for every address the site answers in this stage."""
    if stage == 'trial':
        return {'index.html': current, 'next.html': redesigned}
    if stage == 'switched':
        return {'index.html': redesigned, 'next.html': redesigned, 'classic.html': current}
    raise ValueError('Unknown interface stage')


def finish_pages(dist, stage=STAGE):
    """Name the pages for this stage, mark them for cloud hosting and list the other pages' files.

    An update keeps the previous release's files for tabs that are still open, and finds them by
    following file names from index.html. The installed updater is not replaced by an update and
    knows no other page of ours, so index.html names the entry files of the others.
    """
    pages = entry_pages(*((dist / name).read_text(encoding='utf-8') for name in ('index.html', 'next.html')), stage)
    if any('<html ' not in text or '</head>' not in text for text in pages.values()):
        raise ValueError('Build page missing html or head element')
    companions = sorted({name for page, text in pages.items() if page != 'index.html' for name in ENTRY_ASSET.findall(text)})
    if not companions:
        raise ValueError('Build page names no entry file')
    for page, text in pages.items():
        # The redesigned page links to the former one, which has moved once this stage gives it a page of its own.
        moved = ' data-former-page="/classic.html"' if 'classic.html' in pages and page != 'classic.html' else ''
        text = text.replace('<html ', f'<html {CLOUD_MARK}{moved} ', 1)
        if page == 'index.html':
            text = text.replace('</head>', f'  <meta name="companion-assets" content="{" ".join(companions)}" />\n  </head>', 1)
        # The same bytes wherever it is built: releases are also packaged on Windows.
        (dist / page).write_text(text, encoding='utf-8', newline='\n')
    return sorted(pages)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frontend', required=True, help='Repository frontend directory')
    args = parser.parse_args(argv)
    frontend = Path(args.frontend).resolve(strict=True)
    options = f"{os.environ.get('NODE_OPTIONS', '')} {NODE_HEAP}".strip()
    environment = dict(os.environ, VITE_SERVICE_MODE='cloud', NODE_OPTIONS=options)
    # In this order: `build` empties dist, `build:web` adds to it. One after the other, so that
    # their memory never adds up.
    for script in ('build', 'build:web'):
        result = subprocess.run(['npm.cmd' if os.name == 'nt' else 'npm','run',script],
                                cwd=frontend, env=environment, check=False)
        if result.returncode:
            return result.returncode
    finish_pages(frontend / 'dist')
    print('cloud_frontend_built')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Build cloud frontend explicitly and mark the resulting pages for hosting."""
import argparse
import os
from pathlib import Path
import subprocess

# The updater builds under a 320 MiB soft limit, where an unbounded heap once stalled
# for 30 minutes. A smaller heap collects earlier and gives the same files. CI builds
# with this script too, so a heap that has become too small fails there first.
NODE_HEAP = '--max-old-space-size=128'

# Every address answers with the same page. /next.html was its address on trial, and /classic.html
# that of the former interface: it stays only so that old bookmarks open the site instead of a 404.
PAGES = ('index.html', 'next.html', 'classic.html')
CLOUD_MARK = 'data-service-mode="cloud"'


def finish_pages(dist):
    """Mark the site's page for cloud hosting and write it under each of its addresses.

    An update keeps the previous release's files for tabs that are still open, and finds them by
    following file names from index.html. The other pages are the same, so that covers them too; a page
    with files of its own would have to be named in index.html, because the installed updater is not
    replaced by an update and knows no other page of ours.
    """
    text = (dist / 'next.html').read_text(encoding='utf-8')
    if '<html ' not in text or '</head>' not in text:
        raise ValueError('Build page missing html or head element')
    if '"/assets/' not in text:
        raise ValueError('Build page names no entry file')
    text = text.replace('<html ', f'<html {CLOUD_MARK} ', 1)
    for page in PAGES:
        # The same bytes wherever it is built: releases are also packaged on Windows.
        (dist / page).write_text(text, encoding='utf-8', newline='\n')
    return sorted(PAGES)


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

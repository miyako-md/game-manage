"""Official pictures for the site: fetched once, cropped, kept on the server's disk.

The repository only holds addresses (web_art.json). A browser asks for a name from that list, never
for an address, so this cannot be used to reach anything else. Downloads go through the vetted
downloader the QQ pictures use.
"""
import asyncio
import hashlib
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import re
import stat
import time
import uuid
import warnings

from fastapi import HTTPException
from PIL import Image
from starlette.responses import FileResponse

from .qq.assets import MAX_ARTWORK_SOURCE_PIXELS, _download

logger = logging.getLogger(__name__)
MANIFEST = json.loads((Path(__file__).parent / 'web_art.json').read_text(encoding='utf-8'))
HOSTS = frozenset(('wutheringwaves.kurogames.com', 'yh.wanmei.com', 'web.hycdn.cn',
                   'upload-os-bbs.hoyolab.com', 'is1-ssl.mzstatic.com'))
ON_DEMAND = frozenset('scene-' + key for key, row in MANIFEST['scenes'].items()
                      if row.get('prewarm') is False)
# Raise this when the drawing below changes, so that kept files are made again.
DRAWING = 1
RETRY_SECONDS = 600
# Largest file the QQ pictures read; the drawn ones stay far below.
MAX_FILE_BYTES = 4 * 1024 * 1024
FILE = re.compile(r'[a-z0-9_-]+-[0-9a-f]{12}\.webp')


# How large the QQ pictures draw a whole operator, against the official original.
ENDFIELD_SCALE = .797


def _names():
    """{name: (address, drawing)}; every picture the site may ask for."""
    # flat drops the transparency: the publisher fades these pictures out over its own page.
    names = {'scene-' + key: (row['url'], {'box': row.get('box'), 'width': row['width'], 'quality': 78, **({'flat': True} if row.get('flat') else {})})
             for key, row in MANIFEST['scenes'].items()}
    for role in MANIFEST['wuwa']['roles'].values():
        middle, top, width = role['crop']
        box = [middle - width // 2, top, middle + width // 2, top + round(width * 1.4)]
        names['wuwa-card-' + role['id']] = (role['full'], {'box': box, 'width': 440, 'quality': 80})
        names['wuwa-full-' + role['id']] = (role['full'], {'width': 1100, 'quality': 82})
        if 'smoke' in role:
            names['wuwa-smoke-' + role['id']] = (role['smoke'], {'width': 560, 'quality': 70})
        if 'scene' in role:
            names['wuwa-scene-' + role['id']] = (role['scene'], {'part': [0, 0, 1, .6], 'width': 750, 'quality': 74})
    for role in MANIFEST['nte']['roles'].values():
        middle, top = (value / 1000 for value in role['at'])
        # The posters differ in size but not in shape (16:9), so these are parts of the picture.
        wide, high = .74 * .75 * 9 / 16, .74
        names['nte-card-' + role['id']] = (role['poster'], {'part': [middle - wide / 2, top, middle + wide / 2, top + high], 'width': 510, 'quality': 78})
        names['nte-poster-' + role['id']] = (role['poster'], {'part': [middle - .34, 0, middle + .34, 1], 'width': 1000, 'quality': 76})
    # Only the QQ pictures show these, at this size: qq-sheet/portrait.js places them by the same numbers.
    for role in MANIFEST['endfield']['roles'].values():
        if 'full' in role:
            left, _, right, _ = role['box']
            names['endfield-full-' + role['id']] = (role['full'], {'box': role['box'], 'width': round((right - left) * role.get('scale', ENDFIELD_SCALE)), 'quality': 82})
    return names


NAMES = _names()


def draw(raw, plan):
    """The cropped, smaller WebP. Metadata is dropped."""
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        with Image.open(BytesIO(raw), formats=('JPEG', 'PNG', 'WEBP')) as source:
            if source.width * source.height > MAX_ARTWORK_SOURCE_PIXELS or getattr(source, 'n_frames', 1) != 1:
                raise ValueError('web_art_size')
            clear = 'A' in source.getbands() or 'transparency' in source.info
            image = source.convert('RGBA' if clear and not plan.get('flat') else 'RGB')
    box = plan.get('box')
    if plan.get('part'):
        left, top, right, bottom = plan['part']
        # Keep the asked width at the edge of the picture instead of adding an empty strip.
        left, right = (left - max(0, right - 1), min(1, right)) if right > 1 else (max(0, left), right - min(0, left))
        box = [round(left * image.width), round(top * image.height), round(right * image.width), round(min(1, bottom) * image.height)]
    if box:
        image = image.crop(box)
    if image.width > plan['width']:
        image = image.resize((plan['width'], round(image.height * plan['width'] / image.width)), Image.Resampling.LANCZOS)
    output = BytesIO()
    image.save(output, 'WEBP', quality=plan['quality'], method=4)
    return output.getvalue()


class WebArt:
    def __init__(self, directory, *, dns_resolver='system', names=NAMES):
        self.directory, self.names = Path(directory).absolute(), names
        self.options = {'dns_resolver': dns_resolver} if dns_resolver != 'system' else {}
        self._running, self._failed = {}, {}
        # Two at a time: the server is small, and the publishers close the connection on more.
        self._slots = asyncio.Semaphore(2)
        self._prewarm = None

    def file(self, name):
        address, plan = self.names[name]
        digest = hashlib.sha256(json.dumps([DRAWING, address, plan], sort_keys=True).encode()).hexdigest()[:12]
        return self.directory / f'{name}-{digest}.webp'

    def kept(self, name):
        """The path of a picture from the list that is already on disk, else None. Never downloads."""
        if not isinstance(name, str) or name not in self.names or self.directory.is_symlink():
            return None
        target = self.file(name)
        try:
            info = target.lstat()
        except OSError:
            return None
        return target if stat.S_ISREG(info.st_mode) and 0 < info.st_size <= MAX_FILE_BYTES else None

    def read(self, name):
        """The bytes of a kept picture, else None. Links are refused."""
        path = self.kept(name)
        if path is None:
            return None
        try:
            with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)), 'rb') as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
        except OSError:
            return None
        return data if len(data) <= MAX_FILE_BYTES and data[:4] == b'RIFF' and data[8:12] == b'WEBP' else None

    async def get(self, name):
        """The file, made on first use; None when it cannot be made now."""
        target = self.file(name)
        if target.is_file() and not target.is_symlink():
            return target
        if self._failed.get(name, 0) > time.monotonic():
            return None
        task = self._running.get(name)
        if task is None:
            task = self._running[name] = asyncio.create_task(self._make(name, target))
            task.add_done_callback(lambda _: self._running.pop(name, None))
        # A visitor who leaves must not stop the download the others wait for.
        return await asyncio.shield(task)

    async def _make(self, name, target):
        address, plan = self.names[name]
        try:
            async with self._slots:
                raw = await _download(address, timeout_seconds=15, timeout_cap=15, artwork=True, hosts=HOSTS, **self.options)
                data = await asyncio.to_thread(draw, raw, plan)
                await asyncio.to_thread(self._write, target, data)
            self._failed.pop(name, None)
            return target
        except Exception as error:
            # Never fatal: the page shows the smaller official picture instead.
            self._failed[name] = time.monotonic() + RETRY_SECONDS
            logger.warning('web_art_failed name=%s error=%s', name, error.args[0] if isinstance(error, ValueError) and error.args else type(error).__name__)
            return None

    def _write(self, target, data):
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.directory.is_symlink():
            raise ValueError('web_art_directory')
        temporary = self.directory / f'.{uuid.uuid4().hex}.tmp'
        try:
            temporary.write_bytes(data)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)

    def _tidy(self):
        """Remove the files of pictures that were redrawn or dropped from the list."""
        if not self.directory.is_dir() or self.directory.is_symlink():
            return
        kept = {self.file(name).name for name in self.names}
        for path in self.directory.iterdir():
            if path.is_file() and not path.is_symlink() and FILE.fullmatch(path.name) and path.name not in kept:
                path.unlink()

    def start_prewarm(self, *, delay=60, pause=1.5):
        async def run():
            await asyncio.sleep(delay)
            await asyncio.to_thread(self._tidy)
            # What every page shows comes first, then the character lists, then what only QQ shows.
            newest = MANIFEST['wuwa']['roles'][MANIFEST['wuwa']['newest']]['id']
            order = ('scene-', 'wuwa-full-' + newest, 'nte-card-', 'wuwa-card-', 'wuwa-smoke-', 'nte-poster-', 'wuwa-scene-')
            for name in sorted(self.names, key=lambda item: next((index for index, start in enumerate(order) if item.startswith(start)), 9)):
                if name not in ON_DEMAND and not self.file(name).is_file():
                    await self.get(name)
                    await asyncio.sleep(pause)
        self._prewarm = asyncio.create_task(run())

    async def aclose(self):
        tasks = [task for task in (self._prewarm, *self._running.values()) if task]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def install_web_art(app, directory, *, dns_resolver='system'):
    from .cloud_app import allow_cloud_route
    art = app.state.web_art = WebArt(directory, dns_resolver=dns_resolver)

    @app.get('/api/art/{name}.webp')
    async def picture(name: str):
        if name not in art.names:
            raise HTTPException(404, 'art_not_found')
        path = await art.get(name)
        if path is None:
            raise HTTPException(503, 'art_unavailable')
        return FileResponse(path, media_type='image/webp')
    allow_cloud_route(app, '/api/art/{name}.webp', ['GET'])
    return art

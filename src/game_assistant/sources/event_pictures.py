"""The official picture that belongs to one event, for the site's `own_images`.

A version notice lists many events under one cover, so `image_urls` says nothing about an event.
Ownership needs evidence: a reviewed entry (event_art.json, or the QQ calendar's), or a notice about
that event alone. Without evidence an event has no picture of its own. Parts of a long picture are
cut by the publisher's own image service, so nothing is downloaded or drawn on our server.
"""
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from .article_content import article_images
from .public_content import VERSION, event_key, key

logger = logging.getLogger(__name__)
MANIFEST = Path(__file__).resolve().parents[1] / 'event_art.json'
# Publishers whose image service can cut a picture, all of them already shown by the site.
OSS = {'prod-alicdn-community.kurobbs.com', 'web.hycdn.cn'}
COS = {'bbs-upload.tajiduo.com'}
LIMIT = 3
# Notices about a whole version. Their cover stands for the version, never for an event.
GENERAL = re.compile(r'版本.{0,20}(?:内容说明|更新|维护|预告|前瞻|预下载|通讯|导览|资讯|日历|汇总)|(?:停服|更新)维护|更新公告|活动日历|活动汇总')
BANNER = re.compile(r'唤取|寻访|申领|棋盘|卡池|研募')
MARKED = re.compile(r'[「『<〈＜\[【“]([^」』>〉＞\]】”]+)[」』>〉＞\]】”]')
SPLIT = re.compile(r'[|丨｜]')


def cut(image, box):
    """The address of a part of a picture, or None where the publisher cannot cut."""
    host, (x, y, w, h) = urlsplit(image).hostname, box
    if host in OSS:
        return f'{image}?x-oss-process=image/crop,x_{x},y_{y},w_{w},h_{h}{"/resize,w_1280" if w > 1280 else ""}/format,webp'
    return f'{image}?imageMogr2/cut/{w}x{h}x{x}x{y}/format/webp' if host in COS else None


def load_reviewed(path=MANIFEST):
    """{(game, version, name): address}. One malformed entry disables the list instead of cutting wrongly."""
    from game_assistant.web_art import NAMES
    found = {}
    try:
        for source in json.loads(Path(path).read_text(encoding='utf-8'))['sources']:
            for tile in source['tiles']:
                if 'art' in tile:
                    address = f"/api/art/{tile['art']}.webp" if tile['art'] in NAMES else None
                else:
                    x, y, w, h = box = tile['box']
                    inside = all(type(v) is int for v in box) and x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= source['width'] and y + h <= source['height']
                    address = cut(source['image'], box) if inside and article_images(source['image']) == [source['image']] else None
                name = (source['game'], source['version'], key(tile['name']))
                if not address or not name[2] or name in found:
                    raise ValueError(tile['name'])
                found[name] = address
    except (OSError, ValueError, TypeError, KeyError) as error:
        logger.warning('event_art_invalid error=%s', type(error).__name__)
        return {}
    return found


REVIEWED = load_reviewed()


def reviewed_picture(event, game, reviewed=None):
    found = (REVIEWED if reviewed is None else reviewed).get((game, str(event.get('version') or ''), key(event.get('name'))))
    if found or game != 'nte':
        return found
    # The QQ calendar has its own reviewed list, matched by version, name and dates.
    from game_assistant.qq.calendar_art import CALENDAR_ART
    hit = CALENDAR_ART.lookup(CALENDAR_ART.match_event(event, game))
    return cut(hit[0].image_url, hit[1].box) if hit else None


def _title(article):
    return re.sub(r'#[^#]*#', '', article.get('title') or article.get('subject') or '').strip()


def _instant(value):
    try:
        value = value if isinstance(value, datetime) else datetime.fromisoformat(value)
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _in_time(event, article):
    """Names return every version, so a notice only speaks for the event it was published around."""
    posted = _instant(article.get('published_at'))
    start = _instant(event.get('start_at')) or _instant(event.get('start_date')) or _instant(event.get('published_at'))
    end = _instant(event.get('end_at')) or _instant(event.get('end_date'))
    return bool(posted and start and start - timedelta(days=30) <= posted <= (end or start + timedelta(days=45)) + timedelta(days=1))


def _nte_pool(event, article, title, pictures):
    """Boards and their notices carry different names; the notice says which S-class item the board gives."""
    kind = {'角色卡池': '角色', '弧盘研募': '弧盘'}.get(event.get('category'))
    body, name = article.get('body') or '', key(event.get('name'))
    if not kind or not name or not pictures:
        return None
    given = {key(found) for found in re.findall(rf'限定S级{kind}「([^」]+)」', body)}
    if given != {name}:
        return None
    if re.search(rf'「[^」]+」{"限定棋盘" if kind == "角色" else "弧盘研募"}(?:计划)?即将开启', title):
        return pictures[0]
    # A return is one post of exactly three pictures: the board, the arc and the gifts, each with its name printed.
    if re.search(r'限定S级角色「[^」]+」即将返场', title) and len(pictures) == 3:
        return pictures[kind == '弧盘']
    return None


def notice_picture(event, article, game):
    """The picture of a notice that is about this event, else None."""
    title, pictures = _title(article), [url for url in article_images(article.get('images')) if not urlsplit(url).path.lower().endswith('.gif')]
    cover = article_images(article.get('cover'))
    declared = VERSION.search(title)
    if not title or not (pictures or cover) or not _in_time(event, article) or declared and event.get('version') and declared[1] != event['version']:
        return None
    if game == 'nte' and event.get('category') in ('角色卡池', '弧盘研募'):
        return _nte_pool(event, article, title, pictures)
    # “「X」版本…” is the version's own notice; a character's profile is not its banner.
    if GENERAL.search(title) or bool(BANNER.search(event.get('category') or '')) != bool(BANNER.search(title)):
        return None
    name = event_key(event.get('name'))
    names = [event_key(found) for found in MARKED.findall(title)]
    if not names and len(parts := SPLIT.split(title)) > 1:
        names = [event_key(parts[-1])]
    names = [found for found in names if found and found not in ('异环', '鸣潮', '终末地')]
    if not name or name not in names:
        return None
    if len(names) == 1:
        return (cover or pictures)[0]
    # One notice for several events: the first has the cover, the others the picture at their own heading.
    place = names.index(name)
    return cover[0] if not place and cover else pictures[place] if len(pictures) == len(names) else None


def own_pictures(event, articles, game):
    """Best first; empty when nothing proves that a picture belongs to this event."""
    found = [reviewed_picture(event, game), *(notice_picture(event, article, game) for article in articles), *(event.get('own_images') or [])]
    return list(dict.fromkeys(url for url in found if url))[:LIMIT]


def with_own_pictures(rows, articles, game):
    """`own_images` is added beside `image_urls`, which older pages and the QQ pictures keep using."""
    result = []
    for row in rows:
        pictures = own_pictures(row, articles, game)
        result.append({**row, 'own_images': pictures} if pictures else row)
    return result

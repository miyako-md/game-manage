"""公告: the newest official articles, without their addresses.

What to list is decided here, for the picture and the text alike. The categories follow frontend/src/articles.js.
"""
import re

from . import presentation as view
from .commands import GAME_NAMES
from .event_views import moment

LIMITS = {'all': 4, 'one': 12}
VERSION, MAINTENANCE, POOL, REPAIR, EVENT, NOTICE = '版本更新', '维护', '卡池', '修复和补偿', '活动', '公告'
# In this order: the first that fits names the article.
CATEGORIES = (
    (VERSION, re.compile(r'版本.{0,16}(?:内容说明|更新说明|更新公告|更新内容)|版本更新一览|活动日历')),
    (MAINTENANCE, re.compile(r'维护|停服|预下载|更新预告')),
    (POOL, re.compile(r'唤取|申领|寻访|棋盘|研募|卡池|限定.{0,12}返场')),
    (REPAIR, re.compile(r'修复|补偿|(?:异常|问题)(?:说明|处理)')),
    (EVENT, re.compile(r'活动|签到|盲盒|礼包')),
)
ALWAYS = frozenset((VERSION, MAINTENANCE, POOL, REPAIR))
PROMOTION = re.compile(r'音乐|主题曲|原声|单曲|(?<![A-Za-z])(?:EP|PV|MV|OST)(?![A-Za-z])|宣传片|预告片|短片|纪录片|同人|投稿|征集|创作激励|实录|印象|档案|闲趣|日常\s*[丨|｜]'
                       r'|时装展示|直播|前瞻|研发通讯|壁纸|表情包|售票|门票|转发抽奖|互动抽奖', re.I)
NAMED = re.compile(r'^\s*《(?:鸣潮|异环|终末地|明日方舟[:：]终末地)》\s*')
SOURCE = ('game_id', 'state', 'stale', 'fetched_at', 'readable', 'left_out', 'old')
ARTICLE = ('game_id', 'title', 'category', 'published_at', 'cover_url')
FIELDS = frozenset((*SOURCE, *ARTICLE, 'sources', 'articles', 'limit'))


def category(title):
    """One of the six names a reader sees."""
    return next((name for name, pattern in CATEGORIES if pattern.search(title)), NOTICE)


def promotional(title):
    """Whether an article only advertises: films, music, fan works, character stories, streams.

    A version, maintenance, pool or repair notice is never one, whatever other words its title has."""
    return category(title) not in ALWAYS and bool(PROMOTION.search(title))


def _title(row):
    from .render_snapshot import _clean_text
    text = re.sub(r'\s+', ' ', NAMED.sub('', _clean_text(row.get('title') or ''))).strip()
    return text if len(text) <= 120 else text[:119] + '…'


def _cover(row):
    from .assets import safe_event_url
    pictures = [*(row.get('images') if isinstance(row.get('images'), list) else []), *(row.get('image_urls') if isinstance(row.get('image_urls'), list) else []),
                row.get('cover'), row.get('cover_url'), row.get('banner'), row.get('image_url')]
    return next((safe for url in pictures if (safe := safe_event_url(url))), None)


def read(game, snapshot, limit):
    """(source, articles) of one game, newest first."""
    from game_assistant.sources.public_content import key, visible_article
    found, hidden, seen = [], False, {}
    for row in view.rows(snapshot.payload):
        title = _title(row)
        if not title or row.get('decision') and not visible_article(row):
            continue
        if promotional(title):
            hidden = True
            continue
        stamp = moment(row.get('published_at'))
        article = {'game_id': game, 'title': title, 'category': category(title), 'published_at': stamp.isoformat() if stamp else None, 'cover_url': _cover(row)}
        # The same rule as the site's list: one title on one day is one article, whichever source it came from.
        same = seen.get(ident := (key(title), stamp and stamp.date()))
        if same is not None:
            same['cover_url'] = same['cover_url'] or article['cover_url']
            continue
        seen[ident] = article
        # A text that could not be read says nothing about how old the list is.
        found.append((article, stamp, bool(row.get('source_stale')) and row.get('content_status') not in ('error', 'stale')))
    found = sorted(found, key=lambda item: item[1].timestamp() if item[1] else 0, reverse=True)[:limit]
    stale = getattr(snapshot, 'stale', None)
    source = {'game_id': game, 'state': str(snapshot.state)[:32], 'stale': stale if type(stale) is bool else snapshot.state not in ('ok', 'success'),
              'fetched_at': snapshot.fetched_at, 'readable': isinstance(snapshot.payload, list), 'left_out': hidden, 'old': sum(item[2] for item in found)}
    return source, [item[0] for item in found]


def content(snapshots):
    limit = LIMITS['one' if len(snapshots) == 1 else 'all']
    parts = [read(game, snapshot, limit) for game, snapshot in snapshots.items()]
    return {'sources': [source for source, _ in parts], 'articles': [article for _, articles in parts for article in articles], 'limit': limit}


def clean(value):
    """What ``content`` could have made of these fields; anything else makes a snapshot invalid."""
    from .assets import safe_event_url
    known = frozenset((*(name for name, _ in CATEGORIES), NOTICE))
    articles = [{**{name: row[name] for name in ARTICLE}, 'title': _title(row), 'category': category(row['title']), 'cover_url': safe_event_url(row['cover_url'])} for row in value['articles']]
    if not all(row['category'] in known and row['game_id'] in GAME_NAMES and not promotional(row['title']) for row in articles):
        raise ValueError('qq_news_invalid')
    return {'sources': [{name: row[name] for name in SOURCE} for row in value['sources']], 'articles': articles, 'limit': value['limit']}


def _day(value, now):
    stamp = moment(value)
    if stamp is None:
        return '日期未知'
    year = f'{stamp.year}年' if (now - stamp).days > 180 and stamp.year != now.astimezone(view.BEIJING).year else ''
    return f'{year}{stamp.month}月{stamp.day}日'


def _state(source, articles, now):
    stamp = moment(source['fetched_at'])
    at = '更新时间未知' if stamp is None else f'更新于 {_day(source["fetched_at"], now)} {stamp:%H:%M}'
    if not source['readable']:
        return '还没有公告数据' if source['state'] == 'never' else '公告数据读取失败'
    if source['stale']:
        return f'公告数据已过期，{at}'
    if not articles:
        return '最近只有宣传内容，没有列出' if source['left_out'] else '没有公告'
    return f"{source['old']} 条公告的数据已过期，{at}" if source['old'] else ''


def document(value, now):
    """The picture as text, in the same order and without addresses."""
    single, sections = len(value['sources']) == 1, []
    for source in value['sources']:
        articles = [row for row in value['articles'] if row['game_id'] == source['game_id']]
        state = _state(source, articles, now)
        sections.append({'title': '' if single else GAME_NAMES[source['game_id']], 'layout': 'rows', 'fields': [view.field('状态', state)] if state else [],
                         'rows': [{'title': f"{view.text(row['title'], 74)}（{row['category']}，{_day(row['published_at'], now)}）"} for row in articles]})
    hidden = '宣传片、音乐和同人投稿没有列出。' if not single or value['sources'][0]['left_out'] else ''
    first = value['sources'][0]
    stamp = moment(first['fetched_at'])
    updated = f"公告更新于 {_day(first['fetched_at'], now)} {stamp:%H:%M}。" if single and stamp else ''
    name = GAME_NAMES[first['game_id']]
    return view.document('list', first['game_id'] if single else 'all', f'{name}公告' if single else '公告', sections=sections,
                         footer=updated + hidden + ('看三款游戏的公告，发「公告」' if single else f'看一款游戏的更多公告，发「{name} 公告」'))

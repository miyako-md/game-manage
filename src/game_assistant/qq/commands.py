"""Small explicit self-query grammar and QQ reply text sanitizing."""
from dataclasses import dataclass
from functools import lru_cache
import re
import unicodedata

GAMES = {'ww':'wuthering_waves','鸣潮':'wuthering_waves','wuthering_waves':'wuthering_waves',
         'yh':'nte','异环':'nte','nte':'nte','终末地':'endfield','endfield':'endfield'}
GAME_NAMES = {'wuthering_waves':'鸣潮','nte':'异环','endfield':'终末地'}

VERBS = {'查询':'summary','query':'summary','总览':'summary','概览':'summary','summary':'summary',
         '角色':'roles','干员':'roles','roles':'roles','体力':'stamina','stamina':'stamina',
         '探索':'exploration','exploration':'exploration','挑战':'combat','战斗':'combat','combat':'combat',
         '进度':'progress','progress':'progress','抽卡':'gacha','寻访':'gacha','gacha':'gacha',
         '活动':'events','近期活动':'recent_events','events':'events','recent_events':'recent_events','日历':'calendar','calendar':'calendar','公告':'news','资讯':'news','news':'news',
         '刷新':'refresh','refresh':'refresh'}
VERBS.update({'帮助':'help','help':'help','数据坞':'calabash','calabash':'calabash','活动进度':'activities','activities':'activities',
              '资源':'resources','resources':'resources','房产':'realestate','realestate':'realestate',
              '车辆':'vehicles','vehicles':'vehicles','队伍':'teams','teams':'teams','档案':'record','record':'record'})
VERBS.update({'理智':'stamina','练度':'training','全员练度':'training','training':'training',
              '地区':'regions','地区建设':'regions','regions':'regions','帝江号':'ship','ship':'ship','寻访战报':'gacha',
              '光荣之路':'honor','勋章':'honor','奖章':'honor','honor':'honor'})
VERBS.update({'规划':'draw_plan','抽卡规划':'draw_plan','寻访规划':'draw_plan','plan':'draw_plan'})
DRAW_COMMANDS = {'draw_pity':'保底', 'draw_odds':'概率', 'draw_sim':'模拟', 'draw_decision':'决策'}
DRAW_POOLS = {'限定':'limited', '常驻':'standard', '武器':'weapon'}
VERBS.update({label:key for key,label in DRAW_COMMANDS.items()})
VERBS.update({'成就':'progress','配队':'teams','试抽':'draw_sim'})
VERBS.update({'攻略':'guide','角色攻略':'guide','guide':'guide','guides':'guide'})
PAGED_COMMANDS = frozenset(('help','overview','summary','status','roles','exploration','combat','progress','gacha','calendar','events','recent_events','news',
                            'resources','realestate','vehicles','teams','ship','honor'))
MAX_PAGE = 100
# Answered by login.py with the message itself, not by a query.
SIGN_IN = frozenset(('login','login_done','phone','site_login','site_logout'))
ALL_GAMES = tuple(GAME_NAMES)
WW, NTE, EF = ('wuthering_waves',), ('nte',), ('endfield',)


@dataclass(frozen=True)
class Entry:
    """The (command, game) pairs a line makes valid, and how help writes it."""
    command: str
    section: str = ''  # '' keeps a command working without listing it
    syntax: str = ''  # words in [ ] can be replaced
    description: str = ''
    games: tuple = ()
    bare: bool = False  # also valid without a game


TOGETHER, ONE_GAME, OWN, ACCOUNT = '三款游戏一起看', '看一款游戏', '各游戏专属', '绑定和账号'
# The single source of valid commands: the parser rejects every pair missing here, and help lists
# exactly the lines with a section, in this order.
REGISTRY = (
    Entry('overview',TOGETHER,'我的','体力、待办、进度、活动、抽卡',bare=True),
    Entry('calendar',TOGETHER,'日历','活动的开始和截止时间',bare=True),
    Entry('news',TOGETHER,'公告','最近的官方公告',bare=True),
    Entry('summary',ONE_GAME,'[鸣潮]','体力、待办、进度、活动、抽卡',ALL_GAMES),
    Entry('roles',ONE_GAME,'[鸣潮] 角色','全部角色和等级',ALL_GAMES),
    Entry('roles',ONE_GAME,'[鸣潮] [今汐]','属性、武器、技能、装备',ALL_GAMES),
    Entry('guide',ONE_GAME,'[鸣潮] [今汐] 攻略','配队、加点、武器和装备推荐',ALL_GAMES,bare=True),
    Entry('exploration',ONE_GAME,'[鸣潮] 探索','各地区的探索度',ALL_GAMES),
    Entry('gacha',ONE_GAME,'[鸣潮] 抽卡','出货记录、平均抽数、已垫抽数',ALL_GAMES),
    Entry('draw_plan',ONE_GAME,'[鸣潮] 抽卡规划','够抽多少次，抽到目标的概率',ALL_GAMES),
    Entry('draw_sim',ONE_GAME,'[鸣潮] 试抽 [60]','随机模拟，次数自己填',ALL_GAMES),
    Entry('calendar',ONE_GAME,'[鸣潮] 日历','只看这款游戏的活动',ALL_GAMES),
    Entry('news',ONE_GAME,'[鸣潮] 公告','只看这款游戏的公告',ALL_GAMES),
    Entry('combat',OWN,'鸣潮 挑战','深塔、海墟、全息',WW),
    Entry('resources',OWN,'鸣潮 资源','星声和贝币收入',WW),
    Entry('progress',OWN,'异环 成就','各分类完成数',NTE),
    Entry('realestate',OWN,'异环 房产','住处和家具',NTE),
    Entry('vehicles',OWN,'异环 车辆','性能和改装',NTE),
    Entry('teams',OWN,'异环 配队','官方推荐的整队',NTE),
    Entry('combat',OWN,'终末地 挑战','战争回响、丰碑、合约',EF),
    Entry('ship',OWN,'终末地 帝江号','舱室和驻守干员',EF),
    Entry('honor',OWN,'终末地 奖章','光荣之路',EF),
    Entry('login',ACCOUNT,'登录 [鸣潮]','没有账号会自动建好',ALL_GAMES,bare=True),
    Entry('login_done',ACCOUNT,'完成','终末地扫码以后发',EF),
    Entry('dashboard',ACCOUNT,'网站','网站的网址',bare=True),
    Entry('site_login',ACCOUNT,'登录网站 [短码]','用 QQ 登录网站，不用密码',bare=True),
    Entry('site_logout',ACCOUNT,'退出网站','退出所有浏览器',bare=True),
    Entry('binding',ACCOUNT,'绑定 [绑定码]','已经有网站账号的用',bare=True),
    Entry('status',ACCOUNT,'账号','授权了哪些游戏，是否过期',bare=True),
    Entry('refresh',ACCOUNT,'刷新 [鸣潮]','重新读取这款游戏的数据',ALL_GAMES),
    Entry('checkin','签到','签到','本人全部可用项目，遵守网页排除设置',bare=True),
    Entry('checkin','签到','[鸣潮] 签到','也可指定游戏签到或社区签到',ALL_GAMES),
    Entry('checkin','签到','签到状态','只看今天',bare=True),
    Entry('checkin','签到','签到记录','最近 30 天，后加页码翻页',bare=True),
    Entry('checkin','签到','自动签到','查看设置，后加开启或关闭切换总开关',bare=True),
    Entry('checkin','签到','[鸣潮] 自动签到 开启','也可分游戏签到、社区签到，开启可改为关闭',ALL_GAMES),
    # Still answered, not listed: help itself, and what later pictures take over.
    Entry('help',games=ALL_GAMES,bare=True),
    Entry('phone',bare=True),  # a phone number in the message: only answered with a warning
    Entry('progress',games=WW),
    Entry('draw_pity',games=ALL_GAMES),
    Entry('draw_odds',games=ALL_GAMES),
    Entry('draw_decision',games=ALL_GAMES),
    Entry('events',games=ALL_GAMES,bare=True),
    Entry('recent_events',games=ALL_GAMES,bare=True),
)
ACCEPTED = frozenset((entry.command,game) for entry in REGISTRY for game in entry.games+((None,) if entry.bare else ()))
# Words whose own picture is gone: they now ask for the one that took over their content.
MERGED = {'events':'calendar','recent_events':'calendar'}
# Words that only one game has, although others know the command under another word.
WORD_GAMES = {'成就':NTE}

# Retired for one release cycle: the old words still parse, but only to a
# fixed notice that never reads account data or builds an old panel. Delete
# together with the 'retired' branches in query_routes.py and group_settings.py.
_TO_HELP = '该指令已下线，发送「帮助」查看现有指令。'
RETIRED = {  # command: (games it is retired for, None = all games and the bare word; reply)
    'stamina':(None,_TO_HELP),'calabash':(None,_TO_HELP),'activities':(None,_TO_HELP),'record':(None,_TO_HELP),
    'training':(None,'该指令已下线，请改用「终末地 角色」。'),
    'regions':(None,'该指令已下线，请改用「终末地 探索」。'),
    'progress':(EF,_TO_HELP),'combat':(NTE,_TO_HELP),
}


def accepts(command, game=None):
    return (command,game) in ACCEPTED


def retired_reply(verb, game=None):
    games,reply=RETIRED.get(verb,((),None))
    return reply if games is None or game in games else None


@dataclass(frozen=True)
class Command:
    command: str
    game: str | None = None
    code: str | None = None
    role_name: str | None = None
    page: int = 1
    retired: str | None = None  # the retired verb, see RETIRED
    pool: str | None = None
    pulls: int | None = None
    channel: str | None = None  # of 终末地, for 登录
    action: str | None = None
    kind: str | None = None
    enabled: bool | None = None


@lru_cache(maxsize=None)
def _catalog_names(game):
    from ..character_search import catalog_entries, normalize_search
    from .guides import catalog, endfield_catalog
    from .public_asset_catalog import CATALOG
    names={name for row in catalog_entries(game) for name in (row['canonical_name'],*row['aliases'])}
    for row in endfield_catalog() if game=='endfield' else catalog()['guides'].get(game,()):
        names.update((row['name'],*row.get('aliases',())))
        # The forms of one name, as the pictures write them: 漂泊者·湮灭.
        if row['name']=='漂泊者':names.add(row['name']+'·'+row['attribute'])
    # The picture catalogue also holds numbers and file names.
    names.update(name for name in CATALOG['games'][game]['role'] if not name.isascii())
    return frozenset(map(normalize_search,names))


def catalog_role(game, name):
    """Whether this is the whole name or an alias of a published character."""
    from ..character_search import normalize_search
    key=normalize_search(name)
    return bool(key) and key in _catalog_names(game)


def _verb(word, game):
    return VERBS.get(word) if game in WORD_GAMES.get(word,(game,)) else None


# Signing in, in either order and with or without spaces. 登陆 is a common misspelling.
_GAME_WORD = '|'.join(sorted(map(re.escape,GAMES),key=len,reverse=True))
CHECKIN = re.compile(rf'(?:(?P<game>{_GAME_WORD})\s*)?(?P<verb>游戏签到|社区签到|自动签到|签到)(?:\s*(?P<switch>开启|关闭))?')


def _checkin(raw):
    if raw in ('确认自动签到', '自动签到 确认'):
        return Command('checkin', action='confirm')
    if raw in ('拒绝自动签到', '取消自动签到', '自动签到 拒绝', '自动签到 取消'):
        return Command('checkin', action='reject')
    if raw == '签到状态':
        return Command('checkin', action='today')
    if match := re.fullmatch(r'签到记录(?:\s+([1-9][0-9]*))?', raw):
        return Command('checkin', action='history', page=int(match[1] or 1))
    if match := CHECKIN.fullmatch(raw):
        game, verb, switch = GAMES.get(match['game']), match['verb'], match['switch']
        kind = {'游戏签到': 'game', '社区签到': 'community'}.get(verb)
        if (kind and not game) or (switch and verb == '签到'):
            return None
        action = 'set' if switch else 'settings' if verb == '自动签到' else 'run'
        return Command('checkin', game, action=action, kind=kind, enabled=switch == '开启' if switch else None)


_CHANNEL_WORD = '官服|[bB]服'
LOGIN = re.compile(rf'(?:(?:登录|登陆|注册)\s*(?P<after>{_GAME_WORD})?|(?P<before>{_GAME_WORD})\s*(?:登录|登陆|注册))\s*(?P<channel>{_CHANNEL_WORD})?')
# The code as people copy it: small letters, spaces inside, the brackets of the help picture, or the word itself.
SITE_LOGIN = re.compile(r'(?:(?:登录|登陆)\s*网站|网站\s*(?:登录|登陆))\s*[\[【「]?\s*(?:短码|(?P<code>[A-Za-z0-9](?:[A-Za-z0-9 -]{0,30}[A-Za-z0-9])?))?\s*[\]】」]?')
SITE_LOGOUT = re.compile(r'(?:退出|登出)\s*网站(?:登录)?')
DONE = re.compile(r'(?:终末地\s*)?(?:完成|扫好了)')
PHONE = re.compile(r'(?<!\d)(?:\+?86[- ]?)?1[3-9]\d[- ]?\d{4}[- ]?\d{4}(?!\d)')
_AROUND_PHONE = re.compile(r'手机号码?|手机|号码|短信|验证码|绑定|[\s:：,，.。;；/+-]+')


def _has_phone(text):
    """A phone number in a sign-in, or alone, or with a code from an SMS: nothing for a group to read."""
    text = unicodedata.normalize('NFKC',text)
    if not PHONE.search(text):return False
    return bool(re.search('登录|登陆|注册',text)) or re.fullmatch(r'(?:\d{4,8})?',_AROUND_PHONE.sub('',PHONE.sub(' ',text,count=1))) is not None


def parse_command(content, owned=None):
    """``owned(game, name)`` tells whether the sender has a character that no catalogue lists."""
    if not isinstance(content, str) or len(content)>512:
        return Command('help')
    raw = re.sub(r'<@!?\d+>', '', content).strip().lstrip('/').strip()
    if any(ord(c)<32 and c not in ('\t','\n','\r') for c in raw):
        return Command('help')
    if _has_phone(raw):
        return Command('phone')
    if checkin := _checkin(raw):
        # Only the leading bot mention is a wake word. Never interpret a
        # trailing mention as an instruction to act for someone else.
        if re.search(r'<@!?\d+>', re.sub(r'^\s*<@!?\d+>', '', content)):
            return Command('help')
        return checkin
    if found := LOGIN.fullmatch(raw):
        channel = {None:None,'官服':'official'}.get(found['channel'],'bilibili')
        # Only 终末地 has a second channel.
        game = GAMES.get(found['after'] or found['before'] or ('endfield' if channel else None))
        return Command('login',game,channel=channel if game=='endfield' else None)
    if found := SITE_LOGIN.fullmatch(unicodedata.normalize('NFKC',raw)):
        return Command('site_login',code=re.sub('[ -]','',found['code']).upper() if found['code'] else None)
    if SITE_LOGOUT.fullmatch(raw):
        return Command('site_logout')
    if DONE.fullmatch(raw):
        return Command('login_done','endfield')
    parts = raw.split()
    if len(parts)==2 and parts[0] in ('绑定','bind') and re.fullmatch(r'[A-Za-z0-9_-]{4,128}',parts[1]):
        return Command('binding',code=parts[1])
    if raw in ('帮助','help','?',''):
        return Command('help')
    if raw in ('账号','我的账号','状态','status'):
        return Command('status')
    if raw in ('我的','总览','我的总览','overview','my'):
        return Command('overview')
    if len(parts)==2 and parts[0] in ('我的','总览','我的总览','overview','my','账号','我的账号','状态','status'):
        if re.fullmatch(r'[0-9]+',parts[1]) and 1<=int(parts[1])<=MAX_PAGE:
            return Command('status' if parts[0] in ('账号','我的账号','状态','status') else 'overview',page=int(parts[1]))
    if raw in ('网站','看板','dashboard'):
        return Command('dashboard')
    if raw in GAMES:
        return Command('summary',GAMES[raw])
    if len(parts)==1 and parts[0] in VERBS and retired_reply(VERBS[parts[0]]):
        return Command('retired',retired=VERBS[parts[0]])
    if parts and parts[0] in VERBS and accepts(VERBS[parts[0]]):
        verb=MERGED.get(VERBS[parts[0]],VERBS[parts[0]])
        if len(parts)==1:return Command(verb)
        if len(parts)==2 and re.fullmatch(r'[0-9]+',parts[1]):
            if verb in PAGED_COMMANDS and 1<=int(parts[1])<=MAX_PAGE:
                return Command(verb,page=int(parts[1]))
            return Command('help')
    # Compact forms: 鸣潮日历 for every word, 鸣潮今汐 only for a whole catalogue name.
    if parts:
        for alias in ('鸣潮','异环','终末地'):
            word=parts[0].removeprefix(alias)
            if word!=parts[0] and (_verb(word,GAMES[alias]) or catalog_role(GAMES[alias],word)):
                parts=[alias,word,*parts[1:]]
                break
    if len(parts)<2:return Command('help')
    if parts[0] in GAMES and _verb(parts[1],GAMES[parts[0]]):
        game,verb=GAMES[parts[0]],VERBS[parts[1]]
    elif parts[1] in GAMES and _verb(parts[0],GAMES[parts[1]]):
        game,verb=GAMES[parts[1]],VERBS[parts[0]]
    elif parts[0] in GAMES:
        return _role_command(GAMES[parts[0]],parts[1],parts[2:],owned)
    else:return Command('help')
    verb=MERGED.get(verb,verb)
    # 鸣潮 进度 is part of the picture of the game now.
    if verb=='progress' and game=='wuthering_waves':verb='summary'
    if retired_reply(verb,game):return Command('retired',game,retired=verb)
    if not accepts(verb,game):return Command('help')
    rest=parts[2:]
    if verb in DRAW_COMMANDS and verb != 'draw_decision':
        pool = None
        if rest and rest[0] in DRAW_POOLS:
            pool = DRAW_POOLS[rest.pop(0)]
        if not rest:
            return Command(verb, game, pool=pool)
        if verb != 'draw_pity' and len(rest)==1 and re.fullmatch(r'[1-9][0-9]{0,2}抽?',rest[0]):
            pulls = int(rest[0].removesuffix('抽'))
            if pulls <= 500:
                return Command(verb, game, pool=pool, pulls=pulls)
        return Command('help')
    page=1
    if rest and re.fullmatch(r'[0-9]+',rest[-1]):
        if verb not in PAGED_COMMANDS or not 1<=int(rest[-1])<=MAX_PAGE:return Command('help')
        page=int(rest.pop())
    if not rest:return Command(verb,game,page=page)
    if verb in ('roles','guide') and len(rest)==1 and 1<=len(rest[0])<=64 and rest[0].isprintable():
        return Command(verb,game,role_name=rest[0],page=page)
    return Command('help')


def _role_command(game, name, rest, owned):
    """鸣潮 今汐 [攻略] [页码]. Any other word after a game is not ours to answer."""
    verb='roles';page=1
    if rest and VERBS.get(rest[0])=='guide':verb,rest='guide',rest[1:]
    if rest and verb in PAGED_COMMANDS and re.fullmatch(r'[0-9]+',rest[0]) and 1<=int(rest[0])<=MAX_PAGE:page,rest=int(rest[0]),rest[1:]
    if rest or len(name)>64 or not name.isprintable():return Command('help')
    if not catalog_role(game,name) and not (owned is not None and owned(game,name)):return Command('help')
    return Command(verb,game,role_name=name,page=page)


HELP_WORDS = ('帮助','help','?')


def command_matched(content, command):
    """False when parse_command fell back to help for input it did not recognize.

    A wake-word message (for example AstrBot's "/" prefix) that is none of these
    commands belongs to another bot plugin, so it must not get our help reply."""
    if command.command!='help' or command.game is not None or command.page!=1:
        return True
    if not isinstance(content, str) or len(content)>512:
        return False
    return re.sub(r'<@!?\d+>', '', content).strip().lstrip('/').strip() in HELP_WORDS


LINK = re.compile(r'(?:https?://|www\.)[^\s<>]+', re.I)
# ASCII lookbehind: \w would also treat Chinese text as part of the name, so 官网example.com stayed a link.
DOMAIN = re.compile(r'(?<![A-Za-z0-9_@])(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s<>]*)?', re.I)


def mask_links(text):
    """Unapproved URLs and bare domains never reach QQ as links."""
    return DOMAIN.sub('[链接未启用]', LINK.sub('[链接未启用]', text))


def safe_text(text, *, urls_approved=False):
    # Always mask long numerical identifiers, including identifiers embedded in nicknames.
    text = re.sub(r'(?<!\d)\d{7,}(?!\d)', '***', str(text))
    if not urls_approved:
        text = mask_links(text)
    # Prevent platform mention tags / control characters copied from upstream data.
    text = re.sub(r'<@[^>]*>', '', text)
    return ''.join(c for c in text if c=='\n' or ord(c)>=32)[:1800]

"""Read only visible Star Rail Warp Records Statistics text, never a pull ledger.

The official tool shows all six tab names but only one set of details. The
caller obtains the selected label from the visible active tab, not tab order.
"""
import re
import unicodedata


POOL_LABELS = (
    '角色活动跃迁', '光锥活动跃迁', 'Fate[UBW]角色跃迁', 'Fate[UBW]光锥跃迁', '群星跃迁', '始发跃迁',
)
_EN_POOLS = (
    'Character Event Warp', 'Light Cone Event Warp', 'Fate[UBW] Character Warp',
    'Fate[UBW] Light Cone Warp', 'Stellar Warp', 'Departure Warp',
)
_MESSAGES = {
    'login': '请在星铁官方统计页登录并选择游戏角色',
    'mismatch': '统计页的角色 UID 不一致，请核对已选择的角色',
    'unsupported': '暂时无法核对官方统计页的角色或数据格式，请在官方页面查看',
}
_LOGIN = re.compile(r'(?<!退出)登录|验证码|请先绑定角色|未绑定角色|\b(?:log ?in|sign in|verification code)\b', re.I)
_UID = re.compile(r'UID\s*:?\s*([1-9][0-9]{8,9})', re.I)
_CAPITALIZED = r"[A-Z][a-zA-Z'’\-]{0,17}"
# Only the punctuation used by official item names. Digits are limited to a
# "LV.999" suffix, so counters, dates, links and identifiers never qualify.
_NAME = re.compile(
    r'[\u3400-\u9fff「][\u3400-\u9fff·•、,!?&★「」]{0,27}(?:LV\.[0-9]{1,4})?|'
    rf'(?=[A-Z].){_CAPITALIZED}[.,:!?]?'
    r'(?: (?:a|an|and|as|at|but|by|for|from|in|into|is|of|on|or|than|the|to|with|[&•]|LV\.[0-9]{1,4}|'
    rf'{_CAPITALIZED}[.,:!?]?)){{0,8}}'
)
_PRIVATE = re.compile(
    r'uid|nickname|username|auth|cookie|session|token|password|secret|private|credential|account|login|phone|email|'
    r'key\b|warp|record|loading|https?|www|密码|手机|账户|账号|验证|授权|链接|密钥|私密|隐私|'
    r'昵称|记录|跃迁|统计|获取|加载|失败|刷新|查看|点击|未知|重试|暂无|登录', re.I,
)
_COUNT = re.compile(r'(0|[1-9][0-9]?)\s*(?:次|抽|warps?)?', re.I)


class SummaryError(ValueError):
    """Fixed errors, with no source text or identity in logs or responses."""

    def __init__(self, reason='unsupported'):
        self.reason = reason
        super().__init__(_MESSAGES[reason])


def _identity(lines, expected_uid, empty):
    uids = set()
    for line in lines:
        if re.match(r'^uid(?:\b|[0-9])', line, re.I):
            match = _UID.fullmatch(line)
            if not match:
                raise SummaryError()
            uids.add(match[1])
    if not uids:
        # The login form is in a separate frame. Its parent still renders
        # all six tabs, the two empty states and a page number.
        raise SummaryError('login' if empty in lines else 'unsupported')
    if len(uids) != 1 or expected_uid and expected_uid not in uids:
        raise SummaryError('mismatch')
    return uids.pop()


def _name(value):
    return (len(value) <= 48 and _NAME.fullmatch(value) and not _PRIVATE.search(value)
            and value not in ('UP', 'NEW'))


def _details(lines, label, pity_label, empty, includes_footer):
    # The footer contains an unlabelled page number. It is never a warp count.
    if includes_footer and lines and re.fullmatch(r'[0-9]{1,4}', lines[-1]):
        lines = lines[:-1]
    if lines == [empty]:
        return {'label': label, 'pity': None, 'records': []}
    if empty in lines:
        raise SummaryError()

    # A completed interval can reach the guarantee. The ongoing one cannot.
    limit = 80 if '光锥' in label else 50 if label == '始发跃迁' else 90
    pity, records = None, []
    i = 0
    while i < len(lines):
        value = lines[i]
        i += 1
        if value in ('?', 'UP'):
            continue
        if value.startswith(pity_label):
            count = value[len(pity_label):].lstrip(': ')
            if not count and i < len(lines):
                count = lines[i]
                i += 1
            match = _COUNT.fullmatch(count)
            if pity is not None or not match or int(match[1]) >= limit:
                raise SummaryError()
            pity = int(match[1])
        elif _name(value) and i < len(lines):
            match = _COUNT.fullmatch(lines[i])
            if match and 1 <= int(match[1]) <= limit:
                records.append({'name': value, 'count': int(match[1])})
                i += 1
    if pity is None and not records:
        raise SummaryError()
    return {'label': label, 'pity': pity, 'records': records}


def parse_summary(text: str, expected_uid: str = '', pool_label: str = '', *, includes_footer=True) -> dict:
    """Parse one visible official tab, with only an explicitly labelled UID.

    An expected UID can reject a different role but never identifies an
    otherwise anonymous page. Without an active tab only the top summary is
    available. A missing count stays unknown, including on empty banners.
    """
    if (not isinstance(text, str) or not 0 < len(text) <= 65536 or
            not isinstance(expected_uid, str) or not isinstance(pool_label, str)):
        raise SummaryError()
    lines = [' '.join(line.split()) for line in unicodedata.normalize('NFKC', text).splitlines()
             if line.strip()]
    if len(lines) > 1024:
        raise SummaryError()
    if any(_LOGIN.search(line) for line in lines):
        raise SummaryError('login')

    if '跃迁记录统计' in lines:
        heading, recent, details = '跃迁记录统计', '最近获取5星汇总(最多15个)', '5星获取记录'
        tabs, pity, empty = POOL_LABELS, '已跃迁', '无5星获取记录'
        period = r'可查看最近(?:12|24)个月的获取记录'
    else:
        heading, recent = 'Warp Records Statistics', 'Recently Acquired 5-Stars (Max 15)'
        details = '5-Star Acquisition Records'
        tabs, pity, empty = _EN_POOLS, 'Warps Made', 'No 5-Star acquisition record'
        period = r'You can view acquisition records from the past (?:12|24) months\.'

    if any(lines.count(marker) != 1 for marker in (heading, recent, *tabs, details)):
        raise SummaryError()
    start, first, end = lines.index(recent), lines.index(tabs[0]), lines.index(details)
    if (not lines.index(heading) < start < first or tuple(lines[first:first + len(tabs)]) != tabs
            or first + len(tabs) > end or end + 1 >= len(lines) or not re.fullmatch(period, lines[end + 1])):
        raise SummaryError()
    uid = _identity(lines, expected_uid, empty)
    names = lines[start + 1:first]
    if empty in names and names != [empty]:
        raise SummaryError()
    # Some layouts use just the item artwork. Never infer names from nearby
    # dates, labels, the other tab's results or the order of the cards.
    recent_items = [{'name': name} for name in names if _name(name)]
    if len(recent_items) > 15:
        raise SummaryError()
    pools = []
    if pool_label:
        if pool_label not in tabs:
            raise SummaryError()
        label = POOL_LABELS[tabs.index(pool_label)]
        # A tab click can change the highlight before its old content disappears.
        if ('24' in lines[end + 1]) != label.startswith('Fate[UBW]'):
            raise SummaryError()
        visible = [line for line in lines[end + 2:] if not _UID.fullmatch(line)]
        pools.append(_details(visible, label, pity, empty, includes_footer))
    elif not recent_items:
        raise SummaryError()
    return {'uid': uid, 'pools': pools, 'recent': recent_items}

"""What the browser does for a sign-in from QQ: the page behind the link of 登录 鸣潮 and 登录 异环, and 登录网站.

Links, codes and everything that belongs to them stay in the memory of this process, so a restart voids them. They are
found by the digest of the secret, and a browser is known by the digest of its cookie. Phone numbers are remembered as
digests only, for the limits of SMS. None of it is stored, logged or put into an error text.
"""
import asyncio
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import math
import re
import secrets
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from game_assistant.auth.private_requests import private_requests
from game_assistant.auth.service import LoginError, ScopedLoginService
from game_assistant.identity.models import Principal
from game_assistant.identity.routes import set_session
from game_assistant.identity.service import IdentityError
from . import presentation as view
from .bindings import QqBindingError
from .commands import GAME_NAMES
from .models import QqIdentity
from .tips import SITE_QQ, tip, ways

LINK_SECONDS = 600
# As long as a session of LoginService: the browser that takes the link in the last moment can still finish.
SESSION_SECONDS = 600
# How long a link that is over is told apart from one that never existed.
GONE_SECONDS = 1800
MAX_LINKS, MAX_GONE = 200, 500
SMS_PHONE_SECONDS, SMS_PERSON_SECONDS, SMS_PER_PERSON = 60, 600, 5
CODE_SECONDS, MAX_CODES = 300, 500
# An approval in the last moment is still collected by the page.
COLLECT_SECONDS = 30
ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'  # without 0 O 1 I L
LINK_COOKIE, CODE_COOKIE = '__Host-ga_ticket', '__Host-ga_qq_login'


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def site_base(address):
    """The address of the site without a trailing slash, query or fragment."""
    parts = urlsplit(address)
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip('/'), '', ''))


# --- the page that signs in to one game

@dataclass(eq=False)
class _Link:
    identity: QqIdentity
    game: str
    message_id: str
    offered: float  # until when the message says it is good
    expires: float
    secret: str = field(repr=False)  # for the same message again
    protocol: Any = field(repr=False)
    browser: str = field(default='', repr=False)  # the digest of its cookie
    verified: tuple | None = field(default=None, repr=False)  # (session, credentials) that could not be saved yet
    new: bool = False  # an account was already made for this sign-in
    done: dict | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)


def _refused(message, status, code):
    return LoginError(message, status, code)


@contextmanager
def _asking():
    """A request to a community: out of the logs, and its errors in the terms of these routes."""
    with private_requests():
        try:
            yield
        except LoginError as error:
            if error.status == 410:
                raise _refused('登录会话过期了，请重新获取验证码', 410, 'session_expired') from None
            if error.status >= 500:
                raise _refused(error.message, 502, 'login_failed') from None
            raise


class GameLinks:
    """One link per person and game. The page behind it signs in to that game and shows nothing else."""
    def __init__(self, owner):
        self.owner = owner  # QqLoginService
        self._links, self._gone = {}, {}
        self._sms_phones, self._sms_people = {}, {}

    def clear(self):
        for kept in (self._links, self._gone, self._sms_phones, self._sms_people):
            kept.clear()

    def _clock(self):
        return self.owner.clock()

    def _prune(self):
        now = self._clock()
        for key, link in list(self._links.items()):
            if link.expires <= now and not link.lock.locked():
                del self._links[key]
                self._gone[key] = now + GONE_SECONDS
        self._gone = dict([(key, until) for key, until in self._gone.items() if until > now][-MAX_GONE:])

    def of(self, identity, game, message_id):
        """The link that this message has already got."""
        self._prune()
        return next((link for link in self._links.values() if (link.identity, link.game, link.message_id) == (identity, game, message_id) and link.offered > self._clock()), None)

    def issue(self, identity, game, message_id):
        self._prune()
        for key, link in list(self._links.items()):
            if (link.identity, link.game) == (identity, game):
                del self._links[key]
        while len(self._links) >= MAX_LINKS:
            del self._links[next(iter(self._links))]
        secret = secrets.token_urlsafe(32)
        # Long numbers are masked in some texts, and chat programs leave - and _ at the end out of a link.
        while re.search(r'\d{7}', secret) or not secret[-1].isalnum():
            secret = secrets.token_urlsafe(32)
        until = self._clock() + LINK_SECONDS
        link = self._links[digest(secret)] = _Link(identity, game, message_id, until, until, secret, self._login.protocol(game, clock=self._clock))
        return link

    @property
    def _login(self):
        return self.owner._accounts.login

    def _find(self, secret, cookie):
        self._prune()
        key = digest(secret)
        link = self._links.get(key)
        if link is None and key not in self._gone:
            raise _refused('这个链接无效。请回群里重新发登录指令，拿新的链接', 404, 'ticket_unknown')
        if link is None or link.expires <= self._clock():
            raise _refused('这个链接过期了。请回群里重新发登录指令，拿新的链接', 410, 'ticket_expired')
        if link.browser and not (cookie and secrets.compare_digest(link.browser, digest(cookie))):
            raise _refused('这个链接已经在另一个浏览器打开。请在那边继续，或回群里重新发登录指令', 409, 'ticket_taken')
        return link

    def _check(self, link):
        """After waiting: a newer link of the same person has replaced this one."""
        if self._links.get(digest(link.secret)) is not link:
            raise _refused('这个链接已经被新的链接替换。请打开机器人最后发的那个', 404, 'ticket_unknown')

    def _open(self, link):
        if link.done is not None:
            raise _refused('这个链接已经用过了。要再登录一次，请回群里重新发登录指令', 410, 'ticket_expired')

    def look(self, secret, cookie):
        link = self._find(secret, cookie)
        return {'game': link.game, 'expires_in': math.ceil(link.expires - self._clock()), 'done': link.done}

    async def start(self, secret, cookie):
        """(the session, the cookie of the browser that has the link from now on)."""
        link = self._find(secret, cookie)
        async with link.lock:
            # Another browser may have been first.
            link = self._find(secret, cookie)
            self._open(link)
            with _asking():
                session = await link.protocol.start(link.game)
            self._check(link)
            link.verified = None
            if not link.browser:
                # A browser with two links, one per game, keeps one cookie for both.
                if not cookie or not any(other.browser == digest(cookie) for other in self._links.values()):
                    cookie = secrets.token_urlsafe(32)
                link.browser = digest(cookie)
                link.expires = max(link.expires, self._clock() + SESSION_SECONDS)
            left = math.ceil(link.expires - self._clock())
            return {'session_id': session['session_id'], 'expires_in': min(session['expires_in'], left), 'captcha_id': session['captcha_id']}, cookie

    async def sms(self, secret, cookie, session, mobile, captcha):
        link = self._find(secret, cookie)
        async with link.lock:
            link = self._find(secret, cookie)
            self._open(link)
            with _asking():
                sent = await link.protocol.sms(link.game, session, mobile, captcha, reserve=lambda: self._reserve(link.identity, mobile))
            return {'ok': True, 'retry_after': sent['retry_after']}

    def _reserve(self, identity, mobile):
        """The limits of SMS over all links; counted before the request, which may deliver even when it fails."""
        now, phone, person = self._clock(), digest(mobile), digest(f'{identity.app_id}\n{identity.sender_openid}')
        self._sms_phones = {key: at for key, at in self._sms_phones.items() if now - at < SMS_PHONE_SECONDS}
        self._sms_people = {key: kept for key, times in self._sms_people.items() if (kept := [at for at in times if now - at < SMS_PERSON_SECONDS])}
        times = self._sms_people.get(person, [])
        wait = max(self._sms_phones.get(phone, now - SMS_PHONE_SECONDS) + SMS_PHONE_SECONDS - now,
                   times[0] + SMS_PERSON_SECONDS - now if len(times) >= SMS_PER_PERSON else 0)
        if wait > 0:
            seconds = math.ceil(wait)
            raise LoginError(f"验证码要得太频繁，请 {f'{math.ceil(seconds / 60)} 分钟' if seconds > 60 else f'{seconds} 秒'}后再试", 429, 'rate_limited', seconds)
        self._sms_phones[phone] = now
        self._sms_people[person] = [*times, now]

    async def login(self, secret, cookie, session, mobile, code):
        from .login import NotKept
        link = self._find(secret, cookie)
        async with link.lock:
            link = self._find(secret, cookie)
            if link.done is None:
                provider = ScopedLoginService.aliases[link.game]
                if link.verified is None or link.verified[0] != session:
                    with _asking():
                        credentials = await self._login.verify(link.protocol, provider, session, mobile, code)
                    self._check(link)
                    link.verified = session, credentials
                try:
                    _, _, link.new = self.owner.keep(link.identity, provider, link.verified[1], link.new)
                except NotKept as error:
                    link.new = error.new
                    raise _not_kept(error) from None
                link.done = {'name': link.verified[1].get('nickname') or '没有名字的角色', 'new': link.new}
                link.verified = link.protocol = None
            return {'ok': True, 'game': link.game, **link.done}


def _not_kept(error):
    if error.code == 'disabled':
        return _refused('这个 QQ 绑定的网站账号被停用了，没有登录。请联系管理员', 400, 'account_disabled')
    if error.code == 'full':
        return _refused('自动建的账号满了，没有登录。请联系管理员', 400, 'account_full')
    if error.code == 'private':
        return _refused('这个 QQ 在私聊里已经解除绑定，没有登录。请在群里重新发登录指令', 400, 'account_unlinked')
    said = '游戏登录成功，账号也建好并绑定了，但登录信息没有保存' if error.new else '游戏登录成功，但登录信息没有保存，网站账号没有变'
    return _refused(said + '。请再点一次登录，不用重新获取验证码', 502, 'not_saved')


@dataclass(frozen=True)
class LoginLink:
    address: str = field(repr=False)
    text: str = field(repr=False)
    instructions: dict


def login_link(game, address, until, new, scene):
    """Keep the ticket out of the card, including its text, render snapshot and cache key."""
    name, until = GAME_NAMES[game], datetime.fromtimestamp(until, view.BEIJING)
    title = f'登录{name}'
    expires = f'{until:%H:%M} 前有效'
    verify = ('先过人机验证，再' if game == 'wuthering_waves' else '') + '填手机号和短信验证码'
    back = '回到群里 @ 机器人' if scene == 'group' else '回到这里'
    footer = '登录后会自动建好账号，并绑定这个 QQ。已经有网站账号的先别登录，发「网站」登录后用绑定码绑定。' if new else ''
    text = '\n'.join((
        title, f'1. 打开链接，{expires}', address, f'2. {verify}',
        f'3. 登录好以后，{back}，发「{name}」或「我的」',
        '只给发起人用。不要打开别人的链接，登录了会把你的资料登录到对方名下。',
        *((footer,) if new else ())))
    card = tip(game, title, f'仅限发起人使用，{expires}。用别人的链接登录，会把你的游戏资料绑定到对方名下。',
               steps=('打开图片下方的链接', verify, f'登录后{back}，发 `{name}` 或 `我的`'),
               footer='已有网站账号？先发 `网站`，登录后用绑定码绑定 QQ。没有账号的话，登录游戏后会自动建好账号并绑定这个 QQ。' if new else '')
    return LoginLink(address, text, card)


# --- signing in to the website with a code sent in QQ

@dataclass(eq=False)
class _Code:
    key: str = field(repr=False)
    browser: str = field(repr=False)
    expires: float
    identity: QqIdentity | None = None  # who approved it, and for which account
    principal: Principal | None = None


class SiteCodes:
    """A browser shows a code, the bot approves it for the account of who sends it, that browser is signed in."""
    def __init__(self, owner):
        self.owner = owner  # QqLoginService
        self._codes, self._browsers = {}, {}

    def clear(self):
        self._codes.clear()
        self._browsers.clear()

    def _drop(self, record):
        self._codes.pop(record.key, None)
        self._browsers.pop(record.browser, None)

    def _prune(self):
        now = self.owner.clock()
        for record in list(self._codes.values()):
            if record.expires <= now:
                self._drop(record)

    def begin(self, source, cookie):
        """(the code, the cookie of the browser that shows it)."""
        self.owner.identity.limit_qq_login(source)
        self._prune()
        if cookie and (previous := self._browsers.get(digest(cookie))) is not None:
            self._drop(previous)
        while len(self._codes) >= MAX_CODES:
            self._drop(next(iter(self._codes.values())))
        code = None
        while code is None or digest(code) in self._codes:
            code = ''.join(secrets.choice(ALPHABET) for _ in range(6))
        cookie = secrets.token_urlsafe(32)
        record = _Code(digest(code), digest(cookie), self.owner.clock() + CODE_SECONDS)
        self._codes[record.key] = self._browsers[record.browser] = record
        return code, cookie

    def check(self, cookie, old_token):
        """A state for the page, or its new session."""
        self._prune()
        record = self._browsers.get(digest(cookie)) if cookie else None
        if record is None:
            return {'state': 'expired'}
        if record.principal is None:
            return {'state': 'waiting', 'expires_in': math.ceil(record.expires - self.owner.clock())}
        # The account may have been unlinked, disabled or made an administrator since.
        try:
            principal = self.owner.bindings.resolve_qq_identity(record.identity)
            if principal.user_id != record.principal.user_id:
                raise QqBindingError('qq_link_required', 403)
            session = self.owner.identity.start_session(principal.user_id, old_token)
        except (QqBindingError, IdentityError):
            self._drop(record)
            return {'state': 'expired'}
        # Used up. The code itself stays known until it expires, for the same person sending it again.
        del self._browsers[record.browser]
        return session

    def approve(self, identity, code):
        """The notice for 登录网站 with or without a code."""
        owner = self.owner
        state = owner.bindings.link_state(identity)
        if state == 'disabled':
            return disabled()
        if state == 'none':
            return account_first(owner.offers(identity, new=True))
        principal = owner.bindings.resolve_qq_identity(identity)
        if principal.is_admin:
            return password_only()
        if code is None:
            return how()
        self._prune()
        record = self._codes.get(digest(code))
        if record is not None and record.identity == identity and record.principal == principal:
            return approved()
        try:
            owner.bindings.charge_login(identity, 'site-login')
        except QqBindingError as error:
            if error.code != 'qq_rate_limited':
                raise
            return too_many_codes()
        if record is None or record.principal is not None:
            return wrong_code()
        record.identity, record.principal = identity, principal
        record.expires = max(record.expires, owner.clock() + COLLECT_SECONDS)
        return approved()

    def leave(self, identity):
        """The notice for 退出网站."""
        state = self.owner.bindings.link_state(identity)
        if state == 'disabled':
            return disabled()
        if state == 'none':
            return account_first(self.owner.offers(identity, new=True))
        principal = self.owner.bindings.resolve_qq_identity(identity)
        self._prune()
        waiting = 0
        for record in list(self._codes.values()):
            if record.principal is not None and record.principal.user_id == principal.user_id:
                waiting += record.browser in self._browsers
                self._drop(record)
        return left(self.owner.identity.end_sessions(principal) + waiting)


# --- the notices

OTHERS_CODE = '不要发别人给你的短码，发了对方就能用你的账号。'


def disabled():
    return tip(None, '这个账号被停用了', '这个 QQ 绑定的网站账号不能用，也不会另建新账号', look='expired', steps=('请管理员恢复账号', '恢复以后再发一次刚才的指令'))


def how():
    return tip(None, '用 QQ 登录网站', '不用密码，登录的是这个 QQ 绑定的账号', look='role',
               steps=(f'{SITE_QQ}“用 QQ 登录”', '网页上会出现 6 位短码，5 分钟内有效', '回来发 `登录网站 短码`'), footer=OTHERS_CODE)


def approved():
    return tip(None, '已登录网站', '已在一个浏览器登录你的网站账号', look='role', steps=('回到刚才的网页，等几秒就会进去', '不是你操作的，马上发 `退出网站`'), footer=OTHERS_CODE)


def wrong_code():
    return tip(None, '短码不能用', '写错了、过期了或已经用过。短码 5 分钟内有效，只能用一次', look='expired',
               steps=('在网页的登录框里拿新的短码', '回来发 `登录网站 短码`'))


def too_many_codes():
    return tip(None, '试的次数太多', '10 分钟内最多试 5 次短码', look='expired', steps=('等 10 分钟，在网页上拿新的短码', '回来发 `登录网站 短码`'))


def password_only():
    return tip(None, '管理员要用密码登录', '管理员账号能改全站的设置，不能用短码登录', look='expired', steps=('在网页的登录框输入用户名和密码',))


def account_first(here):
    if here:
        return tip(None, '还没有网站账号', '先登录一款游戏，会自动建好账号并绑定这个 QQ', steps=(*ways(here), '登录好以后，再发 `登录网站`'))
    return tip(None, '这个 QQ 还没有绑定', '绑定了网站账号，才能用 QQ 登录或退出网站', steps=('发 `登录`，看怎么开始',))


def left(count):
    if not count:
        return tip(None, '网站没有登录着', '你的账号没有在任何浏览器登录', lines=(('登录网站', '用 QQ 登录'),))
    return tip(None, '已退出网站', f'结束了 {count} 个浏览器的登录', lines=(('登录网站', '再用 QQ 登录'),), footer='QQ 的绑定和游戏授权没有变。' + OTHERS_CODE)


# --- the routes

class LinkBody(BaseModel):
    model_config = ConfigDict(extra='forbid')
    ticket: str = Field(min_length=1, max_length=128)


class SmsBody(LinkBody):
    session_id: str = Field(min_length=1, max_length=128)
    mobile: str = Field(max_length=32)
    captcha: dict | None = None


class LoginBody(LinkBody):
    session_id: str = Field(min_length=1, max_length=128)
    mobile: str = Field(max_length=32)
    code: str = Field(max_length=32)


def install_web_login_routes(app, login):
    """``login`` is the QqLoginService. Handlers are coroutines: links and codes are only touched on the event loop."""
    from game_assistant.cloud_app import allow_cloud_route, source_ip
    links, codes, router = login.links, login.codes, APIRouter()

    def keep_cookie(response, name, value, seconds):
        response.set_cookie(name, value, max_age=seconds, secure=True, httponly=True, samesite='strict', path='/')

    async def look(body: LinkBody, request: Request):
        return links.look(body.ticket, request.cookies.get(LINK_COOKIE))

    async def start(body: LinkBody, request: Request, response: Response):
        session, cookie = await links.start(body.ticket, request.cookies.get(LINK_COOKIE))
        keep_cookie(response, LINK_COOKIE, cookie, LINK_SECONDS + SESSION_SECONDS)
        return session

    async def sms(body: SmsBody, request: Request):
        return await links.sms(body.ticket, request.cookies.get(LINK_COOKIE), body.session_id, body.mobile, body.captcha)

    async def sign_in(body: LoginBody, request: Request):
        return await links.login(body.ticket, request.cookies.get(LINK_COOKIE), body.session_id, body.mobile, body.code)

    async def begin(request: Request, response: Response):
        code, cookie = codes.begin(source_ip(request), request.cookies.get(CODE_COOKIE))
        keep_cookie(response, CODE_COOKIE, cookie, CODE_SECONDS + COLLECT_SECONDS)
        return {'code': code, 'expires_in': CODE_SECONDS}

    async def check(request: Request, response: Response):
        found = codes.check(request.cookies.get(CODE_COOKIE), request.cookies.get('__Host-ga_session'))
        if isinstance(found, dict):
            return found
        response.delete_cookie(CODE_COOKIE, secure=True, httponly=True, samesite='strict', path='/')
        return {'state': 'signed_in', **set_session(request, response, found)}

    routes = {'/api/identity/qq-login': begin, '/api/identity/qq-login/check': check}
    if login.replies.query_service is not None:
        routes.update({'/api/qq/login/open': look, '/api/qq/login/sessions': start, '/api/qq/login/sms': sms, '/api/qq/login/login': sign_in})
    for path, handler in routes.items():
        router.add_api_route(path, handler, methods=['POST'])
        allow_cloud_route(app, path, ['POST'], access='preauth')
    app.include_router(router)

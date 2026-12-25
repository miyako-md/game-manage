"""登录: a QR code for 终末地 in the group, the account and link of who has none, and what to do for the rest.

The scan identity, the content of the code, the exchange code and the passport token stay in the memory of this
process; they are never stored, logged or put into a text. Nothing is written before the passport and its
character are verified. Creating the account is safe between processes, a pending sign-in belongs to one.
"""
import asyncio
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
import logging
import sqlite3
import time

from game_assistant.auth.private_requests import private_requests
from game_assistant.auth.providers import AuthError, NoGameRole
from game_assistant.identity.models import Principal
from . import presentation as view
from .bindings import QqBindingError
from .commands import GAME_NAMES
from .tips import SCAN, SITE, tip, unavailable

logger = logging.getLogger(__name__)

SCAN_SECONDS = 180
# A scan confirmed in the last moment still counts, and a verified passport may be tried again without a new scan.
GRACE_SECONDS = 120
# How long 完成 repeats the result.
RESULT_SECONDS = 300
# The bot waits for its render budget and ten seconds more; the picture is drawn after this.
WORK_SECONDS = 7.5
MAX_PEOPLE = 200
CHANNELS = {'official': '官服', 'bilibili': 'B 服'}


@dataclass
class _Pending:
    message_id: str
    channel: str | None
    expires: float
    scan_id: str = field(repr=False)
    url: str = field(repr=False)
    token: str = field(default='', repr=False)
    new: bool = False  # an account was already made for this sign-in


@dataclass
class _Done:
    principal: Principal
    saved: dict
    name: str
    channel: str
    new: bool
    at: float
    skland: str = 'connecting'  # connected, failed
    child: dict | None = None
    task: asyncio.Task | None = None


class _Person:
    def __init__(self):
        self.lock, self.users, self.pending, self.done = asyncio.Lock(), 0, None, None


class QqLoginService:
    def __init__(self, bindings, identity, replies, *, limit, groups=None, clock=time.time):
        self.bindings, self.identity, self.replies = bindings, identity, replies
        self.limit, self.groups, self.clock = limit, groups, clock
        self._people, self._tasks = {}, set()

    async def aclose(self):
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*tuple(self._tasks), return_exceptions=True)
        self._people.clear()

    def offers(self, identity, new=False):
        """Whether 登录 终末地 works in this conversation, for somebody without an account when ``new``."""
        if identity.scene != 'group' or self.replies.query_service is None or self.replies.render_queue is None or new and not self.limit:
            return False
        if self.groups is None:
            return True
        settings = self.groups.read(identity.app_id, identity.group_openid)
        return settings.image_preference and 'endfield' in settings.allowed_games

    async def answer(self, identity, command, message_id, *, image_requested=False, budget_seconds=0):
        """The reply to 登录, 完成 or a phone number, in the shape of ``QqQueryService.query_reply``."""
        deadline = asyncio.get_running_loop().time() + WORK_SECONDS
        options = dict(image_requested=image_requested, budget_seconds=budget_seconds)
        pending = None
        if command.command == 'phone':
            card = phone(self.offers(identity), identity.scene)
        elif command.command == 'login' and command.game != 'endfield':
            card = self._elsewhere(identity, command.game)
        elif self.replies.query_service is None:
            card = unavailable('endfield', '暂时不能登录', '网站的账号服务没有开启')
        else:
            with self._person(identity) as person:
                async with person.lock:
                    if command.command == 'login':
                        draws = image_requested and budget_seconds > 0 and self.replies.render_queue is not None
                        card, pending = await self._start(identity, person, command.channel, message_id, draws, deadline)
                    else:
                        card = await self._finish(identity, person, deadline)
                if pending is not None:
                    reply = await self.replies.notice_reply(identity, card, '登录 终末地', **options)
                    # The text is only read when the picture does not arrive, and steps without the code help nobody.
                    text = self.replies._reply(no_code(), 1, None)['text']
                    if 'image' not in reply and person.pending is pending:
                        person.pending = None
                    return {**reply, 'text': text} if 'image' in reply else {'text': text}
        return await self.replies.notice_reply(identity, card, '完成' if command.command == 'login_done' else '登录', **options)

    @contextmanager
    def _person(self, identity):
        now = self.clock()
        for key, person in list(self._people.items()):
            if person.pending is not None and now >= person.pending.expires + GRACE_SECONDS and not person.users:
                person.pending = None
            if person.done is not None and now >= person.done.at + RESULT_SECONDS and not person.users:
                person.done = None
            if person.users or key == identity:
                continue
            if person.pending is None and person.done is None or len(self._people) >= MAX_PEOPLE:
                del self._people[key]
        person = self._people.setdefault(identity, _Person())
        person.users += 1
        try:
            yield person
        finally:
            person.users -= 1

    @property
    def _accounts(self):
        return self.replies.query_service.accounts

    def _elsewhere(self, identity, game):
        state = self.bindings.link_state(identity)
        if state == 'disabled':
            return disabled()
        return choices(state, self.offers(identity, new=state == 'none'), self.replies._sends_address) if game is None else website(game, state == 'linked')

    async def _start(self, identity, person, channel, message_id, draws, deadline):
        """(notice, the sign-in its code belongs to). Every refusal comes before a code is asked for."""
        if identity.scene != 'group':
            return group_only(), None
        state = self.bindings.link_state(identity)
        if state == 'disabled':
            return disabled(), None
        if state == 'none' and self.bindings.automatic_accounts() >= self.limit:
            return full(self.limit), None
        if not draws:
            return no_code(), None
        now, pending = self.clock(), person.pending
        # The same message again gets the same code.
        if pending is None or pending.message_id != message_id or now >= pending.expires:
            try:
                self.bindings.charge_login(identity)
            except QqBindingError as error:
                if error.code != 'qq_rate_limited':
                    raise
                return too_many(), None
            try:
                async with asyncio.timeout_at(deadline):
                    scan_id, url = await self._accounts.login.providers['hypergryph'].scan_start()
            except (AuthError, TimeoutError):
                return trouble('登录 终末地'), None
            pending = person.pending = _Pending(message_id, channel, now + SCAN_SECONDS, scan_id, url)
        return code(pending, state == 'none'), pending

    async def _finish(self, identity, person, deadline):
        now, pending = self.clock(), person.pending
        if pending is None:
            if person.done is not None and now < person.done.at + RESULT_SECONDS:
                return self._result(person.done)
            return nothing()
        provider = self._accounts.login.providers['hypergryph']
        try:
            async with asyncio.timeout_at(deadline):
                if not pending.token:
                    state, exchange = ('expired', '') if now >= pending.expires + GRACE_SECONDS else await provider.scan_state(pending.scan_id)
                    if state == 'expired' or state != 'confirmed' and now >= pending.expires:
                        person.pending = None
                        return expired()
                    if state != 'confirmed':
                        return unfinished(pending, state, now)
                    pending.token = await provider.scan_token(exchange)
                    pending.expires = max(pending.expires, now + SCAN_SECONDS)
                credentials = await provider.passport(pending.token, (pending.channel,) if pending.channel else tuple(CHANNELS))
        except NoGameRole:
            person.pending = None
            return no_character(pending.channel)
        except AuthError as error:
            if error.code != 401:
                return trouble('完成')
            person.pending = None
            return expired()
        except TimeoutError:
            return trouble('完成')
        # From here to the saved passport nothing is awaited: no other message comes in between.
        try:
            principal, new = self.bindings.linked_or_new(identity, self.identity.unusable_password(), limit=self.limit)
        except QqBindingError as error:
            person.pending = None
            if error.code == 'qq_link_owner_unavailable':
                return disabled()
            if error.code == 'qq_register_full':
                return full(self.limit)
            raise
        except sqlite3.Error as error:
            logger.warning('QQ sign-in without an account (%s)', type(error).__name__)
            return trouble('完成')
        pending.new = new = new or pending.new
        try:
            saved = self._accounts.login.save_passport(principal, credentials)
        except Exception as error:
            logger.warning('QQ sign-in not saved (%s)', type(error).__name__)
            return not_saved(new)
        previous, person.pending = person.done, None
        done = person.done = _Done(principal, saved, credentials.get('nickname') or '没有名字的角色', credentials['channel'], new, self.clock())
        self._collect(principal, saved)
        if previous is not None and previous.task is not None and not previous.task.done():
            # It would connect with the passport that has just been replaced.
            previous.task.cancel()
            await asyncio.wait({previous.task})
        with private_requests():
            task = done.task = asyncio.create_task(self._connect(done))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        await asyncio.wait({task}, timeout=max(0, deadline - asyncio.get_running_loop().time()))
        return self._result(done)

    async def _connect(self, done):
        """森空岛 with the passport. It may outlast the reply; 完成 then tells how it went."""
        try:
            done.child = await self._accounts.login.connect_skland_passport(done.principal, done.saved['account_id'], done.saved['role_id'])
            done.skland = 'connected'
        except Exception as error:
            done.skland = 'failed'
            logger.warning('QQ sign-in without 森空岛 (%s)', type(error).__name__)
            return
        self._collect(done.principal, done.child)

    def _collect(self, principal, saved):
        """Ask for the first reading now instead of at the next round of the scheduler."""
        query = self.replies.query_service
        try:
            scope = query.accounts.require_scope(principal, saved['account_id'], saved['role_id'])
            for capability in query.capabilities(scope):
                query.request_refresh(scope, capability)
        except Exception as error:
            logger.info('QQ sign-in waits for the scheduler (%s)', type(error).__name__)

    def _result(self, done):
        query, ready = self.replies.query_service, False
        try:
            saved = done.child or done.saved
            ready = query.read(query.accounts.require_scope(done.principal, saved['account_id'], saved['role_id']), 'account').payload is not None
        except Exception as error:
            logger.info('QQ sign-in without a reading (%s)', type(error).__name__)
        return success(done.name, done.channel, done.skland, new=done.new, ready=ready)


def matrix(text):
    """The modules of the QR code of a text, as ``tips`` takes them."""
    import qrcode
    drawn = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    drawn.add_data(text)
    drawn.make(fit=True)
    return [''.join('01'[bool(cell)] for cell in row) for row in drawn.get_matrix()]


# --- the notices

NO_PHONE = '不要在群里发手机号和验证码。'


def choices(state, scan, address):
    """登录 or 注册 without a game."""
    reason = ('这个 QQ 已经绑定，登录后数据会加进你的账号' if state == 'linked' else '没有账号会自动建好，并绑定这个 QQ' if scan else '没有网站账号的，先向管理员要邀请')
    others = '鸣潮和异环' if scan else '三款游戏都'
    return tip(None, '登录游戏', reason, lines=(*((('登录 终末地', '用森空岛扫码，不用打开网站'),) if scan else ()), ('网站', f'{others}在网站的账号页登录'), ('账号', '看已经登录了哪些')),
               footer=NO_PHONE if address else f'{others}要打开网站，在账号页登录。{NO_PHONE}')


def website(game, bound):
    name = GAME_NAMES[game]
    steps = (SITE, f'在账号页登录{name}', f'回来发 `{name}`') if bound else \
        (f'{SITE}。没有账号先向管理员要邀请', f'在账号页登录{name}，再生成绑定码', '回来发 `绑定 绑定码`')
    return tip(game, f'{name}要在网站登录', '还不能在群里登录', look='role', steps=steps, footer=NO_PHONE)


def code(pending, new):
    until = datetime.fromtimestamp(pending.expires, view.BEIJING)
    return tip('endfield', '用森空岛扫码', f'只给发起人用，{until:%H:%M} 前有效', look='role', qr=matrix(pending.url),
               steps=('打开森空岛 App，用扫一扫扫上面的码。在同一部手机上看图的，可以试试先保存图片，再从扫一扫里选相册', '在手机上确认登录', '回到群里 @ 机器人，发 `完成`'),
               footer=('登录后会自动建好账号，并绑定这个 QQ。已经有网站账号的，先别扫，发 `网站` 登录后用绑定码绑定。' if new else '') + '请不要扫别人的码，扫了会把你的游戏资料登录到对方名下。')


def success(name, channel, skland, *, new, ready):
    status, warn = {'connected': ('已连接', False), 'connecting': ('正在连接', False), 'failed': ('没连上', True)}[skland]
    footer = ('已自动建好账号，并绑定这个 QQ。只在这个群里有效。' if new else '') + ('森空岛没连上的，过一会儿再发 `登录 终末地`。' if warn else '') + \
        ('' if ready else '数据正在读取，过一两分钟再查。') + '群里查到的内容，群成员都能看到。'
    return tip('endfield', '登录好了', f'{name}，{CHANNELS[channel]}', look='role',
               rows=(('鹰角通行证', '寻访记录', '已登录', False), ('森空岛', '理智、干员、探索、挑战、帝江号、奖章', status, warn)),
               lines=(('终末地', '理智、挑战、寻访'), ('我的', '几款游戏一起看'), ('账号', '授权是不是正常')), footer=footer)


def unfinished(pending, state, now):
    left = max(1, int(pending.expires - now))
    left = f'{left // 60} 分钟' if left >= 60 else f'{left} 秒'
    done = '再 @ 机器人，发 `完成`'
    if state == 'waiting':
        return tip('endfield', '还没有扫码', f'二维码还有 {left}有效', look='role', steps=('打开森空岛 App，用扫一扫扫刚才的码', '在手机上确认登录', done), footer='刚才的码找不到了，就再发 `登录 终末地`。')
    return tip('endfield', '还没有在手机上确认', f'二维码还有 {left}有效', look='role', steps=('在森空岛 App 里点确认登录', done), footer='手机上没有确认按钮的，再发 `登录 终末地`，重新扫码。')


def expired():
    return tip('endfield', '二维码过期了', '这次没有登录，什么都没有改', look='expired', steps=('发 `登录 终末地`，拿新的二维码', '扫码并确认以后，发 `完成`'))


def nothing():
    return tip('endfield', '没有正在进行的登录', '二维码要自己发起，别人发起的不算', look='role', steps=('发 `登录 终末地`，拿二维码', '扫码并确认以后，发 `完成`'))


def no_character(channel):
    place = {'official': '官服', 'bilibili': ' B 服'}.get(channel, '')
    return tip('endfield', '没有终末地角色', f'这个通行证里没有终末地{place}角色，没有登录', look='role',
               steps=('在森空岛换成有终末地角色的账号，或先进游戏建好角色', '再发 `登录 终末地`') if channel is None else
                     ('没有指定渠道的，发 `登录 终末地`，官服和 B 服都会找', '也可以在森空岛换成有这个角色的账号，再重新扫码'))


def trouble(command):
    return tip('endfield', '登录服务暂时连不上', '这次什么都没有改', look='expired', steps=(f'过一会儿再发 `{command}`', *(('还是不行，就发 `登录 终末地`，重新扫码',) if command == '完成' else ())))


def not_saved(new):
    return tip('endfield', '登录没有保存', '账号已经建好并绑定，但游戏授权没有保存' if new else '网站账号没有变，游戏授权没有保存', look='expired',
               steps=('过一会儿再发 `完成`，不用重新扫码', '提示过期的，发 `登录 终末地`，' + ('用的还是这个账号' if new else '重新扫码')))


def full(limit):
    return tip('endfield', '自动建的账号满了' if limit else '没有开放自动建账号', '新的 QQ 暂时不能自动建账号', look='expired',
               steps=('请管理员增加名额' if limit else '向管理员要邀请，在网站注册', '已经有网站账号的，发 `网站` 登录，在账号页生成绑定码，再回来发 `绑定 绑定码`'))


def disabled():
    return tip(None, '这个账号被停用了', '这个 QQ 绑定的网站账号不能用，也不会另建新账号', look='expired', steps=('请管理员恢复账号', '恢复以后再发 `登录 终末地`'))


def too_many():
    return tip('endfield', '登录请求太多', '10 分钟内最多要 5 次二维码', look='expired', steps=('刚才的二维码没有过期的，扫码确认后发 `完成`', '等 10 分钟，再发 `登录 终末地`'))


def no_code():
    return tip('endfield', '二维码没有发出来', '这个群没有开图片，或者图片暂时发不出来', look='expired',
               steps=('过一会儿再发 `登录 终末地`', '还是没有图片的，请管理员检查这个群的图片设置', f'有网站账号的，也可以{SITE}后在账号页登录终末地'))


def group_only():
    return tip('endfield', '要在群里登录', '私聊里不能扫码登录终末地', look='role', steps=('回到群里 @ 机器人，发 `登录 终末地`', f'也可以{SITE}后在账号页登录终末地'))


def phone(scan, scene):
    group = scene == 'group'
    ways = (f'终末地{SCAN}登录', '鸣潮和异环在网站的账号页登录') if scan else ('三款游戏都在网站的账号页登录',)
    return tip(None, '不要在群里发手机号' if group else '不要发手机号', '群里的人都能看到，机器人也不会用它登录' if group else '机器人不收手机号和验证码', steps=('先撤回那条消息', *ways))

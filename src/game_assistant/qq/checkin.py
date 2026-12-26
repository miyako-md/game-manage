"""Owner-only QQ check-ins. The cloud service owns platform writes and durable deduplication."""
import asyncio
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
import json
from time import monotonic

from .bindings import QqBindingError
from .cards import card_to_text
from .commands import GAME_NAMES, safe_text
from .tips import tip

KINDS = {'game': '游戏', 'community': '社区'}
STATUS = {'signed': '本次签到成功', 'already': '已签', 'unsigned': '未签', 'verify': '需本人验证',
          'expired': '授权过期', 'unavailable': '暂不可用', 'retryable': '稍后重试', 'unknown': '待确认'}
RUN_SECONDS = 5
CONFIRM_SECONDS = 120
PAGE_SIZE = 10
KURO_HINT = '鸣潮社区仅支持查询，请到库街区手动领取。'


@dataclass(frozen=True)
class Pending:
    expires: float
    allowed: tuple[str, ...]
    settings_hash: bytes
    changes: dict
    games: tuple[str, ...]


def summary(items):
    counts = Counter(x['status'] if x['status'] in STATUS else 'unknown' for x in items)
    return ' · '.join(label + (f'×{counts[key]}' if counts[key] > 1 else '')
                      for key, label in STATUS.items() if counts[key])


def overview_labels(service, principal):
    """Short, game-level labels shared by the picture and text of 我的."""
    if service is None:
        return {}
    data = service.history(principal, days=1)
    labels = {}
    for game in GAME_NAMES:
        rows = [x for x in data['items'] if x['game'] == game and x['day'] == data['today']]
        if rows:
            ok = sum(x['status'] in ('signed', 'already') for x in rows)
            labels[game] = f'今日签到 {ok}/{len(rows)}' + (' · 详见签到状态' if ok < len(rows) else '')
    return labels


def result_rows(items, *, show_day, show_rewards):
    rows = []
    for day in sorted({x['day'] for x in items}, reverse=True):
        for game, name in GAME_NAMES.items():
            for kind, label in KINDS.items():
                matches = [x for x in items if (x['day'], x['game'], x['kind']) == (day, game, kind)]
                if not matches:
                    continue
                text = summary(matches)
                if show_rewards:
                    rewards = [safe_text(r).replace('\n', ' ') for x in matches if x['status'] == 'signed'
                               for r in x['rewards'] if isinstance(r, str) and '[' not in r and ']' not in r]
                    if rewards:
                        text += ' · ' + '、'.join(rewards)
                rows.append(((day + ' ' if show_day else '') + name + ' ' + label, text))
    return rows


def results(title, items, *, history=False, page=1, private=False):
    rows = result_rows(items, show_day=history, show_rewards=private and not history)
    pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
    if page > pages:
        return tip(None, title, f'共 {pages} 页，请重新选择页码。')
    reason = '暂无签到记录，不代表漏签。' if not rows else '只统计已返回的结果，待确认不算漏签。'
    if history:
        reason = f'最近 30 天 · 第 {page}/{pages} 页。' + reason
    return tip(None, title, reason, lines=rows[(page-1)*PAGE_SIZE:page*PAGE_SIZE],
               footer=f'下一页发「签到记录 {page+1}」' if page < pages else '')


def manual_receipt(items, games, kind, private):
    kuro = 'wuthering_waves' in games and kind != 'game' and (
        len(games) == 1 or any(x['game'] == 'wuthering_waves' and x['kind'] == 'community' for x in items))
    if not items:
        if kuro and kind == 'community':
            return tip(None, '鸣潮社区签到', KURO_HINT)
        return tip(None, '本次没有可执行的签到项目', '项目可能尚未开放，请到网站账号页核对授权和账号、角色排除设置。',
                   footer=KURO_HINT if kuro else '')
    footer = KURO_HINT if kuro else ''
    if not footer and all(x['status'] == 'unavailable' for x in items):
        footer = '请在网站账号页核对项目开放情况和游戏授权。'
    return tip(None, '本次签到', '日期为平台签到日，刷新前可能仍是前一天。',
               lines=result_rows(items, show_day=True, show_rewards=private), footer=footer)


def selected(prefs, games):
    return [(GAME_NAMES[g], '、'.join(label for k, label in KINDS.items() if prefs[g][k]) or '未选择')
            for g in games]


def settings_card(settings, games):
    state = '开启' if settings['enabled'] else '关闭'
    slot = {'morning': '早上', 'night': '凌晨', 'noon': '中午', 'evening': '晚上'}[settings['slot']]
    notify = {'daily': '每日汇总', 'errors': '仅异常', 'silent': '静默'}[settings['notify']]
    return tip(None, '自动签到已' + state, f'{slot} · {notify}。总开关关闭时只保存偏好。',
               lines=selected(settings['games'], games), footer='排除账号或角色、调整时段和通知请到网站账号页。')


def fingerprint(settings):
    return sha256(json.dumps(settings, sort_keys=True).encode()).digest()


def allowed_games(groups, identity):
    if groups and identity.scene == 'group':
        enabled = groups.read(identity.app_id, identity.group_openid).allowed_games
        return tuple(g for g in GAME_NAMES if g in enabled)
    return tuple(GAME_NAMES)


async def render(replies, identity, card, images, budget, user_id):
    if images and budget > 0:
        try:
            return await replies.notice_reply(identity, card, '签到', image_requested=True, budget_seconds=budget,
                                              cache_owner=user_id)
        except Exception:
            # Rendering failure cannot trigger a second execution.
            pass
    return {'text': card_to_text(card)}


class CheckinCommands:
    def __init__(self):
        self.pending = {}
        self.running = set()
        self.seen = {}

    def configure(self, service, owner, link, cmd, games, allowed):
        now = monotonic()
        self.pending = {k: v for k, v in self.pending.items() if v.expires > now}
        key = owner.user_id, link
        pending = self.pending.pop(key, None)
        if cmd.action == 'reject':
            return tip(None, '已取消', '自动签到设置未变。')
        settings = service.settings(owner)
        if cmd.action == 'confirm':
            if not pending or pending.allowed != allowed or pending.settings_hash != fingerprint(settings):
                return tip(None, '确认已失效', '已超时或范围有变，请重新发起。')
            changes = {**pending.changes, 'confirm': True}
            games = pending.games
        else:
            if not cmd.game and len(allowed) != len(GAME_NAMES):
                return tip(None, '本群只开放部分游戏', '请指定游戏修改偏好，总开关请在网站或私聊设置。')
            prefs = settings['games']
            chosen = {g: dict(x) for g, x in prefs.items()}
            available = {g: {k: cap['writable'] and cap['refresh_minute'] is not None
                             for k, cap in settings['capabilities'][g].items()} for g in games}
            if cmd.game:
                target = chosen[cmd.game]
                for k in KINDS:
                    if not cmd.kind or k == cmd.kind:
                        target[k] = cmd.enabled and available[cmd.game][k]
                if cmd.enabled and not any(target[k] for k in KINDS if not cmd.kind or k == cmd.kind):
                    return tip(None, '项目尚未开放', '请在官网手动签到。')
                changes = {'games': {cmd.game: target}}
            else:
                changes = {'enabled': cmd.enabled}
                if cmd.enabled and not any(any(x.values()) for x in prefs.values()):
                    chosen = changes['games'] = available
            active = changes.get('enabled', settings['enabled'])
            if cmd.enabled and active:
                if not any(chosen[g][k] and available[g][k] for g in games for k in KINDS):
                    return tip(None, '暂无可用项目', '请在账号页查看授权与开放情况。')
                new = {g for g in chosen for k in KINDS if chosen[g][k] and not settings['confirmed'][g][k]}
                if new:
                    if not new.issubset(games):
                        return tip(None, '另有待确认项目', '请到网站账号页确认范围。')
                    self.pending[key] = Pending(now + CONFIRM_SECONDS, allowed, fingerprint(settings), changes, games)
                    return tip(None, '确认自动签到范围', '自动操作有平台风控风险。含新绑定的授权账号与角色，遵守网页排除设置。',
                               lines=selected(chosen, games),
                               footer='2 分钟内发「确认自动签到」同意，或发「拒绝自动签到」。超时不生效。')
        return settings_card(service.configure(owner, changes, link_id=link), games)

    async def execute(self, service, owner, link, cmd, allowed, message_id, private):
        games = (cmd.game,) if cmd.game else allowed
        if not games or not set(games).issubset(allowed):
            return tip(None, '本群未开放', '无法在本群操作这款游戏。')
        if cmd.action == 'settings':
            return settings_card(service.settings(owner), games)
        if cmd.action in ('run', 'set', 'confirm', 'reject'):
            now = monotonic()
            self.seen = {key: expiry for key, expiry in self.seen.items() if expiry > now}
            key = link, message_id
            if key in self.seen:
                return tip(None, '重复消息', '请查询签到状态或自动签到设置。')
            self.seen[key] = now + 300
        if cmd.action in ('set', 'confirm', 'reject'):
            return self.configure(service, owner, link, cmd, games, allowed)
        history = cmd.action == 'history'
        # At most one summary row per platform day, game and kind.
        if history and (cmd.page - 1) * PAGE_SIZE >= 30 * len(games) * len(KINDS):
            return tip(None, '签到记录', '页码超出最近 30 天的范围，请发「签到记录」从第一页查看。')
        if cmd.action == 'run':
            task = asyncio.create_task(service.run(owner, games=games, kind=cmd.kind, link_id=link))
            self.running.add(task)
            task.add_done_callback(self.finished)
            done, _ = await asyncio.wait([task], timeout=RUN_SECONDS)
            if not done:
                return tip(None, '签到已受理', '正在处理，稍后发「签到状态」查看进度。')
            data = task.result()
        else:
            data = service.history(owner, days=30 if history else 1)
        items = [x for x in data['items'] if x['game'] in games and (not cmd.kind or x['kind'] == cmd.kind)]
        if cmd.action == 'run':
            return manual_receipt(items, games, cmd.kind, private)
        today = date.fromisoformat(data['today'])
        oldest = today - timedelta(days=29 if history else 0)
        items = [x for x in items if oldest.isoformat() <= x['day'] <= data['today']]
        return results('签到记录' if history else '今日签到', items, history=history, page=cmd.page,
                       private=private)

    def finished(self, task):
        self.running.discard(task)
        if not task.cancelled():
            task.exception()

    async def answer(self, state, replies, identity, cmd, body, images):
        service = getattr(state, 'checkin', None)
        if service is None:
            return {'text': '签到服务暂未开放。'}
        groups = getattr(state, 'qq_group_settings', None)
        started = monotonic()
        try:
            owner, link = state.qq_bindings.resolve_link(identity)
            allowed = allowed_games(groups, identity)
            card = await self.execute(service, owner, link, cmd, allowed, body.message_id, identity.scene == 'c2c')
            reply = await render(replies, identity, card, images, body.render_budget_seconds - (monotonic() - started),
                                 owner.user_id)
            if (owner, link) != state.qq_bindings.resolve_link(identity) or allowed != allowed_games(groups, identity):
                return {'text': '绑定或群设置已变更，请重新查询。'}
            return reply
        except QqBindingError:
            return {'text': '请先在当前会话绑定本人的网站账号。'}
        except (ValueError, PermissionError):
            return {'text': '签到设置或授权已变化，请到网站账号页核对。'}
        except Exception:
            return {'text': '暂时无法确认结果，请稍后发「签到状态」查询。'}

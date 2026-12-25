"""Fixed Chinese replies for binding and group-policy refusals.

Shared by the cloud message entry (``/internal/qq/message``) and the official
client: only these stable codes become an answer, any other detail stays generic.
"""
from .cards import card_to_text
from .tips import SITE, tip

_NEW_CODE = (SITE, '在账号页重新生成绑定码', '2 分钟内回来发 `绑定 绑定码`')

BINDING_ERRORS = {  # code: (title, reason, steps, footer)
    'qq_link_code_invalid':('绑定码不对','没有这个绑定码，可能没有复制完整',_NEW_CODE,''),
    'qq_link_code_expired':('绑定码过期了','生成以后 2 分钟内有效',_NEW_CODE,''),
    'qq_link_code_revoked':('绑定码换过了','网站上又生成了新的，只有最新的有效',('复制账号页上最新的绑定码','回来发 `绑定 绑定码`'),'网站上那个也过期了，就再生成一次。'),
    'qq_link_code_used':('绑定码用过了','每个绑定码只能用一次',('发 `账号`，看这个 QQ 是不是已经绑定','还没有绑定的，发 `网站` 登录，在账号页重新生成绑定码','回来发 `绑定 绑定码`'),''),
    'qq_rate_limited':('绑定太频繁','10 分钟内最多试 5 次',('等 10 分钟','在网站的账号页重新生成绑定码','回来发 `绑定 绑定码`'),''),
    'qq_identity_already_linked':('这个 QQ 绑定过了','它绑定的是另一个网站账号',('登录原来的网站账号，在账号页解除绑定','登录要绑定的账号，在账号页生成绑定码','回来发 `绑定 绑定码`'),
                                  '原来的账号是在群里自动建的，没有密码，发 `登录网站` 看怎么进去。'),
    'qq_link_owner_unavailable':('这个账号被停用了','绑定码所属的网站账号不能用',('请管理员恢复账号','恢复以后在账号页重新生成绑定码','回来发 `绑定 绑定码`'),''),
    'qq_link_revoked':('绑定已经解除','这条消息绑定过，后来在网站上解除了',_NEW_CODE,''),
    'qq_message_replay_invalid':('这条绑定消息无效','同一条消息带了不同的绑定码',_NEW_CODE,''),
}


def binding_notice(code=None, scene='group'):
    """What came of 绑定: linked without a code, or one of BINDING_ERRORS."""
    if code is None:
        return tip(None,'绑定好了',f"这个 QQ 已绑定网站账号，只在{'这个群里' if scene=='group' else '私聊里'}有效",lines=(('我的','体力、待办、进度、活动、抽卡'),('账号','授权了哪些游戏，是否过期'),('帮助','全部指令')))
    title,reason,steps,footer=BINDING_ERRORS[code]
    return tip(None,title,reason,look='expired',steps=steps,footer=footer)


def binding_text(code=None, scene='group'):
    return card_to_text(binding_notice(code,scene))


# Fixed refusals of the operator's group policy (group_settings.py); any other detail stays generic.
GROUP_POLICY_ERRORS = {
    'group_game_disabled':'本群未开放这款游戏的查询。',
    'group_select_allowed_game':'本群只开放了部分游戏，请在指令前写明要查的游戏。',
    'group_rate_limited':'本群查询过于频繁，请一分钟后再试。',
}

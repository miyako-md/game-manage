"""Fixed Chinese replies for binding and group-policy refusals.

Shared by the cloud message entry (``/internal/qq/message``) and the official
client: only these stable codes become text, any other detail stays generic.
"""

BINDING_SUCCESS = '绑定成功。发送「我的总览」查看本人数据，或发送对应游戏的查询指令。'

BINDING_ERRORS = {
    'qq_link_code_invalid':'绑定码无效，请在网站重新生成后再发送。',
    'qq_link_code_expired':'绑定码已过期，请在看板重新生成，再发送「绑定 新绑定码」。',
    'qq_link_code_revoked':'绑定码已更换，请使用看板最新生成的绑定指令。',
    'qq_link_code_used':'绑定码已使用，请在看板查看已关联身份；如需新关联，请重新生成绑定码。',
    'qq_rate_limited':'绑定请求过于频繁，请稍后再试。',
    'qq_identity_already_linked':'当前 QQ 已关联其他网站账号，请登录原网站账号解除关联后再绑定。',
    'qq_link_owner_unavailable':'网站账号暂不可用，请联系管理员核查后重新生成绑定码。',
    'qq_link_revoked':'此关联已解除，请在看板重新生成绑定码。',
    'qq_message_replay_invalid':'绑定消息无效，请在看板重新生成绑定码后重新发送。',
}

# Fixed refusals of the operator's group policy (group_settings.py); any other detail stays generic.
GROUP_POLICY_ERRORS = {
    'group_game_disabled':'本群未开放这款游戏的查询。',
    'group_select_allowed_game':'本群只开放了部分游戏，请在指令前写明要查的游戏。',
    'group_rate_limited':'本群查询过于频繁，请一分钟后再试。',
}

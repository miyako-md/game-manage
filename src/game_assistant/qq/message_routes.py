"""Raw QQ message entry for a forwarding bot plugin (OneBot via AstrBot).

The plugin only forwards the text after @bot / the wake prefix. Command parsing,
binding redemption, group policy and the fixed Chinese replies all stay here,
so there is exactly one parser. ``matched`` tells the plugin whether the text
was one of our commands: a "/" wake message that is not (another plugin's
command) must not be answered with help.
"""
from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from .bindings import QqBindingError
from .checkin import CheckinCommands
from .checkin_private import install_private_checkin_routes
from .commands import SIGN_IN, command_matched, parse_command
from .internal_routes import IdentityBody
from .replies import BINDING_ERRORS, GROUP_POLICY_ERRORS, binding_notice


class MessageBody(BaseModel):
    model_config=ConfigDict(extra='forbid')
    identity: IdentityBody
    message_id: str = Field(min_length=1, max_length=256)
    content: str = Field(max_length=512)
    image_requested: bool = False
    render_budget_seconds: float = Field(default=0, ge=0, le=10, allow_inf_nan=False)


async def handle_message(app, service, body, *, app_id, supports_login_link=False):
    if body.identity.app_id!=app_id:raise HTTPException(400,'qq_app_mismatch')
    identity=body.identity.identity()
    command=parse_command(body.content,lambda game,name:service.owns_role(identity,game,name))
    matched=command_matched(body.content,command)
    groups=getattr(app.state,'qq_group_settings',None)
    if command.command=='binding':
        images=groups.consume(identity,None,'binding',body.image_requested) if groups else body.image_requested
        async def answer(code=None):
            return {**await service.notice_reply(identity,binding_notice(code,identity.scene),'绑定',image_requested=images,budget_seconds=body.render_budget_seconds),'matched':True}
        try:
            result=app.state.qq_bindings.redeem_link_code(identity,command.code,body.message_id)
        except QqBindingError as error:
            if error.code in BINDING_ERRORS:return await answer(error.code)
            raise
        if not isinstance(result,dict) or result.get('status')!='linked':
            raise HTTPException(500,'qq_binding_response_invalid')
        return await answer()
    try:
        image_requested=groups.consume(identity,command.game,command.command,body.image_requested) if groups else body.image_requested
    except HTTPException as error:
        if error.detail in GROUP_POLICY_ERRORS:return {'text':GROUP_POLICY_ERRORS[error.detail],'matched':matched}
        raise
    if command.command == 'checkin':
        response = await app.state.qq_checkin.answer(app.state, service, identity, command, body, image_requested)
        return {**response, 'matched': True}
    if command.command in SIGN_IN:
        reply = await app.state.qq_login.answer(identity, command, body.message_id, image_requested=image_requested,
                                                 budget_seconds=body.render_budget_seconds, supports_login_link=supports_login_link)
        return {**reply, 'matched': matched}
    response=await service.query_reply(identity,command.command,command.game,image_requested=image_requested,
        budget_seconds=body.render_budget_seconds,role_name=command.role_name,page=command.page,retired=command.retired,
        **{k:v for k,v in dict(pool=command.pool,pulls=command.pulls).items() if v is not None})
    return {**response,'matched':matched}


def install_qq_message_routes(app, service, *, app_id):
    from game_assistant.cloud_app import allow_cloud_route
    app.state.qq_checkin = CheckinCommands()
    service.checkin_service = lambda: getattr(app.state, 'checkin', None)
    install_private_checkin_routes(app, service)

    async def message(body:MessageBody,request:Request):
        if not getattr(request.state,'service_principal',False):raise HTTPException(401,'service_auth_required')
        # Old servers reject unknown JSON fields. A header lets the plugin upgrade first.
        return await handle_message(app, service, body, app_id=app_id,
                                    supports_login_link=request.headers.get('X-GM-Login-Link') == '1')

    app.add_api_route('/internal/qq/message',message,methods=['POST'])
    allow_cloud_route(app,'/internal/qq/message',{'POST'},access='service')

from datetime import datetime, timedelta, timezone
import json
import httpx
import pytest
from game_assistant.qq.client import InternalQqClient, QqClientError
from game_assistant.qq.models import InboundMessage, QqIdentity

@pytest.mark.asyncio
async def test_single_binding_message_passes_trusted_message_id_and_never_returns_receipt():
    requests=[]
    def respond(request):
        requests.append(request)
        return httpx.Response(200,json={'status':'linked','link_id':'private-link'})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        client=InternalQqClient('http://127.0.0.1:8000','fixture',http=http)
        now=datetime.now(timezone.utc)
        identity=QqIdentity('app','group','group','sender')
        message=InboundMessage(identity,'trusted-message','绑定 CODE',now.isoformat(),(now+timedelta(minutes=5)).isoformat())
        reply=await client.execute(message)
        assert '绑定好了' in reply and '我的：' in reply
        assert all(value not in reply for value in ('CODE','private-link','回执','填回'))
        assert requests[0].url.path=='/internal/qq/link-redemptions'
        assert json.loads(requests[0].content)=={'identity':{'app_id':'app','scene':'group','group_openid':'group','sender_openid':'sender'},'code':'CODE','message_id':'trusted-message'}

@pytest.mark.asyncio
@pytest.mark.parametrize('code,status,want',[
    ('qq_link_code_invalid',400,'重新生成'),('qq_link_code_expired',400,'过期'),
    ('qq_link_code_used',409,'只能用一次'),('qq_rate_limited',429,'等 10 分钟'),
    ('qq_identity_already_linked',409,'另一个网站账号'),('qq_link_owner_unavailable',403,'网站账号'),
])
async def test_binding_failure_explains_next_step_without_raw_details(code,status,want):
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _:httpx.Response(status,json={'detail':code,'secret':'forbidden'}))) as http:
        client=InternalQqClient('http://127.0.0.1:8000','fixture',http=http)
        message=InboundMessage(QqIdentity('app','group','group','sender'),'trusted','绑定 CODE','','')
        text=await client.execute(message)
        assert want in text
        assert code not in text and 'forbidden' not in text and 'CODE' not in text

@pytest.mark.asyncio
@pytest.mark.parametrize('content',['登录 终末地','完成','注册','登录 13800000000'])
async def test_signing_in_goes_to_the_message_entry_with_the_message_itself(content):
    requests=[]
    def respond(request):
        requests.append(request)
        return httpx.Response(200,json={'text':'答复','matched':True})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        client=InternalQqClient('http://127.0.0.1:8000','fixture',http=http)
        assert await client.execute(InboundMessage(QqIdentity('app','group','group','sender'),'trusted',content,'',''))=='答复'
    assert requests[0].url.path=='/internal/qq/message'
    assert json.loads(requests[0].content)=={'identity':{'app_id':'app','scene':'group','group_openid':'group','sender_openid':'sender'},'message_id':'trusted','content':content}

@pytest.mark.asyncio
async def test_malformed_binding_success_does_not_claim_linked():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _:httpx.Response(200,json={'status':'pending','challenge':'old'}))) as http:
        client=InternalQqClient('http://127.0.0.1:8000','fixture',http=http)
        message=InboundMessage(QqIdentity('app','group','group','sender'),'trusted','绑定 CODE','','')
        with pytest.raises(QqClientError):await client.execute(message)

@pytest.mark.asyncio
@pytest.mark.parametrize('code,status,want',[
    ('group_game_disabled',403,'本群未开放'),('group_select_allowed_game',403,'写明要查的游戏'),('group_rate_limited',429,'频繁'),
])
async def test_group_policy_rejection_tells_the_member_why(code,status,want):
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _:httpx.Response(status,json={'detail':code}))) as http:
        client=InternalQqClient('http://127.0.0.1:8000','fixture',http=http)
        now=datetime.now(timezone.utc)
        message=InboundMessage(QqIdentity('app','group','group','sender'),'trusted','鸣潮 总览',now.isoformat(),(now+timedelta(minutes=5)).isoformat())
        text=await client.execute(message)
        assert want in text and code not in text

@pytest.mark.asyncio
async def test_other_query_rejections_stay_a_service_failure():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _:httpx.Response(403,json={'detail':'qq_link_code_used'}))) as http:
        client=InternalQqClient('http://127.0.0.1:8000','fixture',http=http)
        now=datetime.now(timezone.utc)
        message=InboundMessage(QqIdentity('app','group','group','sender'),'trusted','鸣潮 总览',now.isoformat(),(now+timedelta(minutes=5)).isoformat())
        with pytest.raises(QqClientError,match='qq_internal_request_failed'):
            await client.execute(message)

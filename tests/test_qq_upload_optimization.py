"""SDK deadline boundaries of an upload, and what its log says."""
from datetime import datetime,timedelta,timezone
from io import BytesIO
import logging

import httpx
from PIL import Image,ImageDraw

from game_assistant.qq.client import OfficialQqClient,load_sdk
from game_assistant.qq.models import InboundMessage,QqIdentity


def sample(mode='RGB'):
    image=Image.new(mode,(180,1000),(255,255,255,0) if mode=='RGBA' else 'white')
    draw=ImageDraw.Draw(image)
    for y in range(20,980,28):draw.text((12,y),'Calendar 14 days / 153 medals',fill='black')
    stream=BytesIO();image.save(stream,'PNG',compress_level=0);return stream.getvalue()


async def test_real_sdk_respects_upload_timeout_and_logs_only_safe_timings(caplog):
    now=datetime.now(timezone.utc);deadlines=[]
    async def handler(request):
        if request.url.path.endswith('/files'):
            deadlines.append(request.extensions['timeout'])
            trace=request.extensions.get('trace')
            if trace:
                for event in ['http11.send_request_body.started','http11.send_request_body.complete','http11.receive_response_headers.started','http11.receive_response_headers.complete']:
                    await trace(event,{'headers':{'Authorization':'private-token-never-log'}})
            return httpx.Response(200,json={'file_info':'private-media-never-log'})
        return httpx.Response(200,json={'id':'fixture-message'})
    client=OfficialQqClient('fixture-app','fixture-secret',None,None,sdk=load_sdk())
    client.max_image_bytes=1048576
    await client.http.aclose()
    from game_assistant.qq import client as module
    hooks={'response':[module._log_upload_response]}
    if hasattr(module,'_trace_upload_request'):hooks['request']=[module._trace_upload_request]
    client.http=httpx.AsyncClient(transport=httpx.MockTransport(handler),event_hooks=hooks)
    client.api.setup(client.http);client.api._access_token='private-token-never-log';client.api._token_expires_at=now.timestamp()+3600
    client.now=lambda:now;identity=QqIdentity('fixture-app','group','private-group-never-log','private-sender-never-log')
    caplog.set_level(logging.INFO,logger='game_assistant.qq.client')
    try:
        for seconds in [300,12,6]:
            message=InboundMessage(identity,'fixture-id','日历',now.isoformat(),(now+timedelta(seconds=seconds)).isoformat())
            await client.send_image(message,sample(),1)
        assert deadlines==[{'connect':5,'read':75,'write':75,'pool':5},{'connect':5,'read':7,'write':7,'pool':5},{'connect':1,'read':1,'write':1,'pool':1}]
        text=' '.join(record.getMessage() for record in caplog.records)
        assert 'send_body_ms=' in text and 'wait_headers_ms=' in text and 'wire_bytes=' in text
        assert 'private-' not in text
    finally:await client.aclose()

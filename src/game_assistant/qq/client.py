"""Official SDK adapter plus loopback HTTP business client; no private game store."""
import asyncio
import base64
from dataclasses import asdict, dataclass
from importlib import import_module
from importlib.metadata import version, PackageNotFoundError
from ipaddress import ip_address
import logging
import re
import time
from io import BytesIO
import warnings
from urllib.parse import urlsplit

import httpx
from PIL import Image, UnidentifiedImageError

from .commands import SIGN_IN, parse_command
from .rendering import ImagePreparationFailed
from .replies import BINDING_ERRORS, GROUP_POLICY_ERRORS, binding_text
from .transport import instant, utcnow

API_BASE='https://api.bot.qq.com'
SDK_VERSION='1.2.2'
GROUP_AND_C2C_INTENT=1 << 25
# Shared by uploads and replies, below the documented 50/100 requests per second.
OUTBOUND_INTERVAL_SECONDS=0.05
# Upload body time varies widely on the server's uplink; still bounded by the reply deadline.
UPLOAD_TIMEOUT=75
MAX_REPLY_PIXELS = 16_000_000
logger=logging.getLogger(__name__)


def valid_reply_image(data, *, max_bytes, max_pixels=MAX_REPLY_PIXELS):
    """Validate bounded static PNG/JPEG bytes, never a path or URL loader."""
    if (not isinstance(data,bytes) or not data or len(data)>min(max_bytes,1048576)
            or not (data.startswith(b'\x89PNG\r\n\x1a\n') or data.startswith(b'\xff\xd8\xff'))):return False
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(BytesIO(data),formats=('PNG','JPEG')) as image:
                if image.width<=0 or image.height<=0 or image.width>1080 or image.height>16000 or image.width*image.height>max_pixels or getattr(image,'n_frames',1)!=1:
                    return False
                image.verify()
            with Image.open(BytesIO(data),formats=('PNG','JPEG')) as image:image.load()
        return True
    except (OSError,ValueError,UnidentifiedImageError,Image.DecompressionBombWarning,Image.DecompressionBombError,SyntaxError):return False


class QqClientError(Exception):
    """A stable error code only; SDK and remote exception strings never propagate."""


@dataclass(frozen=True, slots=True)
class QqReply:
    text: str
    image: bytes | None = None


def _is_upload_request(request):
    url=request.url
    return (request.method=='POST' and url.scheme=='https' and url.host=='api.bot.qq.com'
        and url.port in (None,443) and re.fullmatch(r'/v2/(?:groups|users)/[A-Za-z0-9_-]{1,256}/files',url.path) is not None)


_UPLOAD_PHASES=frozenset(('connection.connect_tcp','connection.start_tls',
    'http11.send_request_body','http11.receive_response_headers',
    'http2.send_request_body','http2.receive_response_headers'))


async def _trace_upload_request(request):
    """Only phase timestamps and byte count; never retain trace info/headers."""
    if not _is_upload_request(request):return
    length=request.headers.get('content-length','')
    timing={'start':time.monotonic(),'wire_bytes':int(length) if length.isascii() and length.isdigit() and len(length)<12 else None,'events':{}}
    request.extensions['qq_upload_timing']=timing
    async def trace(event,info):
        phase,_,suffix=event.rpartition('.')
        if phase not in _UPLOAD_PHASES:return
        if suffix in ('started','complete'):timing['events'][event]=time.monotonic()
        elif suffix=='failed':logger.warning('QQ image upload transport failed: phase=%s elapsed_ms=%.1f',phase,(time.monotonic()-timing['start'])*1000)
    request.extensions['trace']=trace


async def _log_upload_response(response):
    """Observe the official upload response without exposing remote text or IDs."""
    request=response.request
    if not _is_upload_request(request):return
    status=response.status_code
    if type(status) is not int or not 100<=status<=599:return
    # AsyncClient.request already reads this body before returning it to the SDK.
    # aread caches the same bytes; neither the response nor SDK JSON is replaced.
    await response.aread()
    try:data=response.json()
    except (ValueError,UnicodeError):data=None
    code=data.get('err_code',data.get('code')) if isinstance(data,dict) else None
    safe_code=code if type(code) is int and 0<=code<=2**31-1 else 'unavailable'
    logger.log(logging.WARNING if status>=400 else logging.INFO,
        'QQ image upload response: http_status=%d api_code=%s',status,safe_code)
    timing=request.extensions.get('qq_upload_timing')
    if timing is not None:
        events=timing['events']
        def elapsed(*phases):
            for phase in phases:
                start,end=events.get(phase+'.started'),events.get(phase+'.complete')
                if start is not None and end is not None:return round(max(0,end-start)*1000,1)
            return 'unavailable'
        logger.info('QQ image upload timing: wire_bytes=%s connect_ms=%s tls_ms=%s send_body_ms=%s wait_headers_ms=%s total_ms=%.1f',
            timing['wire_bytes'],elapsed('connection.connect_tcp'),elapsed('connection.start_tls'),
            elapsed('http11.send_request_body','http2.send_request_body'),elapsed('http11.receive_response_headers','http2.receive_response_headers'),(time.monotonic()-timing['start'])*1000)


def load_sdk():
    try:
        if version('qqbot-agent-sdk')!=SDK_VERSION:raise ValueError()
        for dependency in ('aiohttp','httpx','cryptography'):import_module(dependency)
        sdk=import_module('qqbot_agent_sdk')
        api=import_module('qqbot_agent_sdk.api_client')
        websocket=import_module('qqbot_agent_sdk.websocket')
    except (ImportError,PackageNotFoundError,ValueError):
        raise QqClientError('qq_sdk_unavailable_install_qq_extra') from None
    # Current official endpoints override the pinned SDK's obsolete defaults.
    api.API_BASE=API_BASE
    api.TOKEN_URL=API_BASE+'/app/getAppAccessToken'
    # SDK 1.2.2 imports this constant into websocket.py and has no intent option.
    # The dedicated bot process needs no guild, direct-guild or interaction events.
    websocket.DEFAULT_INTENTS=GROUP_AND_C2C_INTENT
    for name in ('qqbot_agent_sdk','httpx','httpcore'):
        log=logging.getLogger(name)
        log.handlers=[logging.NullHandler()]
        log.propagate=False
        for child in list(logging.Logger.manager.loggerDict):
            if child.startswith(name+'.'):logging.getLogger(child).disabled=True
    return sdk


class InternalQqClient:
    def __init__(self,base_url,service_token,*,internal_host=None,http=None,images_enabled=False,max_image_bytes=524288):
        url=urlsplit(base_url)
        try:loopback=ip_address(url.hostname or '').is_loopback
        except ValueError:loopback=False
        if not loopback or url.scheme not in ('http','https') or url.username or url.password or url.path not in ('','/') or url.query or url.fragment:
            raise QqClientError('qq_internal_endpoint_must_be_literal_loopback')
        if not service_token:raise QqClientError('qq_service_token_required')
        if internal_host is not None:
            # Only a configured authority goes into Host, never into the actual network destination.
            host_url=urlsplit('https://'+internal_host)
            try:port=host_url.port
            except ValueError:raise QqClientError('qq_internal_host_invalid') from None
            if (not re.fullmatch(r'[A-Za-z0-9.\-:\[\]]{1,256}',internal_host)
                    or not host_url.hostname or host_url.username or host_url.password or host_url.path
                    or host_url.query or host_url.fragment or (port is not None and not 1<=port<=65535)):
                raise QqClientError('qq_internal_host_invalid')
        self.internal_host=internal_host
        self.base_url,self.service_token=base_url.rstrip('/'),service_token
        self.http=http or httpx.AsyncClient(timeout=20,trust_env=False,follow_redirects=False)
        self.owns_http=http is None
        self.images_enabled,self.max_image_bytes=images_enabled,max_image_bytes

    async def post(self,path,body):
        try:
            headers={'Authorization':'Bearer '+self.service_token}
            if self.internal_host is not None:headers['Host']=self.internal_host
            response=await self.http.post(self.base_url+path,json=body,headers=headers)
            if response.status_code!=200:
                known=BINDING_ERRORS if path=='/internal/qq/link-redemptions' else GROUP_POLICY_ERRORS
                error=response.json().get('detail')
                if error in known:raise QqClientError(error)
                raise QqClientError('qq_internal_request_failed')
            data=response.json()
            if not isinstance(data,dict):raise ValueError()
            return data
        except QqClientError:
            raise
        except Exception:
            raise QqClientError('qq_internal_request_failed') from None

    async def execute(self,message):
        command=parse_command(message.content)
        identity=asdict(message.identity)
        if command.command=='binding':
            try:
                result=await self.post('/internal/qq/link-redemptions',{'identity':identity,'code':command.code,'message_id':message.message_id})
            except QqClientError as error:
                if str(error) in BINDING_ERRORS:return binding_text(str(error),message.identity.scene)
                raise
            if result.get('status')!='linked':
                raise QqClientError('qq_binding_response_invalid')
            return binding_text(scene=message.identity.scene)
        sign_in=command.command in SIGN_IN or command.command == 'checkin'
        # Signing in needs the message itself: the cloud ties the code to it.
        body={'identity':identity,'message_id':message.message_id,'content':message.content} if sign_in else {'identity':identity,'command':command.command,'game':command.game}
        if getattr(command,'role_name',None) is not None:body['role_name']=command.role_name
        if command.command=='retired':body['retired']=command.retired
        if command.pool is not None:body['pool']=command.pool
        if command.pulls is not None:body['pulls']=command.pulls
        if command.page!=1 and not sign_in:body['page']=command.page
        if self.images_enabled:
            body.update(image_requested=True,render_budget_seconds=max(0,min(10,(instant(message.reply_deadline)-utcnow()).total_seconds()-15)))
        try:
            result=await self.post('/internal/qq/message' if sign_in else '/internal/qq/query',body)
        except QqClientError as error:
            if str(error) in GROUP_POLICY_ERRORS:return GROUP_POLICY_ERRORS[str(error)]
            raise
        if not isinstance(result.get('text'),str) or len(result['text'])>2500:
            raise QqClientError('qq_query_response_invalid')
        if self.images_enabled and isinstance(result.get('image'),str):
            try:
                if len(result['image'])>4*((self.max_image_bytes+2)//3):raise ValueError()
                image=base64.b64decode(result['image'],validate=True)
                if not valid_reply_image(image,max_bytes=self.max_image_bytes):raise ValueError()
                return QqReply(result['text'],image)
            except ValueError:
                pass
        return result['text']

    async def aclose(self):
        if self.owns_http:await self.http.aclose()


class OfficialQqClient:
    """SDK owns token lifecycle, gateway heartbeat, reconnect and session resume."""
    def __init__(self,app_id,app_secret,gate,dispatcher,*,sdk=None):
        self.sdk=sdk or load_sdk()
        self.gate,self.dispatcher=gate,dispatcher
        self.api=self.sdk.QQApiClient(app_id,app_secret,log_tag='game-assistant')
        self.http=httpx.AsyncClient(timeout=httpx.Timeout(40,connect=5,pool=5),trust_env=False,event_hooks={'request':[_trace_upload_request],'response':[_log_upload_response]})
        self.api.setup(self.http)
        self.session=[None,None]
        self.ws=None
        self.fatal=None
        self.ready=asyncio.Event()
        self.heartbeat=asyncio.Event()
        self.now=utcnow
        self.max_image_bytes=524288
        self._outbound_lock=asyncio.Lock()
        self._next_request_at=0.0

    async def _wait_for_send_slot(self,message,*,reserve=0):
        """Pace this bot process without spending an expired passive reply."""
        async with self._outbound_lock:
            remaining=(instant(message.reply_deadline)-self.now()).total_seconds()
            delay=max(0,self._next_request_at-time.monotonic())
            if remaining<=delay+reserve:raise TimeoutError()
            if delay:await asyncio.sleep(delay)
            remaining=(instant(message.reply_deadline)-self.now()).total_seconds()
            if remaining<=reserve:raise TimeoutError()
            self._next_request_at=time.monotonic()+OUTBOUND_INTERVAL_SECONDS
            return remaining

    async def send_text(self,message,text,sequence):
        if sequence!=1:raise QqClientError('qq_reply_sequence_invalid')
        target=message.identity.group_openid if message.identity.scene=='group' else message.identity.sender_openid
        kind='groups' if message.identity.scene=='group' else 'users'
        try:
            remaining=await self._wait_for_send_slot(message)
            data=await asyncio.wait_for(self.api.request('POST',f'/v2/{kind}/{target}/messages',
                {'content':text,'msg_type':0,'msg_id':message.message_id,'msg_seq':sequence}),timeout=min(20,remaining))
            if not isinstance(data,dict) or not isinstance(data.get('id'),str) or not data['id']:
                raise ValueError()
            return data['id']
        except Exception:
            raise QqClientError('qq_send_outcome_uncertain') from None

    async def send_image(self,message,image:bytes,sequence:int)->str:
        # Static PNG/JPEG bytes only. Never use SDK URL/path auto-loaders.
        if sequence!=1 or not valid_reply_image(image,max_bytes=self.max_image_bytes):
            raise ImagePreparationFailed('qq_image_invalid')
        target=message.identity.group_openid if message.identity.scene=='group' else message.identity.sender_openid
        kind='groups' if message.identity.scene=='group' else 'users'
        try:remaining=await self._wait_for_send_slot(message,reserve=5)
        except TimeoutError:raise ImagePreparationFailed('qq_image_deadline') from None
        # Validation above limits the payload to these two actual byte formats.
        file_name='reply.png' if image.startswith(b'\x89PNG\r\n\x1a\n') else 'reply.jpg'
        try:
            # srv_send_msg=False ensures even an ambiguous upload cannot deliver a reply.
            upload_timeout=min(UPLOAD_TIMEOUT,remaining-5)
            uploaded=await asyncio.wait_for(self.api.request('POST',f'/v2/{kind}/{target}/files',
                {'file_type':1,'file_name':file_name,'file_data':base64.b64encode(image).decode('ascii'),'srv_send_msg':False},
                timeout=httpx.Timeout(upload_timeout,connect=min(5,upload_timeout),pool=min(5,upload_timeout))),timeout=upload_timeout)
            file_info=uploaded.get('file_info') if isinstance(uploaded,dict) else None
            if not isinstance(file_info,str) or not file_info or len(file_info)>16384:raise ValueError()
        except asyncio.TimeoutError:
            raise ImagePreparationFailed('qq_image_upload_timeout') from None
        except Exception as error:
            if isinstance(error,httpx.TimeoutException) or isinstance(error.__cause__,(TimeoutError,httpx.TimeoutException)):
                raise ImagePreparationFailed('qq_image_upload_timeout') from None
            raise ImagePreparationFailed('qq_image_upload_failed') from None
        try:remaining=await self._wait_for_send_slot(message)
        except TimeoutError:raise ImagePreparationFailed('qq_image_deadline') from None
        # file_info is deliberately never cached: each reply uploads anew, so platform
        # TTL and account revocation cannot reuse previously uploaded private media.
        try:
            data=await asyncio.wait_for(self.api.request('POST',f'/v2/{kind}/{target}/messages',
                {'msg_type':7,'media':{'file_info':file_info},'msg_id':message.message_id,'msg_seq':sequence}),timeout=min(20,remaining))
            if not isinstance(data,dict) or not isinstance(data.get('id'),str) or not data['id']:raise ValueError()
            return data['id']
        except Exception:
            raise QqClientError('qq_send_outcome_uncertain') from None

    async def run(self,*,duration=None):
        loop=asyncio.get_running_loop()
        self.fatal=asyncio.Event()
        async def event(kind,data):
            message=self.gate.parse(kind,data)
            if message is not None:await self.dispatcher.handle_message(message)
        def connected():
            logging.getLogger(__name__).info('QQ gateway connected')
            loop.call_soon_threadsafe(self.ready.set)
        def heartbeat():loop.call_soon_threadsafe(self.heartbeat.set)
        def ready(data):
            user=getattr(data,'user',None)
            if isinstance(user,dict):self.gate.bot_openid=user.get('id')
            else:self.gate.bot_openid=getattr(user,'id',None)
        def fatal(code,body):
            logging.getLogger(__name__).error('QQ gateway stopped')
            loop.call_soon_threadsafe(self.fatal.set)
        callbacks=self.sdk.WSCallbacks(on_message_event=event,on_connected=connected,
            on_disconnected=lambda:logging.getLogger(__name__).info('QQ gateway disconnected'),on_fatal_error=fatal,
            get_token=self.api.ensure_token_sync,get_gateway_url=self.api.get_gateway_url_sync,
            clear_token=self.api.clear_token,get_session=lambda:tuple(self.session),
            set_session=lambda sid,seq:self.session.__setitem__(slice(None),[sid,seq]),
            set_heartbeat_interval=lambda seconds:None,fail_pending=lambda reason:None,
            on_ready=ready,on_heartbeat_ack=heartbeat)
        try:
            gateway=await self.api.get_gateway_url()
            self.ws=self.sdk.QQWebSocket(callbacks=callbacks,log_tag='game-assistant')
            self.ws.start(gateway,loop)
            # A swallowed SDK thread error must not leave a silent indefinitely idle bot.
            await asyncio.wait_for(self.ready.wait(),timeout=40)
            if duration is None:await self.fatal.wait()
            else:
                try:await asyncio.wait_for(self.fatal.wait(),timeout=duration)
                except asyncio.TimeoutError:return
            raise QqClientError('qq_gateway_stopped')
        except asyncio.CancelledError:raise
        except Exception:
            raise QqClientError('qq_gateway_failed') from None
        finally:
            if self.ws is not None:await self.ws.async_stop()

    async def aclose(self):await self.http.aclose()

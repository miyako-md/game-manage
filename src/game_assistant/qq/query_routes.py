"""QQ service-only cached queries; no login or upstream I/O on messages."""
from typing import Literal
import base64
import hashlib
import json
import logging
import re
import sqlite3
import time
from datetime import datetime

from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from game_assistant.accounts.store import AccountNotFoundError
from game_assistant.auth.store import CredentialStoreError
from game_assistant.accounts.models import AccountScope, QueryResult
from .assets import mode_options
from .bindings import QqBindingError
from .commands import DRAW_COMMANDS, DRAW_POOLS, GAME_NAMES, PAGED_COMMANDS, MAX_PAGE, accepts, retired_reply, safe_text
from .internal_routes import IdentityBody
from .rendering import RENDER_TIMING, RenderQueue, RenderingPageUnavailable, RenderingUnavailable, elapsed_ms
from .cards import card_to_text
from . import presentation as view
from . import role_sheet
from . import tips
from . import render_snapshot as shared_view

logger = logging.getLogger(__name__)


class QueryBody(BaseModel):
    model_config=ConfigDict(extra='forbid')
    identity: IdentityBody
    command: Literal['help','status','overview','summary','roles','exploration','combat','progress','gacha',
                     'calendar','events','recent_events','news','refresh','dashboard','resources','realestate','vehicles','teams',
                     'ship','honor','guide','retired','draw_plan','draw_pity','draw_odds','draw_sim','draw_decision']
    pool: Literal['limited','standard','weapon'] | None = None
    pulls: int | None = Field(default=None, strict=True, ge=1, le=500)
    game: Literal['wuthering_waves','nte','endfield'] | None = None
    image_requested: bool = False
    render_budget_seconds: float = Field(default=0, ge=0, le=10, allow_inf_nan=False)
    role_name: str | None = Field(default=None, min_length=1, max_length=64)
    page: int = Field(default=1, ge=1, le=MAX_PAGE, strict=True)
    retired: str | None = Field(default=None, max_length=32)

    @model_validator(mode='after')
    def selectors_only(self):
        if self.pool is not None and self.command not in ('draw_pity','draw_odds','draw_sim'):
            raise ValueError('pool_not_supported')
        if self.pulls is not None and self.command not in ('draw_odds','draw_sim'):
            raise ValueError('pulls_not_supported')
        if self.role_name is not None and (self.command not in ('roles','guide') or self.game is None or not self.role_name.isprintable()):
            raise ValueError('named_role_only')
        if self.page!=1 and self.command not in PAGED_COMMANDS:
            raise ValueError('page_not_supported')
        if self.command=='overview' and self.game is not None:
            raise ValueError('overview_all_games')
        if self.command=='retired':
            if not retired_reply(self.retired,self.game):raise ValueError('retired_command_unknown')
        elif self.retired is not None or not accepts(self.command,self.game):
            raise ValueError('command_not_available')
        return self


# How long a reply waits for pictures while the browser is still starting.
COLD_PREFETCH_SECONDS=2.5


class QqQueryService:
    def __init__(self, bindings, query, public, *, dashboard_url='', urls_approved=False, render_queue=None,asset_cache=None,clock=None,guides=None):
        self.bindings,self.query_service,self.public=bindings,query,public
        # Optional cache-only guide services (GuideSources); None keeps the static catalog reply.
        self.guides=guides
        self.dashboard_url,self.urls_approved=dashboard_url,urls_approved
        self.render_queue=render_queue
        self.asset_cache=asset_cache
        self.last_timing=None
        self.clock=clock or (lambda:datetime.now(view.BEIJING))
        if render_queue is not None and query is not None:
            query.accounts._listeners.append(self.invalidate)

    def invalidate(self, user_id, grant_id):
        self.render_queue.renderer.invalidate_account(user_id)

    def start_prewarm(self):
        """Warm the image browser in the background; nothing when QQ images are off."""
        return self.render_queue.prewarm() if self.render_queue is not None else None

    async def aclose(self):
        if self.render_queue is not None:
            await self.render_queue.aclose()
            if self.query_service is not None and self.invalidate in self.query_service.accounts._listeners:
                self.query_service.accounts._listeners.remove(self.invalidate)
        if self.asset_cache is not None:await self.asset_cache.aclose()

    def _accounts(self,principal,game,*,metadata_only=False):
        # A cache-only supplemental view must not resolve runtime capabilities:
        # AccountQuery.list_accounts() also loads grants while decorating rows.
        reader=self.query_service.accounts.list_accounts if metadata_only else self.query_service.list_accounts
        rows=[r for r in reader(principal)
              if r['game']==game and r['state']=='active' and r['roles']]
        providers=('hypergryph','skland') if game=='endfield' else ('kuro',) if game=='wuthering_waves' else ('tajiduo',)
        selected=[]
        for provider in providers:
            candidates=[r for r in rows if r['provider']==provider]
            if not candidates:continue
            row=min(candidates,key=lambda r:(not bool(r['is_default']),r['account_id']))
            role=min(row['roles'],key=lambda r:(not bool(r['is_default']),r['role_id']))
            scope=self.query_service.accounts.require_scope(principal,row['account_id'],role['role_id'])
            selected.append((row,scope))
        return selected

    def _binding_revision(self, identity):
        # Confirm the exact active link, including unlink/relink to the same user.
        store=getattr(self.bindings,'store',None)
        if store is None:return None
        with store.connect() as db:
            row=db.execute('SELECT link_id FROM qq_links WHERE app_id=? AND scene=? AND group_openid IS ? '
                           'AND sender_openid=? AND revoked_at IS NULL',
                           (identity.app_id,identity.scene,identity.group_openid,identity.sender_openid)).fetchone()
        return row['link_id'] if row else None

    def _capture_scope(self, context, scope):
        if context is None:return
        if any(previous==scope for previous,_ in context['grants']):return
        info=self.query_service.accounts.describe(scope)
        context['grants'].append((scope,info['version']))
        context['grant_ids'][scope]=info.get('grant_id')

    def _capture_snapshot(self, context, scope, cap, snapshot):
        if context is None:return
        identity=(scope.user_id,scope.account_id,scope.role_id) if scope else ('public',)
        grant_id=context['grant_ids'].get(scope) if scope is not None else None
        encoded=json.dumps([identity,grant_id,cap,snapshot.payload,snapshot.fetched_at,snapshot.state,snapshot.complete],
                           ensure_ascii=False,sort_keys=True,default=str).encode()
        context['snapshots'].append(snapshot)
        context['fingerprints'].append(hashlib.sha256(encoded).hexdigest())

    @property
    def _sends_address(self):
        """Whether 网站 answers with the address of the site."""
        return bool(self.urls_approved and self.dashboard_url)

    def _reply(self, card, page, context):
        if isinstance(card,tips.Tip) and not self._sends_address:card=tips.without_address(card)
        presentation_card=card
        card=view.long_document(card,1 if context is not None else page,asset_cache=self.asset_cache)
        if context is not None:
            context['card']=card
            if context.get('render_snapshot') is None:
                if isinstance(presentation_card,tips.Tip) and 'tip' in shared_view.SHEET_KINDS:
                    context['render_snapshot']=shared_view.tip_snapshot(presentation_card,self.clock(),page,command=context['next_command'])
                elif context.get('panels'):
                    context['render_snapshot']=shared_view.game_snapshot(context['panels'],self.clock(),page,title=presentation_card['title'],
                        command=context['next_command'],notices=context.get('panel_notices',[])+context.get('shared_notices',presentation_card.get('notices',[])))
                else:context['render_snapshot']=shared_view.notice_snapshot(presentation_card,self.clock(),page,command=context['next_command'])
            if context['render_snapshot']['kind'] not in ('wuwa_role','nte_role','role','pulls','plan','trial'):
                context['render_snapshot']['next_command']=context['next_command']
        return {'text':card_to_text(card)}

    def _panel(self,context,row,cap,snapshot,*,resolved=None):
        if context is None or cap not in shared_view.PANEL_CAPS.get(row['game'],{}):return
        context['panels'].append(shared_view.game_panel(row['game'],row['provider'],cap,snapshot,resolved=resolved))

    def _with_owned_team_roles(self,identity,snapshot,context,cache):
        """Bound users get their NTE roster names so the team image keeps teams they can field.

        Unbound users still receive the public list. Reading the roster goes through the same
        scope capture as other private commands, so the cached image is per user and the
        binding is re-checked after rendering."""
        if self.query_service is None or not isinstance(snapshot.payload,dict):return snapshot
        try:principal=self.bindings.resolve_qq_identity(identity)
        except QqBindingError:return snapshot
        names=set()
        for row,scope in self._accounts(principal,'nte'):
            if context is not None and context.get('user_id') is None:
                context.update(user_id=principal.user_id,binding_revision=self._binding_revision(identity))
            self._capture_scope(context,scope)
            roles=self._snapshot(row,scope,'roles',context,cache)
            payload=roles.payload if roles is not None else None
            entries=payload.get('entries') if isinstance(payload,dict) else payload
            names.update(str(e['name']) for e in entries or [] if isinstance(e,dict) and e.get('name'))
        if not names:return snapshot
        return QueryResult({**snapshot.payload,'owned_role_names':sorted(names)},snapshot.fetched_at,snapshot.state,snapshot.complete)

    def _guide_match(self, identity, guide, context):
        """Return only public guide choices, never the roster itself."""
        if self.query_service is None:
            return None
        from game_assistant.guide_fit import guide_fit
        game = guide['game']
        try:
            principal = self.bindings.resolve_qq_identity(identity)
            for row, scope in self._accounts(principal, game, metadata_only=True):
                if row['provider'] == 'hypergryph':
                    continue
                snapshot = self._snapshot(row, scope, 'roles', None)
                if not snapshot or snapshot.state not in ('ok', 'success'):
                    continue
                entries = view.role_entries(game, snapshot.payload, row['provider'])
                if game == 'endfield':
                    entries = [dict(entry) for entry in entries]
                    matches = [e for e in entries if e.get('name') == guide.get('name')]
                    if len(matches) == 1:
                        detail = self._endfield_operator_snapshot(scope, matches[0].get('id'))
                        if detail and detail.state == 'ok' and detail.payload.get('weapon'):
                            matches[0]['weapon'] = detail.payload['weapon']
                if game == 'wuthering_waves':
                    entries = [dict(entry) for entry in entries]
                    private = getattr(self.query_service,'private',None)
                    observed = {}
                    if private is not None and getattr(private,'private_root',None) is not None:
                        from game_assistant.private_data import scope_directory
                        path = scope_directory(private.private_root,scope)/'wuwa_history'/'ledger.sqlite3'
                        if path.is_file():
                            observed = private.ledger(scope,'wuwa_history').guide_weapons(scope)
                    for entry in entries:
                        role_id = str(entry.get('role_id'))
                        if role_id in observed:
                            entry['weapon_name'] = observed[role_id]
                        elif role_id == str(guide['id']) and not observed:
                            detail = self._role_detail_snapshot(scope, entry['role_id'])
                            if detail:
                                entry['weapon_data'] = detail.payload.get('weapon_data')
                fit = guide_fit(game, guide, entries)
                if fit and context is not None:
                    self._capture_scope(context, scope)
                    context.update(user_id=principal.user_id, binding_revision=self._binding_revision(identity))
                return fit
        except (QqBindingError, AccountNotFoundError, CredentialStoreError, PermissionError, ValueError):
            return None

    def _draw_plan(self, selected, game, context, command, page, pool, pulls):
        """抽卡规划 and 试抽. 概率 and 决策 are former words for the first: the pool and number they name fill its chart."""
        from game_assistant.draw_plans import PROVIDERS, read_scoped_plan
        from . import draw_decision
        scope = next((scope for row, scope in selected if row['provider'] == PROVIDERS[game]), None)
        kind = 'trial' if command == 'draw_sim' else 'plan'
        # A trial is only chance: it needs nobody's account, and starts from a saved plan where there is one.
        if scope is None and kind == 'plan':
            return tips.needs_grant(game, ('hypergryph',), '终末地 抽卡规划', '抽卡规划要用鹰角通行证的授权')
        if scope is not None:
            self._capture_scope(context, scope)
        plan = read_scoped_plan(self.query_service.snapshots, scope, game) if scope is not None else None
        name = GAME_NAMES[game]
        if plan is None and pulls is None and kind == 'plan':
            return tips.tip(game, '还没有抽卡规划', '默认角色没有保存过资源和目标', steps=(tips.SITE, f'在{name}的抽卡页填写资源和目标', f'回到这里发 `{name} 抽卡规划`'))
        make, tell = (draw_decision.trial_content, draw_decision.trial_document) if kind == 'trial' else (draw_decision.plan_content, draw_decision.plan_document)
        try:
            content = make(game, plan, self.clock(), pool=pool, pulls=pulls)
        except ValueError as error:
            if str(error) != 'invalid pulls':
                raise
            return draw_decision.invalid_pulls(game, '试抽' if kind == 'trial' else '概率')
        if content is None:
            return tips.tip(game, '现在够抽 0 次', '按填的资源一次也抽不了，写上次数就能试', lines=((f'{name} 试抽 60', '模拟 60 抽'), (f'{name} 抽卡规划', '够抽多少次，抽到目标的概率')))
        # Only what is shown takes part in the fingerprint of the picture, never the balances.
        self._capture_snapshot(context, scope, kind, QueryResult(content, None, 'ok', True))
        if context is not None and kind in shared_view.SHEET_KINDS:
            context['render_snapshot'] = shared_view.draw_snapshot(kind, game, content, self.clock(), page, command=context['next_command'])
        return tell(game, content)

    def _pulls(self, selected, game, context, cache, page, pool):
        """抽卡, and 保底 with the pool it names at the top."""
        from game_assistant.draw_plans import PROVIDERS, read_scoped_plan
        from . import pull_sheet
        name=GAME_NAMES[game]
        found=next((item for item in selected if item[0]['provider']==PROVIDERS[game]),None)
        if found is None:return tips.needs_grant('endfield',('hypergryph',),'终末地 抽卡','寻访记录要用鹰角通行证的授权')
        row,scope=found
        self._capture_scope(context,scope)
        try:
            source=self._snapshot(row,scope,'gacha',context,cache)
            ledger=self._ledger_snapshot(scope,game) if game=='nte' else source
        except (OSError,sqlite3.Error):return tips.unavailable(game,reason='读取抽卡记录时出错')
        if game=='nte' and ledger is not None:self._capture_snapshot(context,scope,'gacha_ledger',ledger)
        community=source if game=='nte' else None
        snapshots=getattr(self.query_service,'snapshots',None)
        plan=read_scoped_plan(snapshots,scope,game) if snapshots is not None else None
        content=pull_sheet.pull_content(game,self.clock(),ledger=ledger,community=community,plan=plan,kind=pool or 'limited')
        if content is None:
            if source is not None and source.payload is None and source.state=='auth_expired':return tips.expired(game,[row['provider']],self._since(source.fetched_at))
            if game!='wuthering_waves' and ledger is not None and view.obj(ledger.payload).get('total',view.obj(ledger.payload).get('total_records'))==0:
                return tips.tip(game,'没有抽卡记录','记录还没有同步完' if ledger.complete is False or view.obj(ledger.payload).get('complete') is False else '读到的记录是空的',lines=((f'刷新 {name}','重新读取，再查一次'),(f'{name} 抽卡规划','够抽多少次，抽到目标的概率')))
            if game=='wuthering_waves':
                return tips.tip(game,'还没有抽卡记录','导入以后才能看出货和已垫抽数',steps=(tips.SITE,f'在{name}的抽卡页导入抽卡记录',f'回到这里发 `{name} 抽卡`'))
            return self._no_data(game,'寻访记录' if game=='endfield' else '抽卡记录')
        self._capture_snapshot(context,scope,'pulls',QueryResult(content,None,'ok',None))
        if context is not None:
            if 'pulls' in shared_view.SHEET_KINDS:
                context['render_snapshot']=shared_view.draw_snapshot('pulls',game,content,self.clock(),page,command=context['next_command'])
            elif game=='endfield':
                from game_assistant.endfield_reports import build_gacha_report
                context['shared_notices']=[]
                self._panel(context,row,'gacha',QueryResult({**view.obj(ledger.payload),'report':build_gacha_report(ledger.payload)},ledger.fetched_at,ledger.state,ledger.complete))
            else:context['render_snapshot']=shared_view.gacha_snapshot(game,source or QueryResult(None,None,'never',None),self.clock(),page,ledger=ledger if game=='nte' else None)
        return pull_sheet.pull_document(game,content)

    def _ledger_snapshot(self, scope, game):
        """Read only an existing scoped shard; missing files never get initialized."""
        private=getattr(self.query_service,'private',None)
        kind={'wuthering_waves':'wuwa_gacha','nte':'nte','endfield':'endfield_gacha'}[game]
        if private is None:return None
        root=getattr(private,'private_root',None)
        if root is not None:
            from game_assistant.private_data import scope_directory
            if not (scope_directory(root,scope)/kind/'ledger.sqlite3').is_file():return None
        ledger=private.ledger(scope,kind)
        payload=ledger.summary(scope)
        if hasattr(payload,'model_dump'):payload=payload.model_dump(mode='json')
        data=view.obj(payload)
        coverage=view.obj(data.get('coverage'))
        times=[pool.get('last_sync_at') for pool in view.rows(data.get('pools')) if isinstance(pool.get('last_sync_at'),str)]
        fetched=coverage.get('imported_at') or max(times,default=None)
        complete=data.get('complete') if type(data.get('complete')) is bool else coverage.get('complete')
        return QueryResult(payload,fetched,'ok',complete if type(complete) is bool else None)

    def _role_detail_snapshot(self, scope, character_id):
        private=getattr(self.query_service,'private',None)
        if private is None or character_id is None:return None
        root=getattr(private,'private_root',None)
        if root is not None:
            from game_assistant.private_data import scope_directory
            if not (scope_directory(root,scope)/'wuwa_history'/'ledger.sqlite3').is_file():return None
        # This role's latest observation only (indexed by subject); no upstream lookup or arbitrary SQL.
        history=private.ledger(scope,'wuwa_history').read(scope,'role_detail',1,0,subject=str(character_id))
        found=next((item for item in view.rows(view.obj(history).get('items'))
                    if str(item.get('subject'))==str(character_id)),None)
        if found is None:return None
        payload=view.obj(found.get('payload'))
        if str(payload.get('character_id'))!=str(character_id):return None
        return QueryResult(view.obj(payload.get('data')),found.get('observed_at') or found.get('source_at') or found.get('archived_at'),
                           'ok',False)

    def _endfield_operator_snapshot(self,scope,char_id):
        private=getattr(self.query_service,'private',None)
        reader=getattr(private,'cached_skland_operator',None)
        if reader is None or not isinstance(char_id,str) or not char_id:
            return None
        cached=reader(scope,char_id)
        if not isinstance(cached,dict):
            return None
        operator=cached.get('operator')
        if operator is not None and (not isinstance(operator,dict) or operator.get('id')!=char_id):
            return None
        state='error' if cached.get('stale') or cached.get('error') or operator is None else 'ok'
        return QueryResult(operator,cached.get('fetched_at'),state,None)

    def _snapshot(self,row,scope,cap,context,cache=None):
        game,provider=row['game'],row['provider']
        caps=self.query_service.capabilities(scope)
        # Skland account snapshots contain observed subviews; no extra fetch.
        embedded=provider=='skland' and cap in ('roles','stamina','exploration','progress') and 'account' in caps
        actual='account' if embedded else cap
        if cap=='gacha' and provider!='skland' and game!='nte':
            ledger=self._ledger_snapshot(scope,game)
            if ledger is not None:
                if game=='endfield':
                    # The ledger's successful scan times are independent of
                    # the latest poll attempt. Preserve a known failed poll,
                    # and do not invent success when status was never observed.
                    source=self.query_service.read(scope,cap) if cap in caps else None
                    ledger=QueryResult(ledger.payload,ledger.fetched_at,source.state if source else 'unknown',ledger.complete)
                self._capture_snapshot(context,scope,cap,ledger)
                return ledger
            if cap not in caps and game=='wuthering_waves':
                snapshot=QueryResult({'state':'need_import'},None,'never',False)
                self._capture_snapshot(context,scope,cap,snapshot)
                return snapshot
        if actual not in caps:return None
        key=(scope.account_id,scope.role_id,actual)
        if cache is not None and key in cache:snapshot=cache[key]
        else:
            snapshot=self.query_service.read(scope,actual)
            if cache is not None:cache[key]=snapshot
        self._capture_snapshot(context,scope,actual,snapshot)
        if embedded and cap=='stamina':
            snapshot=QueryResult(view.obj(snapshot.payload).get('stamina'),snapshot.fetched_at,snapshot.state,snapshot.complete)
        return snapshot

    def _endfield_challenge_document(self,selected,context):
        if context is not None:context['shared_notices']=[]
        from game_assistant.endfield_challenges import challenge_reports
        from . import endfield_sheet
        from .endfield_presentation import challenge_image_reports
        selected=[item for item in selected if item[0]['provider']=='skland']
        if not selected:
            return tips.needs_grant('endfield',('skland',),'终末地 挑战','挑战记录要用森空岛的授权')
        row,scope=selected[0]
        self._capture_scope(context,scope)
        # The scheduler's same-grant combat snapshot; a failed latest poll marks every kind stale.
        cached=self.query_service.read(scope,'combat') if 'combat' in self.query_service.capabilities(scope) else None
        reports=challenge_reports(cached.payload if cached else None,stale=bool(cached and cached.state in ('error','auth_expired')))
        for report in reports:
            kind=report['kind']
            snapshot=QueryResult(report,report['fetched_at'],
                'error' if report['stale'] else 'ok' if report['available'] else 'never',None)
            self._capture_snapshot(context,scope,'challenge:'+kind,snapshot)
        # The picture keeps each kind's latest records (pixel limit); the website keeps all.
        try:events=self.public.read('endfield','events') if self.public is not None else None
        except (AccountNotFoundError,HTTPException,ValueError,RuntimeError,OSError):events=None
        content=endfield_sheet.challenge_content(reports,self.clock(),events=events.payload if events is not None else None,expired=cached is not None and cached.state=='auth_expired')
        if content is None:
            if cached is not None and cached.state=='auth_expired':return tips.expired('endfield',['skland'],self._since(cached.fetched_at))
            if any(report['stale'] for report in reports):return tips.unavailable('endfield','挑战读取失败','最近一次读取失败，以前也没有读到过')
            return self._no_data('endfield','挑战的数据')
        shown,notices=challenge_image_reports(reports)
        observation=QueryResult({'reports':shown},max((r['fetched_at'] for r in reports if r['fetched_at']),default=None),
            'error' if any(r['stale'] for r in reports) else 'ok',None)
        if context is not None and 'challenges' not in shared_view.SHEET_KINDS:context['panel_notices']+=notices
        return self._report(context,row,'challenges',content,endfield_sheet.challenge_document,'combat',observation)

    def _report(self,context,row,kind,content,document,cap,snapshot):
        """The text of one of the pictures of report_sheet; its picture, or the former panel, goes into the context."""
        if context is not None and kind in shared_view.SHEET_KINDS:
            context['render_snapshot']=shared_view.report_snapshot(kind,row['game'],content,self.clock(),context['page'],command=context['next_command'])
        else:self._panel(context,row,cap,snapshot)
        return document(content)

    def _read_events(self,games,context):
        """{game: public events}, with the pictures of their notices when a picture is wanted."""
        snapshots={}
        for current in games:
            try:
                snapshot=self.public.read(current,'events') if self.public is not None else QueryResult(None,None,'never',None)
            except (AccountNotFoundError,HTTPException,ValueError,RuntimeError,OSError):snapshot=QueryResult(None,None,'error',None)
            self._capture_snapshot(context,None,current+':events',snapshot)
            if context is not None:
                try:
                    news=self.public.read(current,'news') if self.public is not None else QueryResult(None,None,'never',None)
                except (AccountNotFoundError,HTTPException,ValueError,RuntimeError,OSError):news=QueryResult(None,None,'error',None)
                self._capture_snapshot(context,None,current+':news',news)
                snapshot=shared_view.events_with_artwork(snapshot,news,current)
            snapshots[current]=snapshot
        return snapshots

    def _public_events(self,games,command,context,page=1):
        from .event_views import event_document
        snapshots=self._read_events(games,context)
        if context is not None:
            context['render_snapshot']=shared_view.calendar_snapshot(snapshots,self.clock(),page) if command=='calendar' else shared_view.filtered_events_snapshot(snapshots,command,self.clock(),page)
        return event_document(command,snapshots,now=self.clock(),asset_cache=self.asset_cache)

    def _news(self,games,context,page):
        """The newest official articles of these games; nobody's account is read."""
        from . import news
        snapshots={}
        for game in games:
            try:snapshot=self.public.read(game,'news') if self.public is not None else QueryResult(None,None,'never',None)
            except (AccountNotFoundError,HTTPException,ValueError,RuntimeError,OSError):snapshot=QueryResult(None,None,'error',None)
            self._capture_snapshot(context,None,game+':news',snapshot)
            snapshots[game]=snapshot
        content=news.content(snapshots)
        if context is not None and 'news' in shared_view.SHEET_KINDS:context['render_snapshot']=shared_view.news_snapshot(content,self.clock(),page)
        return news.document(content,self.clock())

    def _grant_state(self,row,scope):
        """(状态, newest successful reading) of one working authorization, from what the scheduler recorded."""
        from . import account_view as accounts
        capabilities=row.get('capabilities') or []
        states=[self.query_service.status(scope,capability) for capability in capabilities]
        if row['provider']=='hypergryph':
            ledger=self._ledger_snapshot(scope,row['game'])
            if ledger is not None and ledger.fetched_at:states.append({'state':'ok','last_success_at':ledger.fetched_at})
        found={state['state'] for state in states}
        read=max((state['last_success_at'] for state in states if state.get('last_success_at')),default=None)
        return accounts.EXPIRED if 'auth_expired' in found else accounts.FAILED if 'error' in found and not found-{'error','never'} else accounts.FINE,read

    def _account(self,principal,identity,context,page):
        from . import account_view as accounts
        known=[row for row in self.query_service.list_accounts(principal) if row['game'] in GAME_NAMES and row['provider'] in tips.SOURCES]
        working={(row['game'],row['provider']) for row in known if row['state']=='active'}
        # An authorization that was taken back says nothing once the same source has another.
        known=[row for row in known if row['state']!='revoked' or (row['game'],row['provider']) not in working]
        rows=[]
        for row in known:
            pair=(row['game'],row['provider']);several=sum((other['game'],other['provider'])==pair for other in known)>1
            options=dict(default=bool(several and row['is_default']),capabilities=row.get('capabilities') or [],now=self.clock())
            if row['state']!='active' or not row['roles'] or row.get('query_state')=='credential_unavailable':
                status=accounts.CANCELLED if row['state']=='revoked' else accounts.UNREADABLE
                rows.append(accounts.grant(*pair,status=status,**options));continue
            role=min(row['roles'],key=lambda role:(not bool(role['is_default']),role['role_id']))
            scope=self.query_service.accounts.require_scope(principal,row['account_id'],role['role_id'])
            self._capture_scope(context,scope)
            status,read=self._grant_state(row,scope)
            account=self.query_service.read(scope,'account') if 'account' in options['capabilities'] else None
            shown=view.obj(account.payload) if account is not None else {}
            if row['provider']=='skland':shown={'nickname':view.obj(shown.get('base')).get('name'),'level':view.obj(shown.get('base')).get('level')}
            rows.append(accounts.grant(*pair,status=status,account=shown,read=read or (account.fetched_at if account is not None else None),**options))
        content=accounts.clean(accounts.content(rows,[(row['game'],row['provider']) for row in known],identity.scene))
        if not self._sends_address:content['steps']=tips.steps_without_address(content['steps'])
        self._capture_snapshot(context,None,'account_page',QueryResult(content,None,'ok',None))
        if context is not None and 'account' in shared_view.SHEET_KINDS:context['render_snapshot']=shared_view.account_snapshot(content,self.clock(),page)
        return accounts.document(content)

    def _since(self,value):
        """A time as a notice writes it: 20:27, or with its day when that is not today."""
        from .event_views import moment
        from .overview import _when
        stamp=moment(value)
        return '' if stamp is None else _when(stamp,self.clock()).replace('今天 ','')

    def _refresh(self,game,selected,context):
        """Ask for a new reading of every source of a game, and say only what happened."""
        from .account_view import GAME_SOURCES, words
        selected=sorted(selected,key=lambda item:GAME_SOURCES[game].index(item[0]['provider']))
        name=GAME_NAMES[game];rows=[];expired=[];times=[];queued=False
        for row,scope in selected:
            self._capture_scope(context,scope)
            capabilities=self.query_service.capabilities(scope);provider=row['provider'];states=set()
            for capability in capabilities:
                try:states.add(self.query_service.request_refresh(scope,capability).state)
                except HTTPException as error:
                    if error.detail!='authorization_expired':raise
                    states.add('expired')
            text='、'.join(words(game,provider,capabilities))
            if 'expired' in states:
                expired.append(provider);times.append(self.query_service.read(scope,capabilities[0]).fetched_at)
                rows.append((tips.SOURCES[provider],text,'授权过期',True))
            else:
                queued=queued or 'queued' in states
                rows.append((tips.SOURCES[provider],text,'排队中' if 'queued' in states else '已在排队' if states else '不能刷新',not states))
        if len(expired)==len(selected):return tips.expired(game,expired,self._since(max(filter(None,times),default=None)))
        if all(row[2] in ('不能刷新','授权过期') for row in rows):return tips.unavailable(game,'没有可以刷新的数据','这些授权没有可以重新读取的数据')
        return tips.tip(game,'已开始刷新' if queued else '已经在排队',f'完成后发 {name} 查看',look='refresh',rows=rows,
                        footer='重复发送不会加快。刷新完成前，查到的还是上次的数据。'+('授权过期的要先到网站重新登录。' if expired else ''))

    def owns_role(self,identity,game,name):
        """Whether this bound sender's cached roster has a character of exactly this name."""
        from game_assistant.character_search import normalize_search
        if self.query_service is None:return False
        try:
            for row,scope in self._accounts(self.bindings.resolve_qq_identity(identity),game):
                snapshot=None if row['provider']=='hypergryph' else self._snapshot(row,scope,'roles',None)
                if snapshot is not None and any(normalize_search(entry.get('name'))==normalize_search(name)
                        for entry in view.role_entries(game,snapshot.payload,row['provider']) if entry.get('name')):return True
        except (QqBindingError,AccountNotFoundError,CredentialStoreError,HTTPException,PermissionError,ValueError):pass
        return False

    def _overview_card(self,game,selected,events,context,cache,*,full=False):
        """What 我的 shows of one game, from what is already cached. ``events`` are the game's public ones.

        ``full`` adds what only the picture of one game has."""
        from game_assistant.draw_plans import PROVIDERS, read_scoped_plan
        from . import overview
        card={'game_id':game};sources={row['provider']:(row,scope) for row,scope in selected}
        for _,scope in selected:self._capture_scope(context,scope)
        row,scope=sources.get('skland') or selected[0]
        account=self._snapshot(row,scope,'account',context,cache)
        def part(capability,snapshot,payload):
            card[capability]=shared_view.metadata(snapshot,payload)
        if row['provider']=='skland':
            account=account or QueryResult(None,None,'never',None)
            data=view.obj(account.payload);base=view.obj(data.get('base'))
            part('account',account,{'nickname':base.get('name'),'level':base.get('level')} if base else None)
            part('stamina',account,{'schema_version':1,**data['stamina']} if isinstance(data.get('stamina'),dict) else None)
            part('progress',account,{'items':data['progress']} if isinstance(data.get('progress'),list) else None)
            from game_assistant.endfield_challenges import challenge_reports
            stored=self.query_service.read(scope,'combat') if 'combat' in self.query_service.capabilities(scope) else None
            war,monument,crisis=challenge_reports(stored.payload if stored else None,stale=bool(stored and stored.state in ('error','auth_expired')))
            record=overview.war_record(war,events.payload if events is not None else None,self.clock())
            if record is not None:
                challenge=overview.challenge_result(war,record)
                self._capture_snapshot(context,scope,'challenge:war',challenge)
                part('challenge',challenge,record)
            highest=crisis['summary'].get('highest')
            for name,report,found in (('monument',monument,overview.monument_record(monument,self.clock())),('crisis',crisis,None if highest is None else {'highest':highest})):
                if full and found is not None:
                    challenge=overview.challenge_result(report,found)
                    self._capture_snapshot(context,scope,'challenge:'+name,challenge)
                    part(name,challenge,found)
        else:
            if account is not None:part('account',account,view.obj(account.payload) or None)
            if game!='endfield':
                stamina=self._snapshot(row,scope,'stamina',context,cache) or QueryResult(None,None,'never',None)
                part('stamina',stamina,view.obj(stamina.payload) or None)
            if game=='wuthering_waves':
                progress=self._snapshot(row,scope,'progress',context,cache)
                if progress is not None:part('progress',progress,progress.payload if isinstance(progress.payload,list) else None)
        if game=='endfield':
            from .public_asset_catalog import CATALOG
            card['portrait_url']=CATALOG['games'][game]['portrait'].get('伊冯')
        owner=sources.get(PROVIDERS[game]);ledger=plan=None;failed=False
        if owner is not None:
            try:ledger=self._ledger_snapshot(owner[1],game)
            except (OSError,ValueError,PermissionError,sqlite3.Error):failed=True
            snapshots=getattr(self.query_service,'snapshots',None)
            if snapshots is not None:plan=read_scoped_plan(snapshots,owner[1],game)
            if ledger is not None:self._capture_snapshot(context,owner[1],'gacha',ledger)
        draws=[overview.draw_facts(game,ledger,plan,self.clock(),kind,access=owner is not None,failed=failed) for kind in (overview.POOLS[game] if full else ('limited',))]
        card['draw']=draws[0]
        if full:card['draws']=draws
        if owner is not None:self._capture_snapshot(context,owner[1],'overview_draw',QueryResult(draws,None,'ok',None))
        return overview.clean_card(card)

    def _overview(self,principal,context,page):
        from . import overview
        states={}
        for row in self.query_service.accounts.list_accounts(principal):states.setdefault(row['game'],[]).append(row['state'])
        selected={game:self._accounts(principal,game) for game in GAME_NAMES}
        missing=[{'game_id':game,'reason':'inactive' if states.get(game) else 'none'} for game in GAME_NAMES if not selected[game]]
        games=[game for game in GAME_NAMES if selected[game]]
        if not games:return self._no_grants(states,'我的')
        cache={};events=self._read_events(games,context)
        cards=[self._overview_card(game,selected[game],events[game],context,cache) for game in games]
        snapshot,picked=shared_view.overview_snapshot(cards,missing,events,self.clock(),page)
        if context is not None and 'overview' in shared_view.SHEET_KINDS:context['render_snapshot']=snapshot
        return overview.overview_document(cards,missing,events,picked,self.clock())

    def _summary(self,game,selected,context,page):
        """The picture of one game: 我的 for it alone, with everything that has room there."""
        from . import overview
        events=self._read_events([game],context)
        card=self._overview_card(game,selected,events[game],context,{},full=True)
        snapshot,picked=shared_view.overview_snapshot([card],[],events,self.clock(),page,game=game)
        if context is not None and 'summary' in shared_view.SHEET_KINDS:context['render_snapshot']=snapshot
        return overview.summary_document(card,events,picked,self.clock())

    @staticmethod
    def _no_grants(states,command):
        """Nothing of any game can be read. ``states`` are those of the authorizations there are, by game."""
        if any(states.values()):
            return tips.tip(None,'授权都用不了','原来的授权已取消或读不出来',look='expired',steps=(tips.SITE,'在账号页重新登录要查的游戏',f'回到这里发 `{command}`'))
        return tips.tip(None,'还没有授权','授权以后才能查自己的数据',steps=(tips.SITE,'在账号页授权要查的游戏',f'回到这里发 `{command}`'))

    def _no_grant(self,principal,game,command):
        """Why nothing of this game can be read: never authorized, or no longer."""
        from .account_view import GAME_SOURCES
        found=[row['provider'] for row in self.query_service.accounts.list_accounts(principal) if row['game']==game and row['state']!='revoked']
        return tips.expired(game,list(dict.fromkeys(found))) if found else tips.needs_grant(game,GAME_SOURCES[game],command)

    def _endfield_document(self, selected, command, context, cache, role_name=None, page=1):
        """One picture of one source; the two sources are never joined."""
        from . import endfield_presentation as endfield
        # Shared website components carry their own coverage/state text. Legacy
        # text-card image budgets must never describe this complete Vue image.
        if context is not None:context['shared_notices']=[]
        account_commands = ('roles','exploration','ship','honor')
        if command in account_commands:
            selected = [item for item in selected if item[0]['provider']=='skland']
            if not selected:
                return tips.needs_grant('endfield',('skland',),'账号','这些内容要用森空岛的授权')
        for row,scope in selected:
            self._capture_scope(context,scope)
            if row['provider']=='skland':
                snapshot=self._snapshot(row,scope,'account',context,cache)
                if snapshot is None:
                    return self._no_data('endfield','森空岛的数据')
                if snapshot.payload is None and snapshot.state=='auth_expired':return tips.expired('endfield',['skland'],self._since(snapshot.fetched_at))
                from game_assistant.endfield_reports import build_endfield_report
                raw=view.obj(snapshot.payload)
                projected=QueryResult({**raw,'report':build_endfield_report(raw,fetched_at=snapshot.fetched_at)},
                    snapshot.fetched_at,snapshot.state,snapshot.complete)
                if command=='roles' and role_name is not None:
                    if snapshot.payload is None:return self._no_data('endfield','干员')
                    matches=[entry for entry in view.role_entries('endfield',snapshot.payload,'skland') if entry.get('name')==role_name]
                    detail=None
                    if len(matches)==1:
                        detail=self._endfield_operator_snapshot(scope,matches[0].get('id'))
                        if detail is not None:self._capture_snapshot(context,scope,'operator_detail',detail)
                    if len(matches)==1:
                        basic=matches[0]
                        operator={**view.obj(detail.payload if detail is not None else basic)}
                        for key in ('id','name','char_id','level','rarity','potential','evolve_phase','profession','property','avatar_url','obtained_at'):
                            if key in basic:operator[key]=basic[key]
                        selected_profile={**raw,'operators':[basic]}
                        data={**selected_profile,'report':build_endfield_report(selected_profile,fetched_at=snapshot.fetched_at),
                              'operator_detail':operator,'operator_detail_id':str(basic.get('id') or ''),
                              'operator_fetched_at':detail.fetched_at if detail is not None else None,
                              'operator_stale':detail.state not in ('ok','success') if detail is not None else False}
                        if context is not None and 'role' in shared_view.SHEET_KINDS:
                            seen=detail is not None and detail.payload is not None
                            self._character(context,'endfield',operator,role_sheet.meta(snapshot),page,observed=role_sheet.meta(detail) if seen else None)
                        else:self._panel(context,row,'operator_detail',QueryResult(data,snapshot.fetched_at,snapshot.state,snapshot.complete))
                    return endfield.operator_document(snapshot,role_name,self.asset_cache,detail=detail,now=self.clock())
                if command=='roles' and snapshot.payload is None:return self._no_data('endfield','干员')
                if command=='roles' and context is not None and 'roster' in shared_view.SHEET_KINDS:
                    self._roster(context,'endfield',view.role_entries('endfield',snapshot.payload,'skland'),snapshot,page)
                elif command=='roles':self._panel(context,row,command,projected)
                if command=='roles':return endfield.training_document(snapshot,self.asset_cache)
                from . import endfield_sheet
                kind,make,tell,what={'exploration':('regions',endfield_sheet.region_content,endfield_sheet.region_document,'地区'),
                                     'ship':('ship',endfield_sheet.ship_content,endfield_sheet.ship_document,'帝江号的舱室'),
                                     'honor':('medals',endfield_sheet.medal_content,endfield_sheet.medal_document,'奖章')}[command]
                content=make(snapshot,self.clock())
                if content is None:return self._no_data('endfield',what)
                return self._report(context,row,kind,content,tell,command,projected)

    def _character(self,context,game,entry,source,page,*,detail=None,observed=None):
        """Put the picture of one character into the context; its last line names the guide there is, if any."""
        from .guides import guide_name
        content=role_sheet.role_content(game,entry,source,detail=detail,observed=observed,guide=guide_name(game,entry,self.guides))
        context['render_snapshot']=shared_view.character_snapshot(game,content,self.clock(),page,command=context['next_command'])

    def _roster(self,context,game,entries,snapshot,page):
        context['render_snapshot']=shared_view.roster_snapshot(game,role_sheet.roster_content(game,entries,role_sheet.meta(snapshot)),self.clock(),page)

    def _broken(self,principal,game):
        """The sources of a game whose authorization cannot be used; all of them when that cannot be told."""
        from .account_view import GAME_SOURCES
        try:rows=self.query_service.list_accounts(principal)
        except (AccountNotFoundError,CredentialStoreError):rows=[]
        found={row['provider'] for row in rows if row['game']==game and (row['state']!='active' or row.get('query_state'))}
        return [provider for provider in GAME_SOURCES[game] if provider in found] or GAME_SOURCES[game]

    def _no_data(self,game,what):
        name=GAME_NAMES[game]
        return tips.tip(game,'还没有数据',f'还没有读到{what}',lines=((f'刷新 {name}','重新读取，再查一次'),('账号','看授权是不是过期了')))

    def query(self,identity,command,game=None,*,image_context=None,role_name=None,page=1,retired=None,pool=None,pulls=None):
        context=image_context
        read_cache={}
        labels={'help':'帮助','status':'状态','overview':'我的','summary':'总览','roles':'角色',
                'exploration':'探索','combat':'挑战','progress':'进度','gacha':'抽卡','draw_plan':'规划','calendar':'日历','news':'公告','events':'活动',
                'recent_events':'近期活动','refresh':'刷新','resources':'资源','realestate':'房产','vehicles':'车辆','teams':'队伍',
                'ship':'帝江号','honor':'光荣之路','guide':'攻略','retired':'帮助',**DRAW_COMMANDS}
        continuation=(GAME_NAMES[game]+' ' if game is not None and command not in ('overview','status','help') else '')+labels.get(command,command)
        if role_name is not None:continuation+=' '+role_name
        if pool is not None:continuation+=' '+next(label for label,key in DRAW_POOLS.items() if key==pool)
        if pulls is not None:continuation+=' '+str(pulls)
        if context is not None:
            context.update(grants=[],grant_ids={},snapshots=[],fingerprints=[],user_id=None,panels=[],panel_notices=[],shared_required=True,page=page,
                           next_command=continuation)
        reply=lambda card:self._reply(card,page,context)
        if command=='retired':
            # Fixed notice only: no binding, account or public-source read.
            return reply(tips.retired(game,re.search('「(.+?)」',retired_reply(retired,game))[1]))
        if command=='help':
            if context is not None and 'help' in shared_view.SHEET_KINDS:context['render_snapshot']=shared_view.help_snapshot(self.clock(),page)
            return reply(view.help_document())
        if command=='guide':
            from .guides import reply as guide_reply
            card,snapshot=guide_reply(game,role_name,self.clock(),page,sources=self.guides,
                                      match=lambda row:self._guide_match(identity,row,context))
            if context is not None:context['render_snapshot']=snapshot
            self._capture_snapshot(context,None,'guides',QueryResult(snapshot['display_data'] if snapshot is not None else card.content,None,'ok',None))
            return reply(card)
        if command=='dashboard':
            value=self.dashboard_url if self._sends_address else '网站网址尚未启用；请通过已保存的网站入口查看。'
            return {'text':safe_text(value,urls_approved=self.urls_approved)}
        if command in ('calendar','events','recent_events') and game is not None:
            return reply(self._public_events([game],command,context,page))
        if command=='news':return reply(self._news([game] if game else list(GAME_NAMES),context,page))
        if command=='teams' and game=='nte':
            # Public official recommendations must not be read through an
            # account capability list, which excludes PUBLIC_CAPABILITIES.
            if self.public is None:
                return reply(tips.tip(game,'还没有官方配队','还没有读到官方推荐的队伍',lines=(('异环 角色','自己的全部角色'),('帮助','全部指令'))))
            try:
                snapshot=self.public.read(game,'teams')
                self._capture_snapshot(context,None,game+':teams',snapshot)
                snapshot=self._with_owned_team_roles(identity,snapshot,context,read_cache)
                from . import nte_sheet
                content=nte_sheet.team_content(snapshot,self.clock(),guides=self.guides)
                if content is None:return reply(self._no_data(game,'官方推荐的队伍'))
                if not content['rows']:
                    return reply(tips.tip(game,'没有对得上的官方配队','官方推荐的队伍里没有你已有的角色',lines=(('异环 角色','自己的全部角色'),('异环 早雾 攻略','单个角色的加点和弧盘'))))
                return reply(self._report(context,{'game':game,'provider':'public'},'teams',content,nte_sheet.team_document,'teams',snapshot))
            except AccountNotFoundError:
                return reply(tips.unavailable(game,reason='读取官方配队时出错'))
        try:
            principal=self.bindings.resolve_qq_identity(identity)
        except QqBindingError:
            if command=='draw_sim' and game in GAME_NAMES:return reply(self._draw_plan((),game,context,command,page,pool,pulls))
            return reply(tips.unbound(identity.scene))
        if context is not None:
            context.update(user_id=principal.user_id,binding_revision=self._binding_revision(identity))
        if self.query_service is None:return reply(tips.unavailable(game,reason='网站的账号服务没有开启'))
        try:
            if command in ('calendar','events','recent_events'):
                games=[]
                for current in GAME_NAMES:
                    accounts=self._accounts(principal,current)
                    if accounts:
                        games.append(current)
                        for _,scope in accounts:self._capture_scope(context,scope)
                if not games:return reply(tips.tip(None,'还没有授权','三款一起看要先授权游戏',lines=[(name+' 日历','不授权也能看') for name in GAME_NAMES.values()]))
                return reply(self._public_events(games,command,context,page))
            if command=='status':
                return reply(self._account(principal,identity,context,page))
            if command=='overview':return reply(self._overview(principal,context,page))
            if game is None or game not in GAME_NAMES:return reply(view.help_document())
            challenge=game=='endfield' and command=='combat'
            planning=command in ('draw_plan','draw_odds','draw_sim','draw_decision')
            selected=self._accounts(principal,game,metadata_only=challenge or planning)
            if not selected and command!='draw_sim':return reply(self._no_grant(principal,game,GAME_NAMES[game] if command=='summary' else continuation))
            if command=='summary':return reply(self._summary(game,selected,context,page))
            if command=='refresh':return reply(self._refresh(game,selected,context))
            if planning:return reply(self._draw_plan(selected,game,context,command,page,pool,pulls))
            if command in ('gacha','draw_pity'):return reply(self._pulls(selected,game,context,read_cache,page,pool))
            if challenge:return reply(self._endfield_challenge_document(selected,context))
            if game=='endfield' and command in ('roles','exploration','ship','honor'):
                return reply(self._endfield_document(selected,command,context,read_cache,role_name,page))
            row,scope=selected[0];cap=command
            self._capture_scope(context,scope)
            snapshot=self._snapshot(row,scope,cap,context,read_cache)
            if snapshot is None:
                return reply(self._no_data(game,view.LABELS.get(command,'这项数据')+'的数据'))
            if snapshot.payload is None and snapshot.state=='auth_expired':return reply(tips.expired(game,[row['provider']],self._since(snapshot.fetched_at)))
            if cap=='roles':
                if snapshot.payload is None:return reply(self._no_data(game,'角色'))
                resolution=view.resolve_role(game,row['provider'],snapshot,role_name) if role_name is not None else None
                card=view.role_card(game,row['provider'],snapshot,role_name,self.asset_cache,resolution=resolution,now=self.clock())
                detail=None
                if game=='wuthering_waves' and role_name is not None and card['kind']=='detail':
                    entry=resolution['entry']
                    detail=self._role_detail_snapshot(scope,entry.get('role_id'))
                    if detail is not None:
                        self._capture_snapshot(context,scope,'role_detail',detail)
                        card['sections']+=view.wuwa_detail_sections(detail.payload,self.asset_cache)
                        card['footer']+=' · 观测时间：'+view.format_time(detail.fetched_at)
                        view.with_image(card,view.image_ref(self.asset_cache,game,'role',entry.get('role_id') or role_name,
                            view.obj(view.obj(detail.payload).get('role')).get('role_icon_url')))
                        card['notices'].append('详情来自网站成功观测缓存；该次观测之后的变化未知。')
                    else:
                        card['notices'].append('详情未采集；请在网站查看该角色后重试。')
                if context is not None:
                    projected=snapshot
                    if game=='nte' and resolution is not None and resolution['status']=='resolved':
                        projected=QueryResult({'schema_version':1,'entries':[resolution['entry']]},snapshot.fetched_at,snapshot.state,snapshot.complete)
                    if resolution is None or resolution['status']=='resolved':
                        from ..assessment_projection import with_assessment
                        assessment_store=getattr(self.query_service,'assessments',None)
                        projected=with_assessment(projected,assessment_store,scope,game) if game=='nte' and resolution is not None else projected
                        detail=with_assessment(detail,assessment_store,scope,game) if game=='wuthering_waves' else detail
                        self._capture_snapshot(context,scope,'assessment',detail if detail is not None else projected)
                        from ..character_search import character_id
                        chosen=character_id(resolution['entry']) if resolution is not None else None
                        if resolution is None and 'roster' in shared_view.SHEET_KINDS:self._roster(context,game,view.role_entries(game,projected.payload),projected,page)
                        elif resolution is not None and 'role' in shared_view.SHEET_KINDS:
                            from ..wuwa_role_detail import role_detail_data
                            reading=role_detail_data(detail.payload,chosen,allow_flat_missing_identity=True) if game=='wuthering_waves' and detail is not None else None
                            self._character(context,game,resolution['entry'] if game=='wuthering_waves' else projected.payload['entries'][0],role_sheet.meta(projected),page,
                                detail=reading,observed=role_sheet.meta(detail) if reading is not None else None)
                        else:context['render_snapshot']=shared_view.role_snapshot(game,projected,self.clock(),page,detail=detail,resolved_id=chosen)
                        if context.get('render_snapshot') is None:
                            self._panel(context,row,cap,projected,resolved=resolution['entry'] if resolution is not None else None)
                return reply(card)
            from . import nte_sheet, wuwa_sheet
            found={('wuthering_waves','exploration'):('lands',wuwa_sheet.land_content,wuwa_sheet.land_document),
                   ('wuthering_waves','combat'):('combat',wuwa_sheet.combat_content,wuwa_sheet.combat_document),
                   ('wuthering_waves','resources'):('income',wuwa_sheet.income_content,wuwa_sheet.income_document),
                   ('nte','exploration'):('areas',nte_sheet.area_content,nte_sheet.area_document),
                   ('nte','progress'):('achievements',nte_sheet.achievement_content,nte_sheet.achievement_document),
                   ('nte','realestate'):('houses',nte_sheet.house_content,nte_sheet.house_document),
                   ('nte','vehicles'):('cars',nte_sheet.car_content,nte_sheet.car_document)}.get((game,cap))
            if found is None:return reply(tips.unavailable(game))
            kind,make,tell=found
            options={}
            if kind=='houses':
                roster=self._snapshot(row,scope,'roles',context,read_cache)
                options['roles']=view.role_entries(game,roster.payload) if roster is not None else ()
            content=make(snapshot,self.clock(),**options)
            if content is None:return reply(self._no_data(game,view.LABELS.get(command,'这项数据')+'的数据'))
            return reply(self._report(context,row,kind,content,tell,cap,snapshot))
        except (AccountNotFoundError,CredentialStoreError):
            if game in GAME_NAMES:return reply(tips.expired(game,self._broken(principal,game)))
            return reply(self._no_grants({'':True},continuation))
        except (HTTPException,PermissionError,ValueError,shared_view.RenderingUnavailable):
            return reply(tips.unavailable(game,'现在刷新不了','提交刷新时出错') if command=='refresh' else tips.unavailable(game))

    async def query_reply(self,identity,command,game=None,*,image_requested=False,budget_seconds=0,role_name=None,page=1,retired=None,pool=None,pulls=None):
        started=time.monotonic()
        deadline=started+max(0,min(10,budget_seconds))
        context={}
        # Fixed codes and numbers only (command/game are validated literals): never names or IDs.
        timing={'command':command,'game':game or 'all'}
        try:
            response=self.query(identity,command,game,image_context=context if image_requested else None,
                                role_name=role_name,page=page,retired=retired,pool=pool,pulls=pulls)
        except RenderingUnavailable:
            # Public projections run before private-account lookup. A rejected
            # full input must not become an HTTP 500 or a truncated image.
            return {'text':'完整内容超出 QQ 图片处理限制或暂时无法生成图片，未截断；请到网站查看。'}
        if not context.get('card'):return response
        if self.render_queue is None or budget_seconds<=0:
            return self._text_fallback(context['card'])
        grants=context['grants'];user_id=context.get('user_id')
        scope=grants[0][0] if grants else AccountScope(user_id or 'public','summary','summary')
        snapshots=context['snapshots']
        payload={'card':context['card'],'scopes':[{'account_id':s.account_id,'role_id':s.role_id,'grant_version':version} for s,version in grants],
                 'snapshot_times':[s.fetched_at for s in snapshots], 'snapshot_fingerprints':context['fingerprints']}
        if context.get('shared_required'):payload['shared_required']=True
        if context.get('render_snapshot') is not None:payload['render_snapshot']=context['render_snapshot']
        if grants:payload['grant_version']=grants[0][1]
        rendered=QueryResult(payload,max((s.fetched_at for s in snapshots if s.fetched_at),default=None),
            'ok' if all(s.state in ('ok','success') for s in snapshots) else 'stale',
            True if snapshots and all(s.complete is True for s in snapshots) else False if any(s.complete is False for s in snapshots) else None)
        timing['query_ms']=elapsed_ms(started)
        if self.asset_cache is not None:
            remaining=max(0,deadline-time.monotonic())
            prefetch_started=time.monotonic()
            try:
                refs=[self.asset_cache.register_url(url,**mode_options(mode)) for url,mode in shared_view.asset_requests(context['render_snapshot'])] if context.get('render_snapshot') is not None else list(view.asset_refs(context['card']))
                refs=list(dict.fromkeys(ref for ref in refs if ref))
                # The redesigned pictures ask for many. When the browser has to start as well, both happen
                # at once and the wait is shorter: what is still missing follows, and a scene stands in.
                snapshot=context.get('render_snapshot')
                opening=refs and snapshot is not None and snapshot['kind'] in shared_view.SHEET_KINDS and hasattr(self.render_queue,'open_page') and self.render_queue.open_page(snapshot)
                counts=await self.asset_cache.prefetch(refs,budget_seconds=min(COLD_PREFETCH_SECONDS if opening else 5,remaining*0.5))
                if isinstance(counts,dict):timing.update({'prefetch_'+key:value for key,value in counts.items()})
            except Exception:
                # Assets may fail independently; resolved in-memory images remain usable.
                timing['prefetch']='qq_asset_prefetch_failed'
            timing['prefetch_ms']=elapsed_ms(prefetch_started)
        token=RENDER_TIMING.set(timing)
        try:
            png=await self.render_queue.render(scope,rendered,budget_seconds=max(0,deadline-time.monotonic()))
        except Exception:png=None
        finally:RENDER_TIMING.reset(token)
        timing['total_ms']=elapsed_ms(started)
        timing['result']=('image' if isinstance(png,bytes) else str(png) if isinstance(png,RenderingUnavailable)
                          else timing.get('result','qq_render_unavailable'))
        # A fallback is logged where journald keeps it, with the service's memory at that moment.
        failed=timing['result']!='image'
        if failed and (reporter:=getattr(getattr(self.render_queue,'renderer',None),'memory_report',None)) is not None:
            try:timing.update({key:value for key,value in reporter().items() if key not in timing})
            except Exception:pass
        self.last_timing=dict(timing)
        logger.log(logging.WARNING if failed else logging.INFO,'QQ render timing: %s',' '.join(f'{key}={value}' for key,value in timing.items()))
        if user_id is not None:
            try:
                principal=self.bindings.resolve_qq_identity(identity)
                if principal.user_id!=user_id or self._binding_revision(identity)!=context['binding_revision']:
                    raise AccountNotFoundError()
                for referenced,version in grants:
                    checked=self.query_service.accounts.require_scope(principal,referenced.account_id,referenced.role_id)
                    current=self.query_service.accounts.describe(checked)
                    if current['version']!=version or current.get('grant_id')!=context['grant_ids'][referenced]:
                        raise AccountNotFoundError()
            except (QqBindingError,AccountNotFoundError,CredentialStoreError):
                self.render_queue.renderer.invalidate_account(user_id)
                return {'text':'绑定或授权已变更；请在网站确认后重新查询。'}
        if isinstance(png,RenderingPageUnavailable):
            return {'text':f'请求第 {png.page} 页超出范围；当前共 {png.total_pages} 页。请查询 1–{png.total_pages} 页。'}
        if isinstance(png,RenderingUnavailable):
            if str(png) in ('qq_image_pixel_limit','qq_image_size_limit'):
                content='完整日历图片' if command=='calendar' else '完整图片'
                return {'text':content+'超出 QQ 图片尺寸或大小限制，未截断；请到网站查看。'}
            return self._text_fallback(context['card'])
        if png is None:return self._text_fallback(context['card'])
        if getattr(png,'total_pages',1)>1 and command not in PAGED_COMMANDS:
            # Action replies cannot expose a continuation that repeats the action.
            return self._text_fallback(context['card'])
        # The bot sends only the image; the full card text is what it falls back to if delivery fails.
        response['image']=base64.b64encode(png).decode('ascii')
        response['page']=getattr(png,'page',page)
        response['total_pages']=getattr(png,'total_pages',1)
        if response['total_pages']>1:
            continuation=f"第 {response['page']} / {response['total_pages']} 页"
            if response['page']<response['total_pages']:
                next_command=context['render_snapshot']['next_command']
                continuation+=f"；下一页：{next_command} {response['page']+1}"
            response['text']+='\n'+continuation
        return response

    def _text_fallback(self,card):
        # A timed-out renderer may still read the original document in its worker.
        card=dict(card)
        card['notices']=card.get('notices',[])[:5]+['图片暂不可用，改发文字版；完整内容请到网站查看。']
        return {'text':card_to_text(card)}


def install_qq_query_routes(app, *, app_id, dashboard_url='', urls_approved=False):
    from game_assistant.cloud_app import allow_cloud_route
    settings=app.state.settings
    from .assets import PublicAssetCache
    from pathlib import Path
    cache_directory=Path(settings.cloud_data_root).parent/'qq-public-assets' if settings.cloud_data_root else None
    asset_cache=PublicAssetCache(dns_resolver=settings.qq_asset_dns_resolver,cache_entries=256,cache_bytes=32*1024*1024,prefetch_tasks=192,disk_directory=cache_directory) if settings.qq_images_enabled else None
    # The official pictures the site keeps (cloud_app installs web_art there); read only.
    art_directory=Path(settings.cloud_data_root).resolve().parent/'web-art' if settings.cloud_data_root else ''
    from .browser_rendering import BrowserRenderer
    render_queue=RenderQueue(BrowserRenderer(font_path=settings.qq_image_font_path,max_bytes=settings.qq_image_max_bytes,asset_cache=asset_cache,
        enabled=settings.qq_browser_render_enabled,dist_path=settings.qq_browser_render_dist_path,
        executable_path=settings.qq_browser_render_executable_path,template='a',art_directory=art_directory)) if settings.qq_images_enabled else None
    # The same guide service instances the website uses; absent when cloud accounts are disabled.
    from .guides import GuideSources
    wuwa,nte=getattr(app.state,'wuwa_guide_updates',None),getattr(app.state,'nte_guides',None)
    guides=GuideSources(wuwa,nte) if wuwa is not None or nte is not None else None
    service=QqQueryService(app.state.qq_bindings,getattr(app.state,'account_query',None),
                           getattr(app.state,'public_query',None),dashboard_url=dashboard_url,urls_approved=urls_approved,render_queue=render_queue,asset_cache=asset_cache,guides=guides)
    app.state.qq_query=service
    async def query(body:QueryBody,request:Request):
        if not getattr(request.state,'service_principal',False):raise HTTPException(401,'service_auth_required')
        if body.identity.app_id!=app_id:raise HTTPException(400,'qq_app_mismatch')
        groups=getattr(app.state,'qq_group_settings',None)
        image_requested=groups.consume(body.identity.identity(),body.game,body.command,body.image_requested) if groups else body.image_requested
        return await service.query_reply(body.identity.identity(),body.command,body.game,
            image_requested=image_requested,budget_seconds=body.render_budget_seconds,role_name=body.role_name,page=body.page,retired=body.retired,
            pool=body.pool,pulls=body.pulls)
    app.add_api_route('/internal/qq/query',query,methods=['POST'])
    allow_cloud_route(app,'/internal/qq/query',{'POST'},access='service')
    # Raw-text entry for a forwarding bot plugin: parsing and binding stay in the cloud.
    from .message_routes import install_qq_message_routes
    install_qq_message_routes(app,service,app_id=app_id)
    return service

import test from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { loadVue, mount, nodes, content, flushAsyncComponents } from '../test-utils/vue.js'
import { configureHttpClient, setAccountScope } from '../http-client.js'

// What only a cloud account passes to the shared game card and the Endfield dashboard. The Windows version
// passes none of it; these tests go together with the props.
const Card = await loadVue(new URL('./GameCard.vue', import.meta.url))
const Dashboard = await loadVue(new URL('./EndfieldDashboard.vue', import.meta.url))
const tick = flushAsyncComponents
const btn = (root, text) => nodes(root, 'button').find(node => content(node) === text)
const like = (root, text) => nodes(root, 'button').find(node => content(node).includes(text))
const GAMES = { kuro: ['wuthering_waves', '鸣潮'], tajiduo: ['nte', '异环'], hypergryph: ['endfield', '终末地'], skland: ['endfield', '终末地'] }
const account = (provider, capabilities = ['account', 'roles', 'realestate', 'gacha']) => ({ account_id: 'a', provider, state: 'active', capabilities, roles: [{ role_id: 'r', display_name: '本人角色' }] })
/** The props of a card that shows role r of this account. */
const cardOf = (account, externalSnapshots = {}, extra = {}) => ({
  game: { game_id: GAMES[account.provider][0], display_name: GAMES[account.provider][1], capabilities: [...account.capabilities, 'news', 'events'], credentials_configured: true },
  externalSnapshots, cloudAccount: account, cloudRole: 'r', cloudScope: { user_id: 'u', account_id: 'a', role_id: 'r', provider: account.provider }, initialSection: 'overview', ...extra,
})

test('wuwa card forwards calendar and shows public news inside its existing tab', async t => {
  let opened = 0
  const root = mount(t, Card, cardOf(account('kuro', ['account', 'stamina']), { news: { state: 'ok', fetched_at: '2026-10-14T00:00:00Z', payload: [{ title: '公共卡池公告', content: '合成公告' }] } }, { onCalendar: () => opened++ }))
  await flushAsyncComponents()
  btn(root, '活动日历').props.onClick(); assert.equal(opened, 1)
  btn(root, '公告与资讯').props.onClick(); await tick()
  assert.match(content(root), /公共卡池公告/)
})
test('nte uses original module summaries and restored guide entry', async t => {
  const root = mount(t, Card, cardOf(account('tajiduo', ['account', 'stamina', 'roles', 'realestate', 'gacha']), { stamina: { payload: { schema_version: 1, current: 0, maximum: 120 } } }))
  await flushAsyncComponents()
  assert.ok(btn(root, '角色')); assert.ok(btn(root, '房产、载具与探索'))
  assert.ok(nodes(root, 'section').some(n => n.props.class?.includes('nte-module-card')))
  btn(root,'角色').props.onClick();await tick();assert.ok(btn(root,'浏览全部攻略'));assert.doesNotMatch(content(root), /暂未开放/)
  assert.doesNotMatch(content(root), /审核攻略|管理员来源配置/)
})
test('nte exploration sits with real estate and vehicles, not with roles', async t => {
  const root = mount(t, Card, cardOf(account('tajiduo', ['account', 'roles', 'exploration', 'realestate'])))
  await flushAsyncComponents()
  const modules = () => content(nodes(root, 'div').find(n => n.props.class === 'cap-list'))
  btn(root,'角色').props.onClick();await tick();assert.match(modules(), /角色练度/);assert.doesNotMatch(modules(), /探索/)
  btn(root,'房产、载具与探索').props.onClick();await tick();assert.match(modules(), /探索进度/);assert.match(modules(), /房产/);assert.doesNotMatch(modules(), /角色练度/)
})
test('NTE restores guides and the original full ledger panel',async t=>{
 const root=mount(t,Card,cardOf(account('tajiduo')))
 btn(root,'角色').props.onClick();await tick();assert.ok(btn(root,'浏览全部攻略'));btn(root,'抽卡统计').props.onClick();await tick();btn(root,'查看抽卡统计').props.onClick();await tick();assert.match(content(root),/逐抽账本/);assert.doesNotMatch(content(root),/暂未开放/)
})
test('Endfield uses original dashboard without fetching another authorization identity',async t=>{
 configureHttpClient({mode:'cloud'});t.after(()=>configureHttpClient({mode:'local'}));setAccountScope({user_id:'u',account_id:'a',role_id:'r',provider:'hypergryph'})
 const calls=[];t.mock.method(globalThis,'fetch',async path=>{calls.push(path);return new Response(JSON.stringify({}))})
 const root=mount(t,Card,cardOf(account('hypergryph',['account','gacha']),{account:{account_id:'a',role_id:'r',payload:{nickname:'鹰角本人',role_id:'r'}}}));await tick()
 assert.ok(btn(root,'地图与图鉴'));assert.match(content(root),/鹰角本人/);assert.ok(calls.every(p=>!p.includes('/skland/')));assert.doesNotMatch(content(root),/填写 cred/)
})
test('NTE residence names and name search use selected role mapping',async t=>{
 const root=mount(t,Card,cardOf(account('tajiduo'),{roles:{payload:{schema_version:1,entries:[{id:'1019',name:'合成住户'}]}},realestate:{payload:{schema_version:1,entries:[{id:'h',name:'合成房产',owned:true,resident_ids:['1019']}]}}}))
 btn(root,'房产、载具与探索').props.onClick();await tick();btn(root,'查看房产详情').props.onClick();await tick()
 assert.match(content(root),/合成住户/)
 const search=nodes(root,'input').find(n=>n.props['aria-label']==='搜索房产');search.props.onInput({target:{value:'合成住户'}});await tick();assert.match(content(root),/合成房产/)
})
test('NTE full ledger preview and import stay in the current owner scope',async t=>{
 configureHttpClient({mode:'cloud'});t.after(()=>configureHttpClient({mode:'local'}));setAccountScope({user_id:'u',account_id:'a',role_id:'r',provider:'tajiduo'})
 const calls=[];t.mock.method(globalThis,'fetch',async(path,options)=>{calls.push([path,options]);return new Response(JSON.stringify(path.endsWith('/csrf')?{csrf_token:'fixture'}:path.endsWith('/preview')?{preview_id:'ticket',record_count:1,new_records:1,duplicates:0,warnings:[],missing_requirements:[]}:path.endsWith('/import')?{imported:1,duplicates:0}:path.endsWith('/summary')?{total_records:0,pools:[]}:path.endsWith('/rules')?{rules:[]}:{records:[],total:0}))})
 const root=mount(t,Card,cardOf(account('tajiduo')));btn(root,'抽卡统计').props.onClick();await tick();btn(root,'查看抽卡统计').props.onClick();await tick()
 const disclosure=nodes(root,'details').find(n=>content(n).includes('本人逐抽账本'));disclosure.props.onToggle({target:{open:true}});await tick()
 await nodes(root,'input').find(n=>n.props.type==='file').props.onChange({target:{files:[{name:'fixture.json',size:30,text:async()=>'{"format":"synthetic"}'}]}});await tick()
 await btn(root,'校验并预览').props.onClick();await tick();assert.match(content(root),/新增 1/)
 await btn(root,'确认导入到当前账号').props.onClick();await tick();assert.match(content(root),/导入完成/)
 const write=calls.find(([path])=>path.endsWith('/import'));assert.equal(write[0],'/api/accounts/a/roles/r/nte/gacha/import');assert.equal(JSON.parse(write[1].body).preview_id,'ticket');assert.equal(write[1].headers['X-CSRF-Token'],'fixture')
})
test('Endfield blueprint create edit delete and export use only the selected Skland identity',async t=>{
 configureHttpClient({mode:'cloud'});t.after(()=>configureHttpClient({mode:'local'}));setAccountScope({user_id:'u',account_id:'a',role_id:'r',provider:'skland'})
 const calls=[];let items=[],downloaded=false
 const oldDocument=globalThis.document,oldDocumentType=globalThis.Document,oldShadowRoot=globalThis.ShadowRoot;globalThis.Document=class Document{};globalThis.ShadowRoot=class ShadowRoot{};globalThis.document={createElement:()=>({click(){downloaded=true}})};t.after(()=>{globalThis.document=oldDocument;globalThis.Document=oldDocumentType;globalThis.ShadowRoot=oldShadowRoot})
 t.mock.method(globalThis,'fetch',async(path,options)=>{calls.push([path,options]);const body=options.body&&JSON.parse(options.body);if(options.method==='POST'&&path.endsWith('/blueprints'))items=[{id:1,...body}];if(options.method==='PUT')items=[{id:1,...body}];if(options.method==='DELETE')items=[];return new Response(JSON.stringify(path.endsWith('/csrf')?{csrf_token:'fixture'}:{items}))})
 const root=mount(t,Dashboard,{cloudAccount:account('skland'),cloudRole:'r',initialSection:'blueprints'});await tick()
 const fields=nodes(root,'input');fields[0].props['onUpdate:modelValue']('蓝图甲');fields[1].props['onUpdate:modelValue']('synthetic');await nodes(root,'form')[0].props.onSubmit({preventDefault(){}});await tick();assert.match(content(root),/蓝图甲/)
 btn(root,'编辑').props.onClick();await tick();nodes(root,'input')[0].props['onUpdate:modelValue']('蓝图乙');await nodes(root,'form')[0].props.onSubmit({preventDefault(){}});await tick();assert.match(content(root),/蓝图乙/)
 await btn(root,'导出备份').props.onClick();assert.equal(downloaded,true)
 await btn(root,'删除').props.onClick();await tick();assert.match(content(root),/还没有收藏蓝图/)
 for(const [path,options] of calls.filter(([p])=>!p.endsWith('/csrf'))){assert.ok(path.startsWith('/api/accounts/a/roles/r/endfield/blueprints'));if(options.method!=='GET')assert.equal(options.headers['X-CSRF-Token'],'fixture')}
})
test('cloud gacha shortcut refreshes only community statistics, preserving whole-game refresh', async t => {
  const calls = []
  const props = reactive(cardOf(account('tajiduo', ['gacha']), {}, { initialSection: 'gacha', externalRefreshing: false, onRefresh: cap => calls.push(cap) }))
  const root = mount(t, Card, props)
  await tick()
  assert.doesNotMatch(content(root), /本机同步/)
  like(root, '同步社区统计').props.onClick()
  like(root, '立即同步').props.onClick()
  assert.deepEqual(calls, ['gacha', undefined])
  props.externalRefreshing = true
  await tick()
  assert.ok(like(root, '正在同步').props.disabled)
  props.externalRefreshing = false
  props.cloudAccount.state = 'expired'
  await tick()
  assert.ok(like(root, '同步社区统计').props.disabled)
  assert.match(content(root), /请先登录塔吉多社区/)
})
test('an Endfield card refuses data of another grant, another role and the Skland provider', async t => {
  configureHttpClient({ mode: 'cloud' }); t.after(() => configureHttpClient({ mode: 'local' }))
  setAccountScope({ user_id: 'u', account_id: 'a', role_id: 'r', provider: 'hypergryph' })
  t.mock.method(globalThis, 'fetch', async () => new Response('{}'))
  const report = { schema_version: 1, role_id: 'r', total: 123, six_star: 0, five_star: 2, free: 0, pending: true }
  const passport = { account_id: 'a', role_id: 'r', payload: { schema_version: 1, role_id: 'r', nickname: '鹰角甲' } }
  const gacha = { account_id: 'a', role_id: 'r', fetched_at: '2026-10-15T01:02:00Z', stale: true, payload: { schema_version: 1, role_id: 'r', total: 123, report, pools: [] } }
  const props = reactive(cardOf(account('hypergryph', ['account', 'gacha']), { account: passport, gacha }))
  const root = mount(t, Card, props); await tick()
  assert.match(content(root), /已记录寻访 123/)
  props.externalSnapshots.gacha = { ...gacha, account_id: 'other' }; await tick()
  assert.doesNotMatch(content(root), /已记录寻访 123/); assert.match(content(root), /快照与当前鹰角身份不一致/)
  props.externalSnapshots.gacha = { ...gacha, payload: { ...gacha.payload, role_id: 'other' } }; await tick()
  assert.doesNotMatch(content(root), /已记录寻访 123/)
  props.externalSnapshots.gacha = gacha; props.cloudAccount = { ...props.cloudAccount, provider: 'skland' }; props.cloudScope = { ...props.cloudScope, provider: 'skland' }; await tick()
  assert.doesNotMatch(content(root), /寻访摘要|鹰角甲|已记录寻访 123/)
})

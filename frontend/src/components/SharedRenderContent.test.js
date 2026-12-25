import test from 'node:test'
import assert from 'node:assert/strict'
import { loadVue, mount, content, nodes } from '../test-utils/vue.js'
import { collectVersionCalendars } from '../calendar.js'
const Calendar=await loadVue(new URL('./VersionCalendarContent.vue',import.meta.url))

test('the version calendar shows all dated and unknown content without clipping or fake version end',t=>{
 const now=Date.parse('2026-10-14T12:00:00+08:00')
 const calendars=collectVersionCalendars([{game_id:'nte',display_name:'异环'}],{nte:{events:{payload:[
  {name:'跨月活动',start_at:'2026-10-01T10:00:00+08:00',end_at:'2026-11-20T10:00:00+08:00',source_title:'版本公告'},
  {name:'开始未知活动',end_at:'2026-11-01T10:00:00+08:00',source_title:'版本公告'},
 ]}}},'',now)
 const root=mount(t,Calendar,{calendars,asOf:now})
 assert.match(content(root),/跨月活动.*开始未知活动/)
 assert.match(content(root),/活动日期范围/)
 assert.doesNotMatch(content(root),/覆盖待核验|不代表版本边界/)
 assert.match(content(root),/版本结束：未知/)
 assert.deepEqual([...new Set(nodes(root,'button').map(n=>n.props['aria-label']))],['查看活动详情：跨月活动','查看活动详情：开始未知活动'])
})
test('relative dates and explicit permanent openings appear on the calendar',t=>{
 const now=Date.parse('2026-10-15T08:00:00+08:00')
 const calendars=collectVersionCalendars([{game_id:'nte',display_name:'异环'}],{nte:{events:{payload:[
  {name:'中期维护活动',start_at:null,start_date:'2026-10-15',start_precision:'relative',start_text:'维护完成后',start_estimated:true,end_at:'2026-11-05T05:59:00+08:00',end_precision:'minute'},
  {name:'故梦寻契',start_at:null,start_date:'2026-09-30',start_precision:'relative',permanent:true,end_precision:'permanent',end_text:'永久开放'},
  {name:'仍待日期',start_at:null,end_at:'2026-11-05T05:59:00+08:00',start_precision:'relative'},
 ]}}},'',now)
 const root=mount(t,Calendar,{calendars,asOf:now})
 const tracks=nodes(root,'div').filter(n=>n.props.class==='event-lane')
 const relative=tracks.find(n=>content(n).includes('中期维护活动'))
 const permanent=tracks.find(n=>content(n).includes('故梦寻契'))
 assert.ok(relative)
 assert.ok(permanent)
 assert.match(content(relative),/预计/)
 assert.doesNotMatch(content(relative),/进行中|2026-10-15/)
 assert.equal(calendars[0].events.find(e=>e.name==='中期维护活动').start_date,'2026-10-15')
 assert.match(content(permanent),/常驻开放/)
 const unknown=nodes(root,'button').find(n=>n.props['aria-label']==='查看活动详情：仍待日期')
 assert.ok(unknown.props.class.includes('is-point'))
 assert.match(content(unknown),/开始未知/)
})

test('draw tables list every name without artwork', async t=>{
 const Table=await loadVue(new URL('./WuwaDrawTable.vue',import.meta.url))
 const rows=[{name:'今汐',resource_type:'角色',rarity:5},{name:'时和岁稔',resource_type:'武器',rarity:5},{name:'不在资料库的物品',resource_type:'未知'}]
 const web=mount(t,Table,{rows})
 for(const row of rows)assert.ok(content(web).includes(row.name))
 assert.equal(nodes(web,'img').length,0)
 assert.equal(nodes(web,'td').length,15)
})

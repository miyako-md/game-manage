import test from 'node:test'
import assert from 'node:assert/strict'
import { loadVue, mount, nodes, content } from '../test-utils/vue.js'
import { formatBrowserDateTime } from '../calendar.js'

const Status = await loadVue(new URL('./CloudSnapshotStatus.vue', import.meta.url))
const Calendar = await loadVue(new URL('./CalendarPage.vue', import.meta.url))
const Articles = await loadVue(new URL('./AnnouncementList.vue', import.meta.url))

test('calendar source summary and individual source times use browser time while shared defaults retain Beijing', t => {
  const summary='2026-01-01T00:30:00Z', source='2025-12-31T23:30:00Z'
  const snap={state:'ok',fetched_at:summary,payload:[],source_statuses:{official:{state:'ok',fetched_at:source},community:{state:'ok',last_success_at:'broken'}}}
  const root=mount(t,Calendar,{games:[{game_id:'nte',display_name:'异环'}],snapshots:{nte:{events:snap}},showSourceStatus:true})
  const sourceStatus=nodes(root,'details').find(node=>node.props.class==='cloud-snapshot-states')
  assert.ok(sourceStatus)
  const rows=nodes(sourceStatus,'p')
  assert.ok(content(rows[0]).includes(formatBrowserDateTime(summary)))
  assert.ok(content(rows[1]).includes(formatBrowserDateTime(source)))
  assert.match(content(rows[2]),/未提供/)
  assert.doesNotMatch(content(rows[2]),/未知/)
  const original=mount(t,Status,{capabilities:['events'],snapshots:{events:snap}})
  const originalRows=nodes(original,'p')
  assert.match(content(originalRows[0]),/2026-01-01 08:30/)
  assert.match(content(originalRows[1]),/2026-01-01 07:30/)
  assert.match(content(originalRows[2]),/未提供/)
})

test('public source state uses nested source statuses and retains original Beijing content time',t=>{
  const root=mount(t,Status,{capabilities:['news'],snapshots:{news:{state:'ok',fetched_at:'2026-10-14T00:00:00Z',primary_source:'bilibili',version:'3.0',poll_status:{source_statuses:{community:{state:'error',last_success_at:'2026-10-13T00:00:00Z',error:'原生来源失败'},bilibili:{state:'ok',last_success_at:'2026-10-14T00:00:00Z'}}}}}})
  assert.match(content(root),/原生来源失败/);assert.match(content(root),/2026-10-14 08:00/);assert.match(content(root),/版本 3.0/)
})

test('public partial-source failures distinguish fresh contributing fallback from retained stale data', t=>{
  for(const stale of [false,true]) {
    const snap={state:'error',stale,primary_source:'community',fetched_at:'2026-10-14T00:00:00Z',payload:[{name:'可用来源活动',title:'可用来源资讯',source:'community',source_stale:stale,start_at:null,end_at:null}],poll_status:{source_statuses:{community:{state:'ok',stale:false},bilibili:{state:'error',error:'B站412'}}}}
    const calendar=mount(t,Calendar,{games:[{game_id:'wuthering_waves',display_name:'鸣潮',capabilities:['events']}],snapshots:{wuthering_waves:{events:snap}}})
    const articles=mount(t,Articles,{snap}), status=mount(t,Status,{capabilities:['events'],snapshots:{events:snap}})
    assert.match(content(calendar),/可用来源活动/)
    assert.match(content(articles),/可用来源资讯/)
    if(!stale) {
      for(const view of [articles,status])assert.match(content(view),/部分来源不可用，显示可用来源数据/)
      assert.doesNotMatch(content(calendar),/活动更新暂不可用|活动采集失败|保留上次成功快照|数据可能过期/)
      assert.doesNotMatch(content(articles),/采集失败，保留上次成功数据|旧记录|数据可能过期/)
    } else {
      assert.match(content(calendar),/活动更新暂不可用.*正在显示已有活动/)
      const staleDetails=nodes(calendar,'details').find(node=>node.props.class==='calendar-source-states')
      assert.ok(staleDetails)
      assert.ok(!staleDetails.props.open)
      assert.match(content(staleDetails),/数据可能过期/)
      assert.match(content(articles),/采集失败，保留上次成功数据/)
      for(const view of [calendar,articles,status])assert.doesNotMatch(content(view),/部分来源不可用，显示可用来源数据/)
    }
  }
})

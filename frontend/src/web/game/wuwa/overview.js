import { parseBeijingTime } from '../../../calendar.js'
import { percentOf } from '../../../dashboard.js'
import { resetLabel } from '../../../time.js'
import { list } from '../../../wuwa-display.js'
import { cycleCard, sortCards } from '../progress/model.js'

const known = value => typeof value === 'number' && Number.isFinite(value)

/** Rows of 周期进度. A cycle whose reset has passed, or data that is not current, is never called finished. */
export function cycleRows(payload, { current, now }) {
  return list(payload).map(item => {
    const total = item.total > 0 ? item.total : null, reset = parseBeijingTime(item.refresh_at), over = reset != null && reset <= now
    return { name: item.name || '未命名项目', value: known(item.cur) ? item.cur : null, total, percent: total == null ? null : percentOf(item.cur, total),
      over, note: over ? '已可重置，等待同步' : resetLabel(item.refresh_at, now) || '', done: current && !over && total != null && known(item.cur) && item.cur >= total }
  })
}

const WEEKLY = /^战歌重奏|周常|周本/
/** The same rows as cards: the daily activity and the weekly bosses in front. */
export const cycleCards = (payload, state) => sortCards(cycleRows(payload, state).map((row, index) => {
  const period = row.name === '活跃度' ? '今天' : WEEKLY.test(row.name) ? '本周' : ''
  return cycleCard({ ...row, key: index, period, note: period === '今天' || (period && row.over) ? '' : row.note, current: state.current })
}))

export const COLLECTIONS = [['box_list', '奇藏箱（基础统计）'], ['treasure_box_list', '奇藏箱（分类统计）'], ['phantom_box_list', '潮汐之遗']]
/** Collection counts of the profile; `rows` is null when the source gave no list. */
export function collections(profile) {
  return COLLECTIONS.map(([key, title]) => {
    const rows = list(profile?.[key]).map((row, index) => ({ label: row.box_name || row.name || `分类 ${row.id ?? index + 1}`, value: known(row.num) ? row.num : null }))
    return { key, title, rows: rows.length ? rows : null }
  })
}

/** Regions with their areas, and the echoes recorded by level. */
export function explorationOf(payload) {
  const regions = list(payload?.country_groups).map(group => ({ name: group.name || '未命名地区', progress: known(group.progress) ? group.progress : null,
    areas: list(group.areas).map(area => ({ name: area.name || '未命名区域', progress: known(area.progress) ? area.progress : null })) }))
  const total = payload?.detections?.total ?? null
  const levels = Object.entries(payload?.detections?.by_level || {}).map(([label, value]) => ({ label, value: known(value) ? value : null }))
  return { regions, total, levels, empty: !regions.length && total == null }
}

import { parseBeijingTime } from '../../../calendar.js'
import { challengeReport, stageStates } from '../../../endfield-challenges.js'
import { rows } from '../../../endfield-reports.js'

export const NAMES = { war: '战争回响', monument: '影拓丰碑', crisis: '危机合约' }
export const starsText = value => value == null ? '星数未知' : `${value} 星`
export const passText = value => value === true ? '已通关' : value === false ? '未通关' : '状态未知'
/** The stages of some groups in words; an unobserved stage is neither cleared nor failed. */
export function stagesText(groups) {
  const { passed, failed, unknown } = stageStates(groups)
  return passed + failed + unknown === 0 ? '没有关卡明细' : [`已通关 ${passed}`, failed && `未通关 ${failed}`, unknown && `状态未知 ${unknown}`].filter(Boolean).join('，')
}

/** One kind of the cached combat snapshot, with its records as table rows. */
export function challengeView(snapshot, kind) {
  const stored = rows(snapshot?.payload?.reports).find(item => item?.kind === kind)
  const report = challengeReport(stored ? { kind, report: stored, stale: !!(snapshot.stale || stored.stale) } : null, kind)
  return { ...report, failed: !!stored?.stale && !stored.available, records: report.records.map((record, index) => {
    const groups = kind === 'war' ? rows(record.weeks).flatMap(week => rows(week.groups)) : rows(record.groups)
    return { ...record, key: record.id ?? index, title: record.name || (record.id != null ? `记录 ${record.id}` : `第 ${index + 1} 条记录`), stages: stagesText(groups) }
  }) }
}

/** The newest records first; those without a time keep their place behind. */
const newest = records => [...records].sort((a, b) => (parseBeijingTime(b.start_at) ?? -Infinity) - (parseBeijingTime(a.start_at) ?? -Infinity) || 0)
/** Cleared stages out of all listed ones, for the small blocks; ≥ where some were not observed. The source gives no limit for stars. */
function stageBar(groups) {
  const { passed, failed, unknown } = stageStates(groups), all = passed + failed + unknown
  return all ? { value: passed, max: all, cleared: `${unknown ? '≥' : ''}${passed}` } : {}
}
/** The rows of one card (ModeCard.vue): the weeks of the newest season, the newest monuments, or the crisis totals. */
export function cardRows(report, kind) {
  const [first] = newest(report.records)
  if (kind === 'war') return !first ? [] : [{ name: first.title, text: first.stars == null ? null : String(first.stars), unit: '星' }, ...rows(first.weeks).slice(0, 3).map((week, index) => {
    const bar = stageBar(week.groups)
    return { name: week.name || `第 ${index + 1} 轮`, note: bar.max ? `已通关 ${bar.cleared} / ${bar.max} 关` : '', text: week.stars == null ? null : String(week.stars), unit: '星', ...bar }
  })]
  if (kind === 'monument') return newest(report.records).slice(0, 4).map(record => { const bar = stageBar(record.groups); return { name: record.title, text: bar.max ? `已通关 ${bar.cleared} 关` : null, ...bar } })
  const { highest, challenge_count: times } = report.summary
  return [highest != null && { name: '历史最高值', text: String(highest) }, times != null && { name: '挑战次数', text: String(times), unit: '次' }, first && { name: first.title, note: first.passed == null ? '' : passText(first.passed), text: first.result == null ? null : String(first.result) }].filter(Boolean)
}

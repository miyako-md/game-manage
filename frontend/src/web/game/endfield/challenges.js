import { challengeReport, stageStates } from '../../../endfield-challenges.js'
import { rows } from '../../../endfield-reports.js'

const known = value => typeof value === 'number' && Number.isFinite(value)
export const starsText = value => value == null ? '星数未知' : `${value} 星`
export const passText = value => value === true ? '已通关' : value === false ? '未通关' : '状态未知'
/** The stages of some groups in words; an unobserved stage is neither cleared nor failed. */
export function stagesText(groups) {
  const { passed, failed, unknown } = stageStates(groups)
  return passed + failed + unknown === 0 ? '没有关卡明细' : [`已通关 ${passed}`, failed && `未通关 ${failed}`, unknown && `状态未知 ${unknown}`].filter(Boolean).join('，')
}
/** Bars compare what was recorded, so they need enough numbers; the longest is the best record, not a maximum. */
export const barOf = (value, values, least) => values.filter(known).length >= least && known(value) ? value / Math.max(1, ...values.filter(known)) * 100 : null

/** One kind of the cached combat snapshot, with its records as table rows. */
export function challengeView(snapshot, kind) {
  const stored = rows(snapshot?.payload?.reports).find(item => item?.kind === kind)
  const report = challengeReport(stored ? { kind, report: stored, stale: !!(snapshot.stale || stored.stale) } : null, kind)
  const values = report.records.map(record => kind === 'war' ? record.stars : record.result)
  return { ...report, failed: !!stored?.stale && !stored.available, records: report.records.map((record, index) => {
    const groups = kind === 'war' ? rows(record.weeks).flatMap(week => rows(week.groups)) : rows(record.groups)
    return { ...record, key: record.id ?? index, title: record.name || (record.id != null ? `记录 ${record.id}` : `第 ${index + 1} 条记录`), stages: stagesText(groups), bar: kind === 'monument' ? null : barOf(values[index], values, 3) }
  }) }
}

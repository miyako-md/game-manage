import { h } from 'vue'
import { progressLine } from '../../../role-progress-lines.js'

// Mount alongside the legacy sheet only when a server presentation is available.
export default function TrainingReport({ report }) {
  if (!report || typeof report.title !== 'string' || !report.title.trim() ||
      !Array.isArray(report.lines) || !report.lines.length ||
      !report.lines.every(line => typeof line === 'string')) return null

  const split = report.lines.findIndex(line => / · \d+\.\d{2} \/ \d+ 分$/.test(line))
  const summary = split < 0 ? report.lines : report.lines.slice(0, split)
  return h('section', { class: 'rp-content', 'aria-label': report.title }, [
    h('h3', { class: 'rp-heading' }, report.title),
    ...summary.map((line, index) => progressLine(h, line, index)),
    split >= 0 && h('details', [
      h('summary', '练度明细'),
      ...report.lines.slice(split).map((line, index) => progressLine(h, line, index)),
    ]),
  ])
}
TrainingReport.props = ['report']

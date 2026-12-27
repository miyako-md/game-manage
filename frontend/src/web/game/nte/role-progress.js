import { progressLine } from '../../../role-progress-lines.js'

// Accept only the server's present() projection. Vue escapes every text child.
export function renderRoleProgress(h, view) {
  if (typeof view?.title !== 'string' || !view.title.trim() ||
      !Array.isArray(view.lines) || !view.lines.length ||
      !view.lines.every(line => typeof line === 'string' && line.trim())) return null
  const split = view.lines.findIndex(line => /^第 \d+ 件 · /.test(line))
  const items = split < 0 ? [] : view.lines.slice(split)
  const lines = split < 0 ? view.lines : view.lines.slice(0, split)
  return h('section', { class: 'rp-content', 'aria-label': view.title }, [
    h('h3', { class: 'rp-heading' }, view.title),
    h('ul', lines.map((line, index) => progressLine(h, line, index, 'li'))),
    items.length > 0 && h('details', [
      h('summary', '卡带与驱动明细'),
      ...items.map((line, index) => progressLine(h, line, index)),
    ]),
  ])
}

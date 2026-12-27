import { defineComponent, h } from 'vue'
import { progressLine } from '../../../role-progress-lines.js'

const paragraphs = lines => lines.map((line, index) => progressLine(h, line, index))
const texts = lines => Array.isArray(lines) && lines.every(line => typeof line === 'string')

/** The owner rotates scopeKey for every request, even if the form and equipment IDs repeat. */
export default defineComponent({
  name: 'WuwaTrainingProgress',
  props: { view: Object, scopeKey: String, resultKey: String },
  setup(props) {
    return () => {
      const { view, scopeKey, resultKey } = props
      if (!scopeKey || resultKey !== scopeKey || view?.schema !== 'wuwa-progress-v1' ||
          typeof view.title !== 'string' || !Array.isArray(view.sections) || view.sections.length !== 2 ||
          !texts(view.notes) || !view.sections.every(s => typeof s?.heading === 'string' &&
            texts(s.summary) && texts(s.details))) return null

      return h('section', { class: 'rp-content', 'aria-label': view.title }, [
        h('h3', { class: 'rp-heading' }, view.title),
        ...view.sections.filter(s => s.summary.length || s.details.length)
          .map(section => h('section', { class: 'rp-group', key: section.heading, 'aria-label': section.heading }, [
            ...paragraphs(section.summary),
            section.details.length > 0 && h('details', [
              h('summary', section.heading + '明细'),
              ...paragraphs(section.details),
            ]),
          ])),
        view.notes.length > 0 && h('details', { class: 'rp-notes' }, [
          h('summary', '评分依据'), ...paragraphs(view.notes),
        ]),
      ])
    }
  },
})

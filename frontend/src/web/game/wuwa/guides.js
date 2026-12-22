import { wuwaForms } from '../../../guide-fit.js'
import { filterGuides, ownedGuideRoles } from '../../../guide-search.js'
import { characterLabel } from '../../../character-search.js'
import { displayWuwaGuide, guideUpdatedAt, guideVersion } from '../../../wuwa-guides.js'
import { formatBeijingDateTime } from '../../../calendar.js'
import catalog from '../../../wuwa-guides-catalog.js'

const GAME = 'wuthering_waves'
/** Every character form with a guide, and those we only know by name; a form never borrows the guide of a namesake. */
const FORMS = [...catalog.guides, ...wuwaForms.filter(form => !catalog.guides.some(guide => guide.id === form.id))]
export const ownedRoles = (guide, roles) => ownedGuideRoles(GAME, guide, roles)
export const browseGuides = ({ search, ownedOnly, roles }) => filterGuides(GAME, FORMS.filter(guide => !ownedOnly || ownedRoles(guide, roles).length), search)
export const formLabel = guide => characterLabel(GAME, guide)
export const formNote = guide => [guide.name === '漂泊者' ? `编号 ${guide.id}` : guide.attribute, guide.pending && '社区资料'].filter(Boolean).join('，')

export const REVIEW = { reviewed: '已核对原帖', extracted: '自动提炼，还没有核对', partial: '只有部分资料', pending: '还没有核对' }
export const reviewText = status => REVIEW[status] || REVIEW.pending
export const timeText = value => { const text = formatBeijingDateTime(value); return text === '未知' ? '时间未提供' : text }

/** The guide to show, and beside it an automatic draft that has not replaced the checked one. */
export function guideView(characterId, update) {
  const guide = displayWuwaGuide(characterId, update), sources = guide?.sources || []
  const reviewed = guide?.sections.filter(section => section.status === 'reviewed').length || 0
  const published = sources.map(source => source.publishedAt?.slice(0, 10)).filter(Boolean).sort().at(-1)
  return { guide, draft: update && guide !== update ? update : null, reviewed, sourceOf: section => sources.find(source => source.id === section.sourceId),
    fit: { source: [...new Set(sources.map(source => source.author).filter(Boolean))].join('、'), version: [...new Set(sources.map(guideVersion))].join(' / '), published: published ? `最近的来源发布于 ${published}` : '',
      coverage: `5 项里已核对 ${reviewed} 项`, reviewed: reviewed > 0, checked: guide?.reviewedAt || (guide?.fetchedAt ? '' : guideUpdatedAt) },
    note: guide?.reviewedAt ? `资料核对于 ${guide.reviewedAt}。` : guide?.fetchedAt ? '由原帖自动提炼，还没有人工核对。' : `资料核对于 ${guideUpdatedAt}。` }
}

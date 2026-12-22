import batch from '../../../../../src/game_assistant/guide_batch.json' with { type: 'json' }
import covers from '../../../../../src/game_assistant/guide_icons.json' with { type: 'json' }
import reviews from '../../../../../src/game_assistant/guide_image_reviews.json' with { type: 'json' }
import catalog from '../../../../../src/game_assistant/endfield_guides.json' with { type: 'json' }
import artwork from '../../../endfield-icon-catalog.js'
import { normalizeSearch } from '../../../character-search.js'
import { filterGuides } from '../../../guide-search.js'

const LABELS = { weapons: '武器选择', teams: '配队分工', sets: '装备套装', stats: '装备属性', skills: '技能优先级' }
const names = guide => [guide.name, ...(guide.aliases || [])].map(normalizeSearch)

export const reviewedOn = batch.checked
export const isOwned = (guide, operators) => operators.some(role => names(guide).includes(normalizeSearch(role.name)))
export const guideOf = name => name ? catalog.guides.find(guide => names(guide).includes(normalizeSearch(name))) || null : null
export const findGuides = (search, onlyOwned, operators) => filterGuides('endfield', catalog.guides.filter(guide => !onlyOwned || isOwned(guide, operators)), search)
export const guideCover = guide => [covers.endfield[guide.name], Object.values(artwork.roles).find(role => role.name === guide.name)?.icon].filter(Boolean)
/** Points checked one by one against picture guides, each with its own source. */
export function checkedPoints(guide) {
  const row = batch.endfield.find(item => item.id === guide.id && item.name === guide.name)
  return row ? Object.keys(LABELS).filter(key => row.blocks[key]).map(key => ({ key, title: LABELS[key], ...row.blocks[key], source: batch.sources[row.blocks[key].post] })) : []
}
/** One further picture guide, checked on its own and kept apart from the points above. */
export function separateReview(guide) {
  const review = reviews.find(item => item.game === 'endfield' && item.id === guide.id && item.name === guide.name)
  return review ? { ...review, points: Object.entries(review.blocks).filter(([key, block]) => key !== 'identity' && block.verified).map(([key, block]) => ({ key, ...block })) } : null
}

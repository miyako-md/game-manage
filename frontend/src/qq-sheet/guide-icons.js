import endfield from '../endfield-icon-catalog.js'
import { tokenizeNteGuide } from '../nte-icons.js'
import { tokenizeGuide } from '../wuwa-icons.js'

const SECTIONS = { wuthering_waves: { teams: 'teams', weapons: 'weapons', sets: 'echo_sets', skills: 'skill_priority' }, nte: { teams: 'teams', weapons: 'weapons', sets: 'sets', skills: 'skills' } }
/** What a text names that the game's catalogue has a picture of, in the order of the text. The words are the reader's: nothing is guessed. */
// The passive skills of 鸣潮 are drawn in black: on this ground nothing would be seen.
export function catalogNames(guide, key, text) {
  if (guide.game === 'endfield') return operators(key, text)
  const section = SECTIONS[guide.game]?.[key]
  if (!section) return []
  const tokens = guide.game === 'nte' ? tokenizeNteGuide(text, section, guide.name) : tokenizeGuide(text, section, guide.id)
  return tokens.filter(token => token.entity && token.icon && token.skillType !== '固有技能').map(token => ({ name: token.kind === 'skill' ? token.skillType : token.kind === 'skills' ? token.text : token.name, icon: token.icon }))
}

const LETTER = /[\u4e00-\u9fff]/
function operators(key, text) {
  const bucket = { teams: endfield.roles, weapons: endfield.weapons }[key]
  if (!bucket) return []
  const found = [], names = Object.entries(bucket).map(([id, row]) => [row.name || id, row.icon]).filter(([name]) => LETTER.test(name)).sort((a, b) => b[0].length - a[0].length)
  for (let at = 0; at < text.length;) {
    const hit = names.find(([name]) => text.startsWith(name, at) && (name.length > 1 || !LETTER.test(text[at - 1] || '') && !LETTER.test(text[at + 1] || '')))
    if (hit) found.push({ name: hit[0], icon: hit[1] })
    at += hit ? hit[0].length : 1
  }
  return found
}

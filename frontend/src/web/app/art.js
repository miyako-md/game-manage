import manifest from '../../../../src/game_assistant/web_art.json' with { type: 'json' }
import { eventArtwork } from '../../event-artwork.js'

/**
 * Names of the official pictures the server keeps (src/game_assistant/web_art.py). Each function returns
 * '' when there is none, so the caller lists a smaller official picture behind it and the text behind that.
 */
export const ART = '/api/art/'
const address = name => `${ART}${name}.webp`
const wuwa = manifest.wuwa.roles
const nte = Object.fromEntries(Object.entries(manifest.nte.roles).flatMap(([name, role]) => [name, ...(role.aliases || [])].map(key => [key, role])))
// The catalogue names the protagonist with sex and attribute; accounts give no sex, and it is not guessed.
const wuwaRole = name => wuwa[name] || wuwa[/^漂泊者-[男女]/.exec(name || '')?.[0]]

/** kind: card (cut out), smoke (the character's own backdrop) or scene (a painting, not for everyone). */
export function wuwaArt(name, kind = 'card') {
  const role = wuwaRole(name)
  return role && (kind === 'card' || role[kind]) ? address(`wuwa-${kind}-${role.id}`) : ''
}
/** kind: card (upright) or poster (wide). */
export const nteArt = (name, kind = 'card') => nte[name] ? address(`nte-${kind}-${nte[name].id}`) : ''
/** The character a title speaks of, for a team or a banner. */
export const nteNamed = text => Object.keys(nte).filter(name => names(text || '', name))
export const sceneArt = key => manifest.scenes[key] ? address(`scene-${key}`) : ''

export const newest = manifest.wuwa.newest
export const newestFull = address(`wuwa-full-${wuwa[newest].id}`)
/** The face that stands for each game in lists and in the side bar. */
export const faceArt = game => sceneArt(`face-${game}`)
/** The wide picture at the top of a game's page. */
export const heroArt = game => sceneArt({ wuthering_waves: 'wuwa', nte: 'nte', endfield: 'endfield' }[game])
/** Before signing in the server shows nothing, so these come from the publishers directly. */
export const signInArt = { wuthering_waves: manifest.scenes.wuwa.url, nte: manifest.scenes.nte.url, endfield: manifest.scenes['endfield-duo'].url }
/** The games' own colours for their elements. An unknown one stays grey. */
const TINTS = { 衍射: '#c9ad62', 热熔: '#d0563c', 气动: '#35a58a', 湮灭: '#a8457a', 冷凝: '#4a8fc4', 导电: '#8a62c4', 灵: '#22ad9e', 咒: '#8a5fe0', 光: '#e0a21a', 暗: '#6a70b0', 相: '#3485dc', 魂: '#d6447f' }
export const tintOf = element => TINTS[element] || '#7b8794'

/** Every picture an event may show, best first. Posters, the schedule and the lists all take it from here. */
export const eventPictures = (event, snapshots = {}) => [...eventArtwork(event, snapshots), eventStandIn(event), heroArt(event.gameId)].filter(Boolean)

// Stand-ins for events whose source gave no picture: paintings and places of the same game.
const PLACES = {
  wuthering_waves: ['今汐', '忌炎', '守岸人', '长离', '卡提希娅', '吟霖', '弗洛洛', '清宵'].map(name => wuwaArt(name, 'scene')).filter(Boolean),
  nte: Array.from({ length: 10 }, (_, index) => sceneArt(`nte-city-${index + 1}`)),
  endfield: ['endfield', 'endfield-duo', 'endfield-echo', 'endfield-steel', 'endfield-figure'].map(sceneArt),
}
// A name of one character is an ordinary word, so it only counts between marks: 「心」, ：椿.
const names = (text, name) => name.length > 1 ? text.includes(name) : new RegExp(`[「：:·【]${name}(?:[」】，、\\s]|$)`).test(text)
/**
 * The picture behind an event without one of its own. A banner shows the character it names, or only the
 * game itself; anything else keeps the same stand-in for as long as it keeps its name.
 */
export function eventStandIn(event) {
  const text = event.name || '', game = event.gameId, found = Object.keys(game === 'nte' ? nte : game === 'wuthering_waves' ? wuwa : {}).find(name => names(text, name))
  if (found) return (game === 'nte' ? nteArt(found, 'poster') : wuwaArt(found, 'scene')) || heroArt(game)
  const pool = PLACES[game]
  if (!pool?.length || /唤取|寻访|棋盘|卡池|申领/.test(text + (event.category || ''))) return heroArt(game)
  return pool[[...text].reduce((sum, letter) => (sum * 31 + letter.codePointAt(0)) >>> 0, 7) % pool.length]
}

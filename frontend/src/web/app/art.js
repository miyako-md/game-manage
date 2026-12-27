import manifest from '../../../../src/game_assistant/web_art.json' with { type: 'json' }
import { eventArtwork } from '../../event-artwork.js'
import { ARCHIVES, archiveOf } from './games.js'
import { archiveIcons } from '../../archive-games.js'

/**
 * Names of the official pictures the server keeps (src/game_assistant/web_art.py). Each function returns
 * '' when there is none, so the caller lists a smaller official picture behind it and the text behind that.
 */
export const ART = '/api/art/'
const bundled = new Set(ARCHIVES.map(game => game.icon))
export const isLocalArt = value => typeof value === 'string' && (value.startsWith(ART) || bundled.has(value))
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
export function faceCandidates(game) {
  const archive = archiveOf(game)
  return [faceArt(game), archive && archiveIcons[game], archive?.icon].filter(Boolean)
}
/** The wide picture at the top of a game's page. */
export const heroArt = game => sceneArt(archiveOf(game)?.game_id || { wuthering_waves: 'wuwa', nte: 'nte', endfield: 'endfield' }[game])
export const heroCandidates = game => [heroArt(game), archiveOf(game)?.cover].filter(Boolean)
/** Before signing in the server shows nothing, so these come from the publishers directly. */
export const signInArt = { wuthering_waves: manifest.scenes.wuwa.url, nte: manifest.scenes.nte.url, endfield: manifest.scenes['endfield-duo'].url }
/** One character for a page that is about one game, from the publishers as well. */
export const visitorArt = { wuthering_waves: wuwa[newest].scene || wuwa[newest].full, nte: nte['娜娜莉'].poster }
/** The games' own colours for their elements. An unknown one stays grey. */
const TINTS = { 衍射: '#c9ad62', 热熔: '#d0563c', 气动: '#35a58a', 湮灭: '#a8457a', 冷凝: '#4a8fc4', 导电: '#8a62c4', 灵: '#22ad9e', 咒: '#8a5fe0', 光: '#e0a21a', 暗: '#6a70b0', 相: '#3485dc', 魂: '#d6447f' }
export const tintOf = element => TINTS[element] || '#7b8794'

// The originals reach 3840 px and 6 MB. Each publisher's own image service hands out a smaller copy; an address that already asks for something stays.
const SMALLER = { 'prod-alicdn-community.kurobbs.com': '?x-oss-process=image/resize,w_1280/format,webp', 'web.hycdn.cn': '?x-oss-process=image/resize,w_1280/format,webp', 'bbs-upload.tajiduo.com': '?imageMogr2/thumbnail/1280x/format/webp', 'i0.hdslb.com': '@1280w.webp' }
const smaller = url => { const host = /^https:\/\/([^/?#]+)\/[^?#@]+\.(?:png|jpe?g|webp)$/i.exec(url)?.[1]; return host && Object.hasOwn(SMALLER, host) ? url + SMALLER[host] : url }
/** The pictures proven to be this event's own (src/game_assistant/sources/event_pictures.py), smallest first. */
export const ownPictures = event => (Array.isArray(event.own_images) ? event.own_images : []).filter(url => typeof url === 'string' && url).flatMap(url => [...new Set([smaller(url), url])])

/**
 * Every picture an event may show, best first. Posters, the schedule and the lists all take it from here.
 * The cover of a version notice says nothing about one of its events, so it is only used for a game without pictures here.
 */
export function eventPictures(event, snapshots = {}) {
  const found = [...ownPictures(event), standInOf(event, snapshots), heroArt(event.gameId)].filter(Boolean)
  return found.length ? found : eventArtwork(event, snapshots)
}

// Stand-ins for events without a picture of their own: paintings and places of the same game.
const PLACES = {
  wuthering_waves: Array.from({ length: 10 }, (_, index) => sceneArt(`wuwa-place-${index + 1}`)),
  nte: Array.from({ length: 10 }, (_, index) => sceneArt(`nte-city-${index + 1}`)),
  endfield: ['endfield', 'endfield-duo', 'endfield-dam'].map(sceneArt),
}
// A name of one character is an ordinary word, so it only counts between marks: 「心」, ：椿.
const names = (text, name) => name.length > 1 ? text.includes(name) : new RegExp(`[「：:·【]${name}(?:[」】，、\\s]|$)`).test(text)
const placeOf = (text, count) => [...text].reduce((sum, letter) => (sum * 31 + letter.codePointAt(0)) >>> 0, 7) % count
/** The character an event names in its title or, for a banner, among what it gives. */
function character(event) {
  const list = { nte, wuthering_waves: wuwa }[event.gameId], text = [event.name, ...(Array.isArray(event.aliases) ? event.aliases : [])].filter(Boolean).join('，')
  const found = list && Object.keys(list).find(name => names(text, name))
  return found ? (event.gameId === 'nte' ? nteArt(found, 'poster') : wuwaArt(found, 'scene')) || heroArt(event.gameId) : ''
}
const isPool = event => /唤取|寻访|棋盘|卡池|申领/.test((event.name || '') + (event.category || ''))
/**
 * The picture behind an event without one of its own. A banner shows the character it names, or only the
 * game itself; anything else keeps the same stand-in for as long as it keeps its name.
 */
export function eventStandIn(event) {
  const pool = PLACES[event.gameId]
  return character(event) || (!pool || isPool(event) ? heroArt(event.gameId) : pool[placeOf(event.name || '', pool.length)])
}
// Two events of one calendar only share a place when there are more events than places.
const shared = new WeakMap()
function standInOf(event, snapshots) {
  const rows = snapshots?.[event.gameId]?.events?.payload, pool = PLACES[event.gameId]
  if (!Array.isArray(rows) || !pool || isPool(event) || character(event)) return eventStandIn(event)
  if (!shared.has(rows)) {
    const taken = new Map(), free = new Set(pool)
    for (const row of rows) {
      const own = { ...row, gameId: event.gameId }
      if (!row?.name || taken.has(row.name) || ownPictures(own).length || isPool(own) || character(own)) continue
      if (!free.size) pool.forEach(place => free.add(place))
      let index = placeOf(row.name, pool.length); while (!free.has(pool[index])) index = (index + 1) % pool.length
      taken.set(row.name, pool[index]); free.delete(pool[index])
    }
    shared.set(rows, taken)
  }
  return shared.get(rows).get(event.name) || eventStandIn(event)
}

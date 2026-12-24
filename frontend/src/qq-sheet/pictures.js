import { reactive } from 'vue'
import { eventPictures, sceneArt } from '../web/app/art.js'

/** What the renderer can serve for this picture, and what turned out unreadable while it was drawn. */
export const createPictures = ({ images = [], art = [] } = {}) => reactive({ images: new Set(images), art: new Set(art), failed: new Set(), sizes: new Map(), missing: new Set() })

const nameOf = address => /^\/api\/art\/([a-z0-9_-]+)\.webp$/.exec(address)?.[1]
const usable = (pictures, address) => address && !pictures.failed.has(address)
const kept = (pictures, name, folder = '') => { const address = `/art/${folder}${name}.webp`; return name && pictures.art.has(name) && usable(pictures, address) ? address : '' }

/** The first of these scenes that is on the server. */
export function scene(pictures, ...names) {
  const found = names.map(name => kept(pictures, name)).find(Boolean) || ''
  if (names[0] && found !== `/art/${names[0]}.webp`) pictures.missing.add(names[0])
  return found
}

const PLACES = { wuthering_waves: 'wuwa-place-', nte: 'nte-city-' }
const places = gameId => gameId === 'endfield' ? ['endfield', 'endfield-duo', 'endfield-dam'].map(sceneArt)
  : Array.from({ length: 10 }, (_, index) => sceneArt(PLACES[gameId] + (index + 1)))

/** {event id: address or ''}: its own picture, that of its notice, then a scene of the game that no other event here shows. */
export function choosePictures(events, pictures, taken = []) {
  const chosen = {}, used = new Set(taken), rest = []
  for (const event of events) {
    const own = (event.own_images || []).map(address => kept(pictures, nameOf(address), 'event/') || (pictures.images.has(address) && usable(pictures, address) ? address : '')).find(Boolean)
    const picture = own || (event.image_urls || []).find(address => pictures.images.has(address) && usable(pictures, address))
    if (picture) { chosen[event.id] = picture; used.add(picture) } else rest.push(event)
  }
  const rows = {}
  for (const event of rest) (rows[event.gameId] ||= []).push({ ...event, own_images: [] })
  for (const event of rest) {
    if (event.own_images?.length) pictures.missing.add(event.name)
    // The same choice as the site's; the further places only settle two events wanting one scene.
    const wanted = [...eventPictures({ ...event, own_images: [] }, { [event.gameId]: { events: { payload: rows[event.gameId] } } }), ...places(event.gameId)]
    const there = [...new Set(wanted)].map(address => kept(pictures, nameOf(address), 'event/')).filter(Boolean)
    chosen[event.id] = there.find(address => !used.has(address)) || there[0] || ''
    used.add(chosen[event.id])
  }
  return chosen
}

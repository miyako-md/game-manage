import { firstPicture, scene } from './pictures.js'
import { GAMES } from './games.js'
import { landArt } from '../web/game/wuwa/exploration.js'

/** The top of every picture as approved: its scene, where that is cut, and for some the figure on a dark ground. */
const RIGHT = { left: '260px', top: '-60px', width: '940px' }
const TOPS = {
  lands: { art: 'scene-wuwa-place-10', at: '62% 50%' }, combat: { art: 'wuwa-scene-jiyan', at: '50% 24%' }, income: { art: 'scene-wuwa-place-7', at: '60% 50%' },
  areas: { art: 'scene-nte-city-5', at: '50% 50%' }, achievements: { art: 'nte-poster-mint', at: '50% 6%' }, houses: { art: 'scene-nte-city-3', at: '40% 50%' },
  cars: { art: 'scene-nte-car', at: '60% 0', low: true }, teams: { art: 'nte-poster-nanally', at: '50% 4%' },
  regions: { art: 'scene-endfield', at: '62% 50%' },
  challenges: { art: 'scene-endfield-steel', at: '50% 30%', light: .4, figure: 'endfield-full-chen', style: { left: '30px', top: '-150px', width: '1380px' } },
  ship: { art: 'scene-endfield-steel', at: '50% 30%', light: .4, figure: 'endfield-full-arclight', style: RIGHT },
  medals: { art: 'scene-endfield-dam', at: '50% 30%', light: .45, figure: 'endfield-full-laevatain', style: RIGHT },
}
export const isReport = kind => Object.hasOwn(TOPS, kind)

/** The approved picture, or the wide scene of the game while the server has not got it. */
export function reportTop(pictures, kind, game) {
  const { art, figure, style, ...cut } = TOPS[kind], src = scene(pictures, art), front = figure && firstPicture(pictures, figure)
  if (!src || (figure && !front)) return { src: scene(pictures, GAMES[game].scene), at: '50% 40%' }
  return { src, ...cut, ...(front && { figure: front, style }) }
}

/** The official picture of a region of 鸣潮, by the names of the website; one without its own shows the game. */
export const landPicture = (pictures, name) => scene(pictures, ...[/([a-z0-9_-]+)\.webp$/.exec(landArt(name))?.[1], GAMES.wuthering_waves.scene].filter(Boolean))

/** 66.56% as ['66', '.56%'], of which the second is written smaller; a word stays whole. */
export const percentParts = value => { const [, whole, rest] = /^([\d,]+)(.*)$/.exec(value) || ['', '', '']; return whole ? [whole, rest] : null }

/** The long names of a table's columns break where a reader would break them. */
const BREAKS = { 协议采录桩: ['协议', '采录桩'], 装备制造模板: ['装备制造', '模板'], 维修灵感点: ['维修', '灵感点'] }
export const columnName = label => BREAKS[label] || [label]

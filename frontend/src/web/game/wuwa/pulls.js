import { countText, periodStats } from '../../../gacha-analytics.js'
import { list, starCount } from '../../../wuwa-display.js'
import { gachaItemIcon } from '../../../wuwa-icons.js'
import { newestFirst } from '../../../role-order.js'
import { wuwaArt } from '../../app/art.js'
import { ROW } from '../../tools/pulls.js'
import { poolRows } from './gacha.js'
import { portraitOf } from './roles.js'

// Which rule of the draw plan belongs to a pool of the archive. The other pools have none here.
const RULES = { 1: 'limited', 2: 'weapon', 3: 'standard', 4: 'standard' }, WEAPONS = new Set(['2', '4', '9'])
const NOTES = { exact: '按导入时的记录计算，之后的抽卡没有计入。', lower_bound: '按导入时的记录计算。更早的记录可能缺失，实际抽数可能更多。' }
const statsOf = (archive, id) => list(archive?.analytics?.pools).find(pool => String(pool.id) === id)
/** The limit the reader wrote for a pool goes before the general rule. */
const capOf = (gauge, rules, id) => gauge?.max ?? rules?.[RULES[id]]?.hard ?? null

/** One entry per pool: how many pulls since the last five-star, as far as the imported records prove it. */
export function rounds(archive, rules) {
  return poolRows(archive).map(row => {
    const pity = list(archive.pools).find(pool => String(pool.pool) === row.id)?.pity || {}, known = countText(pity.count, pity.status) !== '未知', stats = statsOf(archive, row.id)
    return { key: row.id, label: row.name, count: known ? pity.count : null, least: pity.status === 'lower_bound', cap: capOf(row.gauge, rules, row.id), average: stats ? periodStats(stats).average : null, total: row.total ?? null, note: NOTES[known && pity.status] || '导入的记录还不能确定垫了多少抽。' }
  })
}

const picturesOf = name => [wuwaArt(name, 'scene'), wuwaArt(name)].filter(Boolean)
/** A small square icon is only a face for a character; a weapon is shown whole. */
const shownAs = (item, art, icon) => item ? { pictures: [...art, icon].filter(Boolean) } : { pictures: art, faces: [icon].filter(Boolean), look: 'glow' }
/** The five-stars a third party summed up. They stand in while no single pull was imported; the count is what that source says. */
export function summaryPulls(archive, rules) {
  const caps = new Map(poolRows(archive).map(row => [row.id, capOf(row.gauge, rules, row.id)]))
  return list(archive?.aggregates?.items).filter(item => item.name && item.kind !== 'current_count').map(item => {
    const pool = String(item.pool), art = picturesOf(item.name), thing = !art.length && (item.resource_type === '武器' || WEAPONS.has(pool))
    return { name: item.name, vague: false, item: thing, count: item.period_count > 0 ? item.period_count : null, cap: caps.get(pool) ?? rules?.[RULES[pool]]?.hard ?? null, ...shownAs(thing, art, gachaItemIcon(item)) }
  })
}
/** Every five-star of the archive, newest first. Times keep the clock of their source, so they are compared as text. */
export function goldPulls(archive, rules) {
  const types = new Map(list(archive?.gold).map(row => [row.name, row.resource_type]))
  const caps = new Map(poolRows(archive).map(row => [row.id, capOf(row.gauge, rules, row.id)]))
  const row = (name, pool, count, time) => {
    const art = picturesOf(name), item = !art.length && (types.get(name) === '武器' || WEAPONS.has(pool))
    return { name: name || '名称未知', vague: !name, item, count: count > 0 ? count : null, cap: caps.get(pool) ?? null, time: time || '', ...shownAs(item, art, gachaItemIcon({ name, resource_type: types.get(name) })) }
  }
  const pools = list(archive?.analytics?.pools)
  const all = pools.length ? pools.flatMap(pool => list(pool.events).map(event => row(event.name, String(pool.id), event.interval, event.time))) : list(archive?.gold).map(gold => row(gold.name, String(gold.pool), null, gold.time))
  return all.sort((a, b) => b.time.replace('T', ' ').localeCompare(a.time.replace('T', ' ')))
}

/** The reader's own five-star characters, newest first. They stand in while no pull was imported. */
export const ownedCards = (roles, limit = ROW) => list(roles).filter(role => starCount(role.star_level) === 5 && wuwaArt(role.name) && !/^漂泊者/.test(role.name)).sort(newestFirst('wuthering_waves')).slice(0, limit)
  .map(role => ({ name: role.name, note: role.chain == null ? '' : role.chain ? `共鸣链 ${role.chain}` : '未解锁共鸣链', pictures: picturesOf(role.name), faces: portraitOf(role), look: 'glow' }))

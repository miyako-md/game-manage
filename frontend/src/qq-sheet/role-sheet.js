import { parseBeijingTime } from '../calendar.js'
import { driveCells, driveShape } from '../nte-drive-shapes.js'
import { clock } from '../web/app/format.js'
import { longDate } from './calendar-sheet.js'
import { GAMES } from './games.js'
import { readScore } from './role-score.js'

const rows = value => Array.isArray(value) ? value.filter(row => row && typeof row === 'object') : []
const known = value => value != null && value !== '' && value !== '未知' && value !== '未提供'
/** 终末地 writes some names as {key, value}. */
const named = value => { const found = value && typeof value === 'object' ? value.name ?? value.value ?? value.key : value; return known(found) ? String(found) : '' }
const RARITY = { 3: '三星', 4: '四星', 5: '五星', 6: '六星' }
export const rarityText = value => RARITY[value] || (known(value) && /^[SAB]$/.test(value) ? `${value} 级` : '')
const isZero = value => /^[+-]?0+(?:\.0+)?%?$/.test(String(value ?? '').trim())
const day = (time, now) => longDate(time) === longDate(now) && Math.abs(now - time) < 864e5 ? clock(time) : `${longDate(time)} ${clock(time)}`
/** A long name needs the room of the second line. */
export const nameSize = name => [176, 176, 176, 150, 124, 108][[...name].length] || ([...name].length > 12 ? 64 : 92)
export const shorten = (text, most) => { const letters = [...(text || '')]; return letters.length > most ? `${letters.slice(0, most - 1).join('')}…` : text }
export const roleName = row => row.form ? `${row.name} ${row.form}` : row.name

/** When what is shown was read. A detail read before the list says so; a failed reading says where it stands still. */
export function timeLine(source, observed, what, now) {
  const at = parseBeijingTime(source?.fetched_at), own = parseBeijingTime(observed?.fetched_at)
  const main = at == null ? '没有可用的更新时间' : `${source.stale ? '数据停在' : '数据更新于'} ${day(at, now)}`
  if (!observed) return main
  if (own == null) return `${main}，${what}没有读取时间`
  if (at == null) return `${what}是 ${day(own, now)} 读到的`
  if (observed.stale) return `${main}，${what}最近一次读取失败，还是 ${day(own, now)} 的`
  if (own < at - 60000) return `${main}，${what}是 ${day(own, now)} 读到的`
  return own > at && !source.stale ? `数据更新于 ${day(own, now)}` : own > at + 60000 ? `${main}，${what}是 ${day(own, now)} 读到的` : main
}

const short = name => String(name ?? '').replace(/加成$/, '').replace(/百分比$/, '加成')
const stat = row => ({ name: short(row.name ?? row.attribute_name), key: row.name ?? row.attribute_name, value: known(row.value ?? row.attribute_value) ? String(row.value ?? row.attribute_value) : '未知', icon: row.icon_url || '' })
/** Three large numbers, then the rest. A missing one is replaced by the next; one that is 0 is only counted. */
function stats(list, wanted) {
  const all = rows(list).map(stat).filter(row => known(row.key)), there = all.filter(row => !isZero(row.value))
  const find = key => there.find(row => row.key === key)
  const big = wanted.map(find).filter(Boolean).slice(0, 3)
  return { big, rest: there.filter(row => !big.includes(row)), zeros: all.length - there.length }
}

const skillOf = row => ({ name: named(row.name) || named(row.skill?.name) || '名字未知', level: known(row.level) ? String(row.level) : '未知', icon: row.icon_url || row.skill?.icon_url || '' })
const line = (...parts) => parts.filter(Boolean).join('，')
const level = value => known(value) ? `${value} 级` : '等级未知'
const step = (word, value, unit = '') => known(value) ? `${word} ${value}${unit}` : `${word}${/[A-Z]$/.test(word) ? ' ' : ''}未知`

const WUWA_SKILLS = ['常态攻击', '共鸣技能', '共鸣回路', '共鸣解放', '变奏技能']
function wuwa({ entry, detail }, view) {
  const role = detail?.role || {}, element = entry.attribute || role.attribute_name || ''
  view.facts = [element, role.weapon_type_name || entry.weapon_type_name, rarityText(role.star_level ?? entry.star_level)]
  const chains = rows(detail?.chain_list), chain = chains.length && chains.every(row => typeof row.unlocked === 'boolean') ? chains.filter(row => row.unlocked).length : entry.chain
  view.pips = { count: known(chain) ? chain : null, of: 6, shape: 'ring', text: known(chain) ? `共鸣链 ${chain} / 6` : '共鸣链未知' }
  if (!detail) return
  Object.assign(view, stats(detail.role_attribute_list, ['暴击', '暴击伤害', `${element}伤害加成`, '攻击', '共鸣效率', '生命', '防御']))
  const order = ['攻击', '生命', '防御', '共鸣效率']; view.rest.sort((a, b) => (order.indexOf(a.key) + 1 || 9) - (order.indexOf(b.key) + 1 || 9))
  view.factIcon = rows(detail.role_attribute_list).find(row => row.attribute_name === `${element}伤害加成`)?.icon_url || ''
  const arms = detail.weapon_data, weapon = arms?.weapon
  view.gearTitle = '武器和技能'
  view.gear = weapon ? { name: named(weapon.weapon_name) || '武器名字未知', icon: weapon.weapon_icon || '', text: line(level(arms.level), step('谐振', arms.reson_level, ' 阶')), stats: rows(arms.main_prop_list).map(stat) } : null
  // The other entries are passive and have no level.
  const skills = rows(detail.skill_list), typed = WUWA_SKILLS.map(type => skills.find(row => row.skill?.type === type) && { ...skillOf(skills.find(row => row.skill?.type === type)), name: type }).filter(Boolean)
  view.skills = typed.length ? typed : skills.map(skillOf).filter(row => row.level !== '未知').slice(0, 5)
  const echoes = rows(detail.phantom_data?.equip_phantom_list), subs = echo => Array.isArray(echo.sub_props) && echo.sub_props.length ? echo.sub_props : null
  view.score = readScore('wuthering_waves', detail.assessment, detail.phantom_data?.equip_phantom_list, echoes.map(item => ({ item, rows: subs(item) })))
  view.piecesTitle = '声骸'
  view.pieces = echoes.map(echo => ({ id: echoes.indexOf(echo), name: named(echo.phantom_prop?.name) || '声骸名字未知', icon: echo.phantom_prop?.icon_url || '', tag: known(echo.cost) ? `C${echo.cost}` : '',
    main: rows(echo.main_props).map(stat), badge: view.score.badge(echo), unscored: `${level(echo.level)}，未评分`,
    sub: subs(echo)?.map((row, index) => ({ ...stat(row), good: view.score.effective(echo, `sub_props:${index}`) === true })) }))
  view.noPieces = '没有声骸数据'
  const sets = new Map(); for (const { fetter_detail: set } of echoes) if (named(set?.name)) sets.set(named(set.name), { icon: set.icon_url || sets.get(named(set.name))?.icon || '', count: (sets.get(named(set.name))?.count || 0) + 1 })
  const [first] = [...sets.values()].sort((a, b) => b.count - a.count), sums = rows([...rows(detail.equip_phantom_attribute_list), ...rows(detail.equip_phantom_add_prop_list)]).map(stat).filter(row => known(row.key) && !isZero(row.value))
  if (echoes.length) view.set = { icon: first?.icon || '', text: line(...[...sets].sort((a, b) => b[1].count - a[1].count).map(([name, { count }]) => `${name} ${count} 件`), step('总 COST', detail.phantom_data.cost), echoes.length < 5 ? `只装了 ${echoes.length} 件声骸` : ''),
    note: sums.length ? `声骸合计：${sums.map(row => `${row.name} ${row.value}`).join('，')}` : '' }
}

function nte({ entry }, view) {
  view.facts = [entry.element, rarityText(entry.quality)]
  const { awaken_level: awaken, mix_level: mix } = entry
  view.pips = { count: known(awaken) ? awaken : null, of: 6, shape: 'slash', text: line(step('觉醒', awaken), step('混频', mix)) }
  if (![entry.properties, entry.skills].some(list => rows(list).length) && !entry.weapon && !entry.suit) { view.bare = true; return }
  Object.assign(view, stats(entry.properties, ['暴击率', '暴击伤害', '攻击力', '充能效率', '环合强度', '生命值', '防御力']))
  const { weapon, suit } = entry
  view.gearTitle = '弧盘和战技'
  view.gear = weapon ? { name: named(weapon.name) || '弧盘名字未知', icon: weapon.icon_url || '', text: line(level(weapon.level), step('突破', weapon.breakthrough_level), step('混频', weapon.mix_level)), stats: rows(weapon.properties).map(stat) } : null
  view.noGear = '没有弧盘数据'
  view.skills = rows(entry.skills).map(skillOf); view.city = rows(entry.city_skills).map(skillOf)
  const core = rows(suit?.core), pieces = [...core, ...rows(suit?.pie)], subs = piece => rows(piece.properties).length ? rows(piece.properties) : null
  view.score = readScore('nte', entry.assessment, suit, pieces.map(item => ({ item, rows: subs(item) })))
  view.piecesTitle = '卡带和驱动'
  view.pieces = pieces.map((piece, index) => {
    const cells = core.includes(piece) ? null : driveShape(piece.id), count = driveCells(piece.id)
    return { id: index, name: named(piece.name) || '名字未知', icon: core.includes(piece) ? piece.icon_url || suit.icon_url || '' : '', cells, tag: core.includes(piece) ? '卡带' : count ? `${count} 格` : '驱动', main: rows(piece.main_properties).map(stat), badge: view.score.badge(piece), unscored: '未评分',
      sub: subs(piece)?.map(row => ({ ...stat(row), good: view.score.effective(piece, `sub:${String(row.id ?? '').toLowerCase()}`) === true })) }
  })
  view.noPieces = '没有卡带和驱动数据'
  if (named(suit?.name)) view.set = { icon: suit.icon_url || '', text: line(named(suit.name) + (known(suit.activation_count) ? ` ${suit.activation_count} 件` : ''), pieces.length ? '' : '没有读到每一件') }
}

const SLOTS = [['bodyEquip', '护甲'], ['armEquip', '护手'], ['firstAccessory', '配件一'], ['secondAccessory', '配件二']]
const effect = value => typeof value === 'string' ? value.trim().replace(/<@(ba\.vup|tips\.purple|tips\.orange)>([^<>]*)<\/>/g, '$2') : ''
function endfield({ entry }, view) {
  view.facts = [named(entry.profession), named(entry.property), rarityText(entry.rarity)]
  const phase = entry.evolve_phase
  view.pips = { count: known(phase) ? phase : null, of: 4, shape: 'square', text: line(step('精英阶段', phase), step('潜能', entry.potential)) }
  const [, year, month, date] = /^(\d{4})-(\d\d)-(\d\d)/.exec(entry.obtained_at && parseBeijingTime(entry.obtained_at) != null ? new Date(parseBeijingTime(entry.obtained_at) + 288e5).toISOString() : '') || []
  view.obtained = year ? `${year}年${+month}月${+date}日 获得` : ''
  const { weapon, equipment, tactical_item: tactical } = entry, skills = rows(entry.skills)
  if (!weapon && !rows(equipment).length && !skills.length && !tactical) { view.bare = true; return }
  view.gearTitle = '武器和技能'
  view.gear = weapon ? { name: named(weapon) || '武器名字未知', icon: weapon.icon_url || '', text: line(level(weapon.level), step('精炼', weapon.refine_level)), stats: [] } : null
  if (weapon?.gem) view.gem = { name: named(weapon.gem) || '基质', terms: rows(weapon.gem.terms).map(term => ({ name: named(term) || '名字未知', value: known(term.cost) ? `+${term.cost}` : '' })) }
  view.skills = skills.map(skillOf)
  view.mastery = skills.filter(row => row.mastery > 0).map(row => `${skillOf(row).name}已专精 ${row.mastery} 级`).join('，')
  const worn = rows(equipment), slot = (label, item) => ({ label, name: item ? named(item) || '名字未知' : Array.isArray(equipment) ? '没有装备' : '还没有读到', text: item ? level(item.level) : '', icon: item?.icon_url || '' })
  const used = new Set()
  view.equipment = SLOTS.map(([id, label]) => { const item = worn.find(row => row.slot === id); if (item) used.add(item); return slot(label, item) })
  // A slot this program does not know stays visible.
  view.equipment.push(...worn.filter(row => !used.has(row)).map(row => slot(named(row.slot_label) || named(row.slot_name) || '其他', row)))
  if (tactical) view.tactical = { name: named(tactical) || '名字未知', rarity: rarityText(tactical.rarity), text: [effect(tactical.active_effect), effect(tactical.passive_effect)].filter(Boolean).join('') || '没有效果说明' }
}

/** Everything the picture of one character shows, in words. */
export function readRole(snapshot, now) {
  const { game, display_data: data } = snapshot, { entry, detail, source, observed } = data
  const name = shorten(roleName({ name: named(entry.name) || '名字未知', form: data.form }), 30), view = { game, name, facts: [], big: [], rest: [], zeros: 0, skills: [], city: [], pieces: null, noGear: '没有武器数据' }
  const newer = (parseBeijingTime(observed?.fetched_at) ?? 0) > (parseBeijingTime(source?.fetched_at) ?? 0) && detail
  view.level = [newer ? detail.role?.level ?? detail.level : null, entry.level, detail?.role?.level, detail?.level].find(known) ?? null
  ;({ wuthering_waves: wuwa, nte, endfield })[game](data, view)
  view.bare ||= game === 'wuthering_waves' && !detail
  view.facts = view.facts.filter(known)
  view.time = timeLine(source, observed, { wuthering_waves: '属性和声骸', nte: '详情', endfield: '武器和装备' }[game], now)
  view.guide = data.guide && `${GAMES[game].name} ${data.guide} 攻略`
  return view
}

const TOP = { wuthering_waves: ['五星', 5, 90], nte: ['S 级', 'S', 80], endfield: ['六星', 6, 90] }
const RANK = { wuthering_waves: value => known(value) ? `${value} 链` : '链数未知', nte: value => step('觉醒', value), endfield: value => step('潜能', value) }
/** The list: the first six large, the others small. */
export function readRoster(snapshot, now) {
  const { game, display_data: { entries, source, command } } = snapshot, [word, top, most] = TOP[game]
  const people = game === 'endfield' ? '干员' : '角色', count = entries.length, best = entries.filter(row => row.grade === top).length, unrated = entries.filter(row => row.grade == null).length
  const levels = entries.map(row => row.level).filter(known), full = Math.max(most, ...levels), done = levels.filter(value => value >= full).length, unread = count - levels.length
  const say = (text, unknown, what) => unknown === count ? '' : text + (unknown ? `（${unknown} 名${what}未知）` : '')
  return {
    title: GAMES[game].name + people, command, time: timeLine(source, null, '', now), empty: count ? '' : `读到的数据里没有${people}`,
    text: count ? line(`${count} 名${people}`, say(`${word} ${best} 名`, unrated, game === 'nte' ? '级别' : '稀有度'), say(`${full} 级 ${done} 名`, unread, '等级')) : '',
    rows: entries.map((row, index) => {
      const rank = RANK[game](row.rank), extra = index >= 6 || row.phase == null ? '' : game === 'nte' ? `混频 ${row.phase}` : `精英 ${row.phase}`
      return { id: index, art: row.art, icon: row.icon_url, big: row.big_url, name: shorten(roleName(row), index < 6 ? 18 : 14), top: row.grade === top, words: game === 'endfield' ? [level(row.level), extra, rank].filter(Boolean) : [level(row.level), rank, extra].filter(Boolean) }
    }),
  }
}

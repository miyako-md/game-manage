import { rows } from '../../../endfield-reports.js'

const SLOTS = [['bodyEquip', '护甲'], ['armEquip', '护手'], ['firstAccessory', '配件一'], ['secondAccessory', '配件二']]
/** The four slots in order, then what an older record gives without a known slot. An empty slot has no item: unknown, not unequipped. */
export function equipmentRows(operator) {
  const equipment = rows(operator?.equipment), used = new Set()
  const slots = SLOTS.map(([id, label]) => { const item = equipment.find(row => row.slot === id) || null; if (item) used.add(item); return { key: id, label, item } })
  return [...slots, ...equipment.filter(item => !used.has(item)).map((item, index) => ({ key: `extra-${index}`, label: item.slot_label || item.slot_name || item.slot || '来源没有标明槽位', item }))]
}

const text = value => typeof value === 'string' && value.trim() ? value : null
// Three colour markers seen in live effect texts. Only a complete, flat pair is removed;
// unknown markers and the source's {parameters} stay as they are.
const effect = value => text(value)?.replace(/<@(ba\.vup|tips\.purple|tips\.orange)>([^<>]*)<\/>/g, '$2') ?? null
export function tacticalItem(item) {
  if (!item) return null
  const effects = [['主动效果', effect(item.active_effect)], ['被动效果', effect(item.passive_effect)]].filter(([, value]) => value)
  return { name: text(item.name) || '名称未提供', rarity: item.rarity, icon_url: item.icon_url, effects, hasParameters: effects.some(([, value]) => /\{[^{}]+\}/.test(value)) }
}

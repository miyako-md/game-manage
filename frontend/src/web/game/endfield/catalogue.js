import { rows, shown } from './profile.js'

export const CATALOGUE_KINDS = [['characters', '干员'], ['weapons', '武器'], ['equipment', '装备'], ['tactical', '战术物品'], ['materials', '养成材料']]
const KEYS = { characters: 'chars', weapons: 'weapons', equipment: 'equips', tactical: 'tacticalItems' }
export const labelOf = value => value && typeof value === 'object' ? shown(value.value ?? value.name ?? value.key) : shown(value)

/** The entries of one kind. Materials come in three groups that share items, so each number is listed once. */
export function catalogueRows(kind, payload) {
  if (kind !== 'materials') return rows(payload?.[KEYS[kind]])
  const seen = new Set(), found = []
  for (const key of ['materials', 'charExpMaterials', 'weaponExpMaterials']) {
    const group = payload?.[key]
    if (!group || typeof group !== 'object' || Array.isArray(group)) continue
    for (const item of Object.values(group)) {
      if (!item || typeof item !== 'object') continue
      const id = String(item.id ?? '')
      if (id && seen.has(id)) continue
      if (id) seen.add(id)
      found.push(item)
    }
  }
  return found
}
export function searchRows(list, query) {
  const term = query.trim().toLowerCase()
  return term ? list.filter(item => [item.name, item.id].some(value => String(value ?? '').toLowerCase().includes(term))) : list
}
const SUMMARY = { characters: ['rarity', 'property', 'profession'], weapons: ['rarity', 'type'], equipment: ['rarity', 'type', 'level'], tactical: ['rarity'], materials: ['rarity'] }
export const summaryOf = (kind, item) => SUMMARY[kind].map(key => labelOf(item[key])).filter(value => value !== '未知').join('，')
export const descriptionOf = (kind, item) => ({ weapons: item.description || item.function, equipment: item.function, tactical: item.activeEffect || item.passiveEffect })[kind] || ''
/** The details of one entry as [label, value] rows; what the source left out is left out here too. */
export function detailsOf(kind, item) {
  const list = (label, values) => values.length ? [[label, values.join('\n')]] : []
  const text = (label, value) => value ? [[label, value]] : []
  return [['编号', item.id], ...({
    characters: () => [...text('武器类别', item.weaponType && labelOf(item.weaponType)), ...list('技能', rows(item.skills).map(skill => shown(skill.name) + (skill.desc ? `：${skill.desc}` : '')))],
    weapons: () => [...text('说明', item.description), ...text('用途', item.function), ...list('技能', rows(item.skills).map(labelOf))],
    equipment: () => [...text('装备效果', item.function), ...list('属性', rows(item.properties).map(labelOf))],
    tactical: () => [...text('主动效果', item.activeEffect), ...text('被动效果', item.passiveEffect)],
    materials: () => [...(item.exp != null ? [['经验', item.exp]] : []), ...(item.startLevel != null || item.maxLevel != null ? [['适用等级', `${shown(item.startLevel)} 至 ${shown(item.maxLevel)}`]] : [])],
  })[kind]()]
}

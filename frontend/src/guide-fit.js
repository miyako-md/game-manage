// Explicit examples transcribed from reviewed sections. Never infer a lineup
// by collecting every name in a paragraph containing alternatives.
import catalog from '../../src/game_assistant/guide-fit.json' with { type: 'json' }

export const wuwaForms = Object.entries(catalog.wuthering_waves.ids).map(([id, label]) => {
  const rover = label.endsWith('漂泊者')
  return {id, name:rover ? '漂泊者' : label, attribute:rover ? label.slice(0,-3) : '', pending:true}
})

export function guideFit(game, guide, roles = []) {
  const index = catalog[game]
  const data = game === 'endfield' || guide?.image_review || guide?.supplement_url ? guide : index?.guides[guide?.id]
  const names = new Set(), equipment = new Set()
  for (const role of Array.isArray(roles) ? roles : []) {
    if (!role || typeof role !== 'object') continue
    const id = String(role.character_id ?? role.role_id ?? role.id ?? '')
    const raw = String(role.name || role.role_name || '').trim()
    const name = index?.ids[id] || index?.aliases[raw] || raw
    if (typeof name === 'string' && name) names.add(name)
    const weapon = role.weapon_data?.weapon?.weapon_name || role.weapon?.name || role.weapon?.weapon_name || role.weapon_name
    if (typeof weapon === 'string' && weapon.trim()) {
      const title = weapon.trim()
      equipment.add(game==='nte' ? title.replace(/^「(.*)」$/u,'$1') : title)
    }
  }
  const teams = (data?.teams || []).map(lineup => ({
    names: lineup, matched: lineup.filter(n => names.has(n)), missing: lineup.filter(n => !names.has(n)),
  })).sort((a,b) => b.matched.length - a.matched.length)
  const weapons = (data?.weapons || []).map(name => ({name,owned:equipment.has(name)}))
    .sort((a,b) => Number(b.owned) - Number(a.owned))
  return {teams,weapons,hasRoster:!!names.size,hasWeapons:!!equipment.size}
}

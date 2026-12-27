// Reports live on authorized responses only. Never lift one out of role data.
const matches = (key, id) => (typeof key === 'string' || Number.isSafeInteger(key)) && String(key) === id

// Legacy equipment may lack a name or definition. Never merge an explicit conflict.
export function matchesOperator(selected, detail) {
  if (!selected || !detail || selected.identity_conflict || detail.identity_conflict) return false
  return ['id', 'char_id', 'name'].every(key =>
    !selected[key] || !detail[key] || matches(detail[key], String(selected[key])))
}

export function progressFor(game, response, character, requestKey = '') {
  if (!response?.fetched_at || response.stale || response.error || response.reading || response.readError ||
      (response.game_id && response.game_id !== game) ||
      (response.state && !['ok', 'success'].includes(response.state))) return null
  const id = String(character ?? '')
  if (!id || id.trim() !== id) return null
  let report = response.role_progress
  if (game === 'nte') {
    const entries = response.payload?.entries
    if (!Array.isArray(entries) || entries.filter(row => matches(row?.id, id)).length !== 1 ||
        !report || !Object.hasOwn(report, id)) return null
    report = report[id]
  } else if (game === 'wuthering_waves') {
    if (!requestKey || requestKey !== response.progressKey || !matches(response.payload?.character_id, id) ||
        !matches(response.payload?.data?.role?.role_id, id)) return null
    const element = String(response.progressAttribute ?? '').trim()
    if (report?.form_attribute && ['冷凝', '热熔', '导电', '气动', '衍射', '湮灭'].includes(element) &&
        report.form_attribute !== element) return null
  } else if (game === 'endfield') {
    if (!matches(response.operator?.id, id) || !response.operator.char_id ||
        response.operator.identity_conflict || matches(response.operator.char_id, id)) return null
  } else return null
  return typeof report?.title === 'string' && report.title.trim() && Array.isArray(report.lines) &&
    report.lines.length && report.lines.every(line => typeof line === 'string' && line.trim()) ? report : null
}

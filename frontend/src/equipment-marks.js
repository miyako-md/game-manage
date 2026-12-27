import { driveCells } from './nte-drive-shapes.js'

/** Match raw array slots before any empty rows are filtered for display. */
export function pieceMark(marks, position, limit, count) {
  const found = marks.filter(row => row?.position === position)
  if (found.length !== 1) return null
  const [row] = found
  if (row.limit !== limit || !Array.isArray(row.tones) ||
      row.tones.some(tone => !['high', 'low', 'none', ''].includes(tone)) ||
      (row.tones.length && row.tones.length !== count)) return null
  return row
}

// null means the existing scoring tool owns the list. An empty map means
// the reviewed section has no reliable item scores: never mix the two.
export function equipmentMarks(game, marks, worn) {
  if (!Array.isArray(marks) || !['nte', 'wuthering_waves'].includes(game)) return null
  const result = new Map()
  function collect(items, offset, field, limitOf) {
    if (!Array.isArray(items)) return
    items.forEach((item, index) => {
      if (!item || typeof item !== 'object') return
      const limit = limitOf(item)
      if (game === 'nte' && ![20, 30, 40, 100].includes(limit)) return
      const count = Array.isArray(item[field]) ? item[field].length : 0
      const row = pieceMark(marks, index + offset + 1, limit, count)
      if (!row || !['', 'change', 'ok'].includes(row.main) ||
        (row.tip != null && typeof row.tip !== 'string')) return
      if (row.score !== null && (typeof row.score !== 'string' ||
        !/^(?:0|[1-9]\d{0,2})\.\d{2}$/.test(row.score) || Number(row.score) > limit)) return
      if (row.grade != null && (row.score === null ||
        !['C', 'B', 'A', 'S', 'SS', 'SSS', 'ACE', ...(game === 'nte' ? ['D'] : [])].includes(row.grade))) return
      const headline = row.main === 'ok' ? '主属性合适'
        : row.main === 'change' && !row.tip?.includes('主属性') ? '建议换主属性' : ''
      const advice = [headline, row.tip].filter(Boolean).join('，')
      result.set(item, { value: row.score, max: limit, grade: row.grade,
        main: row.main, tip: row.tip, advice, tones: row.tones })
    })
  }
  if (game === 'nte') {
    collect(worn?.core, 0, 'properties', () => 100)
    collect(worn?.pie, Array.isArray(worn?.core) ? worn.core.length : 0, 'properties', item => 10 * driveCells(item.id))
  } else collect(worn, 0, 'sub_props', () => 50)
  return result
}

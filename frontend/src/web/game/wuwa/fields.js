import { fieldLabels, sourceDateTime, value } from '../../../wuwa-display.js'

// The source adds fields at any time. Known ones get a Chinese name; the rest are kept apart under their own key.
const HIDDEN = /(?:icon|pic|image|_url|^sort$|^provenance$)/
export const isScalar = item => item == null || typeof item !== 'object'
const visible = data => Object.entries(data).filter(([key]) => !HIDDEN.test(key))
/** Source times are written in Beijing time, booleans as 是 or 否, a missing value as 未知. */
export const fieldText = item => sourceDateTime(item) ?? String(value(item))
export const fieldName = key => fieldLabels[key] || fieldLabels[String(key).split('.').pop()] || key

/** What FieldTree.vue shows of an object: plain values, nested parts, and what has no name yet. */
export function fieldsOf(data, exclude = []) {
  const entries = plainObject(data) ? visible(data).filter(([key]) => !exclude.includes(key)) : [], named = entries.filter(([key]) => fieldLabels[key])
  return { flat: named.filter(([, item]) => isScalar(item)).map(([key, item]) => [fieldLabels[key], fieldText(item)]), nested: named.filter(([, item]) => !isScalar(item)).map(([key, item]) => [fieldLabels[key], item]), other: entries.filter(([key]) => !fieldLabels[key]) }
}
export const plainObject = data => !!data && typeof data === 'object' && !Array.isArray(data)
/** A few named plain values read as one line: 数量 3，总量 10. Anything larger gives ''. */
export function oneLine(data) {
  if (!plainObject(data)) return ''
  const rows = visible(data)
  return rows.length && rows.length <= 4 && rows.every(([key, item]) => fieldLabels[key] && isScalar(item)) ? rows.map(([key, item]) => `${fieldLabels[key]} ${fieldText(item)}`).join('，') : ''
}

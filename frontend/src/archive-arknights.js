import { parseBeijingTime } from './calendar.js'
import { isArchiveText } from './archive-field.js'

function role(value) {
  if (value == null || value === '') return ''
  if (Number.isSafeInteger(value)) value = String(value)
  if (typeof value !== 'string' || !/^\d{1,20}$/.test(value.trim()))
    throw Error('明日方舟 UID 应为 1 至 20 位数字，长 UID 请使用字符串')
  return value.trim()
}

// Never flatten the whole file. ArkRecord and AceDroidX also contain other
// games, multiple roles, and possibly unrelated personal data.
function accounts(doc) {
  if (!doc || doc.reason || (doc.code != null && doc.code !== 0))
    throw Error('请选择有效的明日方舟寻访记录文件')
  if (doc.format === 'arknights-page-history' && doc.version !== 1)
    throw Error('暂不支持此版本的寻访页导出文件')
  if (Array.isArray(doc?.arknights))
    return doc.arknights.map(account => ({ uid:role(account?.uid), rows:account?.list }))
  if (doc?.gacha?.arknights)
    return Object.entries(doc.gacha.arknights).map(([id, account]) => ({ uid:role(id), rows:account?.char }))
  const rows = Array.isArray(doc) ? doc : doc?.data?.list ?? doc?.list ?? doc?.records
  const ids = new Set([doc?.uid, doc?.info?.uid, doc?.data?.uid, rows?.[0]?.uid].map(role).filter(Boolean))
  if (ids.size > 1) throw Error('寻访文件中存在不同的 UID，请按角色分别导入')
  return [{ uid:[...ids][0] || '', rows }]
}

export function arknightsUids(document) {
  // File association can happen before the user supplies or chooses a UID.
  // Check a sample first so an unrelated JSON file cannot be remembered.
  const candidates = accounts(document).filter(a => Array.isArray(a.rows) && a.rows.length)
  if (!candidates.length) throw Error('文件中没有明日方舟寻访记录')
  for (const {rows,uid} of candidates)
    readDraw(rows[0], 0, uid, document.format === 'arknights-page-history', '', new Set())
  return candidates.map(a => a.uid).filter(Boolean)
}

// A short ASCII key for arbitrary banner names, including non-ASCII reruns.
function bannerKey(text) {
  let hash = 0xcbf29ce484222325n
  for (const char of text)
    hash = BigInt.asUintN(64, (hash ^ BigInt(char.codePointAt(0))) * 0x100000001b3n)
  return hash.toString(36)
}

export function arknightsPoolKey(bannerOrId) {
  return 'other:' + bannerKey(field(bannerOrId, '独立卡池名称或编号'))
}

function poolFor(category, banner, bannerId, warnings) {
  const group = String(category || '').replace(/\s/g, '').toLowerCase()
  const label = group || banner
  if (/^(normal|(?:常驻|限时)?标准寻访)$/.test(label)) return 'normal'
  if (/^(classic|(?:常驻)?中坚寻访|中坚甄选)$/.test(label)) return 'classic'
  if (!group) warnings.add('缺少分类的卡池按各期独立统计。')
  return arknightsPoolKey(bannerId ?? banner)
}

function timestamp(value) {
  if (typeof value === 'string' && /^\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d/.test(value))
    return parseBeijingTime(value)
  if (typeof value !== 'string' && typeof value !== 'number') return null
  if (/^\d{10}$/.test(value)) return Number(value) * 1000
  if (/^\d{13}$/.test(value)) return Number(value)
  return null
}

// Page exports and older tools only know the second. This tells them apart from
// a millisecond timestamp that happens to end in .000.
const hasMilliseconds = value => /^\d{13}$|:\d\d\.\d{3}/.test(value)

function field(value, name) {
  if (!isArchiveText(value)) throw Error(name + '无效')
  return value.trim()
}

function normalize(row, character, position, format, fallback, warnings) {
  if (!character || typeof character !== 'object') throw Error('干员记录无效')
  const isLog = format === 'arklog'
  const fromPage = format === 'page'
  const banner = field(row.poolName ?? row.pool, '卡池名')
  const name = field(isLog ? row.item : character.charName ?? character.name, '干员名')
  const instant = isLog ? row.time : row.gachaTs ?? row.ts
  const ts = timestamp(instant)
  if (!Number.isSafeInteger(ts) || ts < Date.UTC(2019, 0, 1)) throw Error('寻访时间无效')
  if (!Number.isInteger(position) || position < 0 || position > 9) throw Error('十连位置应为 0 至 9')
  const raw = fromPage ? character.rank : character.rarity
  const rank = fromPage || isLog ? raw : Number.isInteger(raw) ? raw + 1 : NaN
  if (fromPage && rank === null) warnings.add('官网样式无法识别的干员标为未知星级。')
  else if (!Number.isInteger(rank) || rank < 3 || rank > 6) throw Error('星级无效')
  // arklog embeds the original identifiers in poolId:charId:milliseconds:pos.
  // Some snapshots have fallback IDs, so only use a fully matching tuple.
  const parts = isLog && typeof row.id === 'string'
    ? row.id.match(/^([\w.-]{1,128}):(char_[\w.-]{1,123}):(\d{13}):([0-9])$/) : null
  const tuple = parts && +parts[3] === ts && +parts[4] === position ? parts : null
  const rawPoolId = row.poolId ?? tuple?.[1]
  const bannerId = rawPoolId == null ? null : field(rawPoolId, '卡池 ID')
  const itemId = character.charId ?? tuple?.[2]
  const pool = poolFor(row.category || row.poolKey || fallback, banner, bannerId, warnings)
  const wholeSecond = !fromPage && !bannerId && ts % 1000 === 0 && hasMilliseconds(instant)
  const result = {
    // The site can replace “未知寻访” with the final name after a banner opens.
    // A legacy or screen export has only the timestamp and ten-pull position.
    id: 'ak:' + ts + ':' + position + (bannerId ? ':' + bannerKey(bannerId) : wholeSecond ? ':ms' : ''),
    pool, banner, name, rank,
    time: new Date(ts + 8 * 3600000).toISOString().slice(0, 19).replace('T', ' '),
    order: ts % 1000 * 1000 + position,
  }
  if (bannerId != null) result.bannerId = bannerId
  if (itemId != null) result.itemId = field(itemId, '干员 ID')
  if (character.isNew != null) {
    if (typeof character.isNew !== 'boolean') throw Error('首次获得标记无效')
    result.isNew = character.isNew
  }
  return result
}

function readDraw(row, index, account, fromPage, fallback, warnings) {
  try {
    if (!row || typeof row !== 'object') throw Error('寻访格式无效')
    if (row.uid != null && role(row.uid) !== account) throw Error('角色 UID 不一致')
    if (Array.isArray(row.chars)) {
      if (!row.chars.length || row.chars.length > 10) throw Error('单次寻访数量无效')
      return row.chars.map((ch, pos) => normalize(row, ch, pos, 'legacy', fallback, warnings))
    }
    const format = fromPage ? 'page' : row.item && row.time ? 'arklog' : 'official'
    return [normalize(row, row, row.pos, format, fallback, warnings)]
  } catch (error) {
    throw Error('明日方舟第 ' + (index + 1) + ' 条寻访记录有误，' + error.message)
  }
}

export function parseArknights(document, uid = '', category = '') {
  const all = accounts(document)
  const selected = role(uid)
  if (all.length > 1 && !selected) throw Error('文件包含多个明日方舟角色，请先选择 UID')
  const matches = all.filter(account => !account.uid || !selected || account.uid === selected)
  if (matches.length !== 1) throw Error('文件中的明日方舟 UID 与所选角色不符或重复')
  const { uid:fileUid, rows } = matches[0]
  if (!Array.isArray(rows) || !rows.length) throw Error('文件中没有明日方舟寻访记录')
  const account = fileUid || selected
  if (!account) throw Error('文件未提供角色信息，请填写明日方舟游戏 UID')
  const warnings = new Set()
  if (document.data?.hasMore || document.hasMore) warnings.add('仅包含部分寻访页。')
  const fromPage = document.format === 'arknights-page-history'
  const fallback = document.category || document.data?.category || category
  const records = []
  for (const [i, row] of rows.entries())
    records.push(...readDraw(row, i, account, fromPage, fallback, warnings))
  records.sort((a, b) => a.time.localeCompare(b.time) || a.order - b.order)
  return {uid:account, records, ...(warnings.size && {warning:[...warnings].join('')})}
}

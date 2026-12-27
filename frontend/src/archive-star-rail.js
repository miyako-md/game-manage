import { isArchiveText } from './archive-field.js'

// Only fields needed to display or re-export a pull leave this parser.
const pools = {
  1: '群星跃迁', 2: '始发跃迁', 11: '角色活动跃迁', 12: '光锥活动跃迁',
  21: '角色联动跃迁', 22: '光锥联动跃迁',
}
const invalid = '请选择星穹铁道的 UIGF 4、SRGF 1.0 或逐条跃迁记录 JSON'
const backup = '记录缺少有效的 UID、时区、流水号、卡池或物品编号，请改用通用备份'

function digits(value, label, limit = 20) {
  if (Number.isSafeInteger(value)) value = String(value)
  if (typeof value !== 'string' || value.length > limit || !/^\d+$/.test(value))
    throw Error(label + ' 必须为数字字符串，请确认导出文件没有丢失精度')
  return value
}

function timezone(value) {
  if (typeof value === 'string' && /^-?\d{1,2}$/.test(value)) value = Number(value)
  if (!Number.isInteger(value) || value < -12 || value > 14)
    throw Error('星铁记录的服务器时区格式错误')
  return value
}

function serverTime(value) {
  // Check the wall clock without applying the browser's timezone or local DST.
  if (typeof value === 'string' && /^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$/.test(value)) {
    const utc = value.replace(' ', 'T') + '.000Z'
    const date = new Date(utc)
    if (Number.isFinite(date.getTime()) && date.toISOString() === utc) return value
  }
  throw Error('跃迁时间应为有效的服务器时间 YYYY-MM-DD HH:mm:ss')
}

function label(value) {
  if (value == null || value === '') return ''
  if (!isArchiveText(value))
    throw Error('跃迁记录的物品名称或类型格式错误')
  return value.trim()
}

function normalize(row, uid) {
  if (!row || typeof row !== 'object' || Array.isArray(row)) throw Error(invalid)
  if (row.uid != null && digits(row.uid, 'UID') !== uid) throw Error('同一组跃迁记录存在不同 UID')
  const id = digits(row.id, '跃迁流水号', 19)
  const pool = digits(row.gacha_type, '卡池类型')
  if (!Object.hasOwn(pools, pool)) throw Error('含未支持的星铁卡池，请核对游戏和文件版本')
  if (row.count != null && row.count !== '1' && row.count !== 1)
    throw Error('仅支持每条代表一次跃迁的明细')
  const rankValue = row.rank_type
  if (rankValue != null && rankValue !== '' && ![3, 4, 5, '3', '4', '5'].includes(rankValue))
    throw Error('星铁物品星级应为 3、4 或 5')
  const rank = rankValue == null || rankValue === '' ? null : Number(rankValue)
  const itemId = row.item_id == null || row.item_id === '' ? '' : digits(row.item_id, '物品编号')
  const name = label(row.name) || itemId
  if (!name) throw Error('跃迁记录缺少物品名称和编号')
  const record = { id, pool, banner: pools[pool], name, rank, time: serverTime(row.time), order: 0 }
  if (row.gacha_id != null && row.gacha_id !== '') record.bannerId = digits(row.gacha_id, '卡池编号')
  if (itemId) record.itemId = itemId
  const kind = label(row.item_type)
  if (kind) record.kind = kind
  return record
}

// star-rail-warp-export saves objects, AuroraExport uses compact tuples in the same buckets.
function localRows(doc) {
  return doc.result.flatMap(bucket => {
    if (!Array.isArray(bucket) || !Array.isArray(bucket[1])) throw Error(invalid)
    const [pool, rows] = bucket
    return rows.map(value => {
      let row = value
      if (Array.isArray(value)) {
        const [time, name, item_type, rank_type, gacha_type, id, item_id, gacha_id, count] = value
        row = { time, name, item_type, rank_type, gacha_type, id, item_id, gacha_id, count }
      }
      if (String(row?.gacha_type) !== String(pool)) throw Error('跃迁明细与所在卡池不一致')
      return row
    })
  })
}

function groups(doc) {
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) throw Error(invalid)
  if (doc.game != null && !['starrail', 'star_rail', 'hkrpg'].includes(doc.game)) throw Error(invalid)
  if (doc.game_biz != null && !['hkrpg_cn', 'hkrpg_global'].includes(doc.game_biz)) throw Error(invalid)
  if (doc.hkrpg != null) {
    if (!Array.isArray(doc.hkrpg) || (doc.info?.version != null && !/^v4\.\d+$/.test(doc.info.version)))
      throw Error(invalid)
    return doc.hkrpg
  }
  if (doc.info?.srgf_version != null) {
    if (doc.info.srgf_version !== 'v1.0') throw Error(invalid)
    return [{ uid: doc.info.uid, timezone: doc.info.region_time_zone, list: doc.list }]
  }
  if (Array.isArray(doc.result) && doc.typeMap != null)
    return [{ uid: doc.uid, timezone: doc.region_time_zone, list: localRows(doc) }]
  if (doc.retcode != null && ![0, '0'].includes(doc.retcode))
    throw Error('官方跃迁查询失败，请重新打开游戏内跃迁记录并重试')
  const data = doc.data ?? doc
  if (!Array.isArray(data.list) || doc.info?.uigf_version || doc.hk4e || doc.nap) throw Error(invalid)
  const ids = [doc.uid, doc.info?.uid, data.uid, data.list[0]?.uid]
    .filter(value => value != null).map(value => digits(value, 'UID'))
  if (new Set(ids).size > 1) throw Error('同一组跃迁记录存在不同 UID')
  return [{
    uid: ids[0],
    timezone: data.region_time_zone ?? doc.info?.region_time_zone ?? data.timezone,
    list: data.list,
  }]
}

export function parseStarRail(document) {
  const profiles = new Map()
  for (const group of groups(document)) {
    if (!Array.isArray(group?.list)) throw Error(invalid)
    if (!group.list.length) continue
    const uid = digits(group.uid, 'UID')
    const zone = timezone(group.timezone)
    const profile = profiles.get(uid) ?? { uid, timezone: zone, records: [] }
    if (zone !== profile.timezone) throw Error('同一 UID 的记录时区不一致，请分批核对')
    for (const row of group.list) {
      const record = normalize(row, uid)
      if (record.rank === null) profile.warning = '部分记录缺少星级，无法据此确认五星间隔'
      profile.records.push(record)
    }
    profiles.set(uid, profile)
  }
  if (!profiles.size) throw Error('没有可导入的星铁跃迁明细')
  return [...profiles.values()]
}

export function exportUigf(profile) {
  try {
    const uid = digits(profile.uid, 'UID')
    const zone = timezone(profile.timezone)
    if (!Array.isArray(profile.records) || !profile.records.length) throw Error(backup)
    const list = profile.records.map(record => {
      const row = {
        id: digits(record.id, '跃迁流水号', 19), gacha_type: digits(record.pool, '卡池类型'),
        gacha_id: digits(record.bannerId, '卡池编号'), item_id: digits(record.itemId, '物品编号'),
        count: '1', time: serverTime(record.time),
      }
      if (!Object.hasOwn(pools, row.gacha_type)) throw Error(backup)
      if (record.name && record.name !== row.item_id) row.name = label(record.name)
      if (record.kind) row.item_type = label(record.kind)
      if (record.rank != null) {
        if (![3, 4, 5].includes(record.rank)) throw Error(backup)
        row.rank_type = String(record.rank)
      }
      return row
    })
    return {
      info: {
        version: 'v4.2', export_timestamp: Math.floor(Date.now() / 1000),
        export_app: '游戏管家', export_app_version: '0.2.0',
      },
      hkrpg: [{ uid, timezone: zone, list }],
    }
  } catch {
    throw Error(backup)
  }
}

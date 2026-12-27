// Only linked files use automatic preview. Manual import also accepts legacy formats.
const common = 'format format_version server_id records coverage rules warnings latest_confirmed continuity_confirmed basis imported_at as_of uid id'
const fields = {
  wuwa: new Set((common + ' info role_id list playerId player_id account_role_id serverId svr_id pool cardPoolType resource_id resourceId rarity qualityLevel resource_type resourceType name count time draw_id history_gap_before draw_ids source aggregate_items summary_id source_time time_basis kind source_idx period_count diagnostics hard_pity reset_rarity version sharing').split(' ')),
  nte: new Set((common + ' user_uid account_region banner scan skipped_records pages_seen pool_group_id timestamp timestamp_group_ordinal reward_id reward_name reward_type reward_rank result_type quantity source_type roll_result pool_id record_uids latest_record_at confirmed_at s_hard_pity reset_reward_type source_note').split(' ')),
}

const invalidFile = limit => Error('请选择不超过 ' + limit + ' MiB 的抽卡 JSON 文件')

export async function readJsonFile(file, limitMiB, reviver) {
  if (!file || !/\.json$/i.test(file.name) || file.size > limitMiB * 1024 * 1024) throw invalidFile(limitMiB)
  try { return JSON.parse((await file.text()).replace(/^\uFEFF/, ''), reviver) }
  catch { throw Error('无法解析文件，请重新选择有效的 JSON 记录') }
}

export function saveJson(name, data, space) {
  const link = document.createElement('a')
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, space)], { type: 'application/json' }))
  try {
    link.href = url
    link.download = name
    link.click()
  } finally {
    // Let the browser start the download before releasing the file.
    setTimeout(() => URL.revokeObjectURL(url), 2000)
  }
}

export async function readLinkedFile(file, game, account) {
  const limit = game === 'wuwa' ? 2 : 8
  if (!account) throw invalidFile(limit)
  const data = await readJsonFile(file, limit, function (key, value) {
    if (key === '' || Array.isArray(this) || fields[game].has(key)) return value
  })
  if (game === 'wuwa') {
    const [uid, server] = account.split(':')
    const rows = data?.list ?? data?.records
    if ((data?.format && data.format !== 'wuwa-gacha-archive') || !Array.isArray(rows)
      || !rows.length || rows.length > 20000 || !server
      || String(data.info?.uid ?? data.role_id) !== uid
      || String(data.info?.server_id ?? data.server_id ?? server) !== server
      || rows.some(r => !(r?.time && (r.pool ?? r.cardPoolType) != null && (r.resource_id ?? r.resourceId) != null)))
      throw Error('请选择当前角色和区服的鸣潮逐抽文件，其他格式请用下方手动预览')
  } else if (!['game-assistant-nte-gacha','nte-history-export'].includes(data?.format)
    || data.format_version !== 1 || !Array.isArray(data.records) || !data.records.length
    || data.records.length > 50000 || data.records.some(r => !r?.uid || !r.timestamp || !r.reward_id)) {
    throw Error('请选择异环账本或 nte-history-export v1 逐抽文件')
  }
  return data
}

// Store a read-only file reference in this browser, never the document itself.
export async function linkedFile(key, action, handle) {
  const db = await new Promise((resolve, reject) => {
    const request = indexedDB.open('gacha-files', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('files')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('files', action === 'get' ? 'readonly' : 'readwrite')
      const store = tx.objectStore('files')
      const req = action === 'put' ? store.put(handle, key) : store[action](key)
      tx.oncomplete = () => resolve(req.result)
      tx.onabort = () => reject(tx.error)
    })
  } finally { db.close() }
}

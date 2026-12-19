const signature = r => JSON.stringify([r.timestamp, r.name.trim(), r.kind, r.roll, r.quantity, r.rank, r.type])
export const pools = ['Lottery_LimitedCharacter','Lottery_Permanent','Arc_MiracleBox']
export function validTime(value) {
  if (!/^20\d\d-\d\d-\d\d \d\d:\d\d:\d\d$/.test(value)) return false
  const date = new Date(value.replace(' ','T')+'Z')
  return Number.isFinite(+date) && date.toISOString().slice(0,19).replace('T',' ') === value
}
export const uncertain = row => row.confidence < .9 || !row.kind || !validTime(row.timestamp) ||
  !row.name.trim() || (row.kind==='wuwa' && (!row.rank || !row.type)) || (row.kind === 'dice' && (!row.roll || !row.quantity))

export function mergePages(pages, pool, accountKey = '') {
  const wuwa = !!accountKey
  const errors = new Set(), notes = [], included = new Map(), rows = []
  let total = 0
  if (wuwa ? !/^[1-9]$/.test(pool) : !pools.includes(pool)) errors.add('请确认本批卡池')
  for (const page of pages) {
    if (page.ignore) continue
    const n = page.page
    if (!Number.isInteger(n) || n < 1 || n > 9999) { errors.add('请补全页码'); continue }
    if (page.pool && page.pool !== pool) errors.add('卡池不一致，请核对或分批处理')
    if (page.total && (!Number.isInteger(page.total) || page.total < n || page.total > 9999 || (total && total !== page.total)))
      errors.add('总页数冲突，请核对')
    if (page.total) total = page.total
    const selected = page.rows.filter(r => !r.ignore)
    if (!selected.length) { errors.add('第 '+n+' 页没有记录，请补录或排除此页'); continue }
    if (included.has(n)) {
      if (JSON.stringify(selected.map(signature)) === JSON.stringify(included.get(n).map(signature)))
        notes.push('第 '+n+' 页重复，已合并')
      else errors.add('第 '+n+' 页内容冲突，请核对页码或排除重复页')
      continue
    }
    included.set(n, selected)
  }
  const numbers = [...included.keys()].sort((a,b)=>a-b)
  let previous = 0
  for (const n of numbers) {
    if (n > previous+1) notes.push('缺页 '+(previous+1)+(n>previous+2?'–'+(n-1):''))
    const selected = included.get(n)
    if (selected.length < 5 && n !== total) notes.push('第 '+n+' 页不足 5 条，请对照原图检查漏行')
    if (previous && rows.length) {
      const last = rows.at(-1)
      if (last.timestamp === selected[0].timestamp)
        notes.push('第 '+previous+'、'+n+' 页交界有同秒记录，请核对重叠并手动排除重复行')
      if (JSON.stringify(selected.map(signature)) === JSON.stringify(included.get(previous).map(signature)))
        errors.add('相邻两页内容完全相同，请排除重复页或修正记录')
    }
    for (const row of selected) {
      if (!validTime(row.timestamp) || !row.name.trim() || row.name.trim().length > 100 || !row.kind)
        errors.add('第 '+n+' 页请补全时间、奖励和来源')
      if (wuwa && (!['3','4','5'].includes(row.rank) || !['武器','角色','共鸣者'].includes(row.type)))
        errors.add('第 '+n+' 页请核对星级和物品类型')
      if (!wuwa && (pool === 'Arc_MiracleBox') !== (row.kind === 'single_pull')) errors.add('卡池与奖励来源不一致')
      if (row.quantity != null && row.quantity !== '' && (!Number.isInteger(row.quantity) || row.quantity < 1 || row.quantity > 1000000))
        errors.add('数量须为正整数')
      if (row.kind === 'dice' && row.roll !== '' && row.roll != null && (!Number.isInteger(row.roll) || row.roll < 1 || row.roll > 6))
        errors.add('投掷点数应为 1 至 6')
      if (uncertain(row) && !row.checked) errors.add('第 '+n+' 页有待核对行')
      if (rows.length && rows.at(-1).timestamp < row.timestamp) errors.add('请按从新到旧的顺序核对时间与页码')
      rows.push(row)
    }
    previous = n
  }
  if (total > previous) notes.push('缺页 '+(previous+1)+(total>previous+1?'–'+total:''))
  if (!total) notes.push('总页数未知，无法判断尾页是否完整')
  if (!rows.length) errors.add('没有可导入记录')
  const ordinals = new Map()
  const records = rows.map(row => {
    const stamp = row.timestamp, ordinal = ordinals.get(stamp) || 0
    ordinals.set(stamp, ordinal+1)
    if (wuwa) return { pool, draw_id:'ocr:'+stamp.replace(/\D/g,'')+':'+ordinal,
      name:row.name.trim(), resource_id:'ocr:'+row.name.trim(), resource_type:row.type,
      rarity:row.rank, count:1, time:stamp }
    return { uid:'ocr:'+stamp+':'+ordinal, timestamp:stamp, timestamp_group_ordinal:ordinal,
      pool_group_id:pool, reward_id:'ocr:'+row.name.trim(), reward_name:row.name.trim(),
      reward_rank:row.rank || '', reward_type:row.type || '', quantity:row.quantity || null,
      roll_result:row.kind==='dice' ? row.roll || null : null, result_type:row.kind,
      source_type:pool==='Arc_MiracleBox'?'miracle_box':'screenshot' }
  })
  const warnings = ['SCREENSHOT_OCR']
  if (notes.some(note => note.includes('缺页'))) warnings.push('SOURCE_PAGE_GAP')
  if (pages.some(p => p.ignore || p.rows.some(r => r.ignore))) warnings.push('SOURCE_EXCLUDED')
  if (wuwa) {
    const [uid, server_id]=accountKey.split(':')
    return {errors:[...errors],notes,data:{info:{uid,server_id},list:records,warnings}}
  }
  return { errors:[...errors], notes, data:{ format:'nte-history-export', format_version:1,
    banner:{id:pool}, scan:{warnings,pages_seen:numbers}, records } }
}

// The standalone viewer has no database. Reject ambiguous rows rather than
// attempting to reproduce a partial version of the server's merge policy.
import { archives, archiveUids, parseArchive } from '../src/draw-archive.js'

export async function previewFileData(game, file) {
  if (!file || file.size>8*1024*1024 || !/\.json$/i.test(file.name))
    throw Error('请选择 8 MiB 以内的逐抽 JSON 文件')
  let data
  try { data=JSON.parse((await file.text()).replace(/^\uFEFF/,'')) }
  catch { throw Error('无法读取 JSON，请重新选择完整的记录文件') }
  return { data, ids:archiveUids(game,data) }
}

function validRow(game,r) {
  if (typeof r.id!=='string' || !/^[\w.:-]{1,160}$/.test(r.id) ||
      typeof r.pool!=='string' || !r.name || typeof r.name!=='string' || !r.banner || typeof r.banner!=='string' ||
      r.rank!==null && (!Number.isInteger(r.rank) || r.rank<3 || r.rank>archives[game].high) ||
      !Number.isInteger(r.order) || r.order<0 || r.order>999999 || r.id.startsWith('manual:') && r.order>9 ||
      typeof r.time!=='string' || !/^20\d\d-\d\d-\d\d \d\d:\d\d:\d\d$/.test(r.time)) return false
  const iso=r.time.replace(' ','T')+'.000Z'
  if (!Number.isFinite(Date.parse(iso)) || new Date(iso).toISOString()!==iso) return false
  if (game==='arknights') return /^(normal|classic|other:[\w.:-]{1,84})$/.test(r.pool)
  return Object.hasOwn(archives.star_rail.pools,r.pool) && (r.id.startsWith('manual:') || /^\d{1,19}$/.test(r.id) && r.order===0)
}

export function readProfile(game,data,uid,category='') {
  const profile=parseArchive(game,data,uid,category)
  const {records,timezone}=profile
  if (!records.length || records.length>30000 || timezone < -12 || timezone > 14 || game==='arknights' && timezone!==8)
    throw Error('请检查记录数量和服务器时区，每次可试读 1 至 30000 抽')
  const ids=new Set(), slots=new Set(), sources=new Map()
  for (const row of records) {
    if (!validRow(game,row)) throw Error('记录不完整，请核对原始文件的流水号、名称、星级和时间')
    const manual=row.id.startsWith('manual:')
    const slot=game==='arknights' || manual ? row.time+':'+row.order : ''
    const source=manual ? 'manual' : game==='arknights' && row.order<1000 && !row.bannerId && !row.id.endsWith(':ms') ? 'screen' : 'export'
    if (ids.has(row.id) || slot && slots.has(slot) || sources.has(row.time) && sources.get(row.time)!==source)
      throw Error('文件里有重复或来源冲突的记录，请在游戏管家中预览和去重')
    ids.add(row.id)
    if (slot) slots.add(slot)
    sources.set(row.time,source)
  }
  // Decimal IDs can exceed JS integer precision. Match the server's ordering.
  const compare=(a,b)=>a===b ? 0 : a<b ? -1 : 1
  return {...profile,records:[...records].sort((a,b)=>compare(a.time,b.time) || a.order-b.order ||
    a.id.length-b.id.length || compare(a.id,b.id))}
}

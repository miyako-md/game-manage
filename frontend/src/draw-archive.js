import { parseArknights, arknightsUids, arknightsPoolKey } from './archive-arknights.js'
import { parseStarRail } from './archive-star-rail.js'
import { periodStats } from './gacha-analytics.js'
import { isArchiveText } from './archive-field.js'
import { archives } from './archive-games.js'
export { archives, archiveTabs } from './archive-games.js'

export const newPlan = game => ({ target:'', currency:0, tickets:0, extra:0, income:0, goal:game === 'arknights' ? 60 : 90 })
export function budget(game, plan) {
  const cost = archives[game].unit
  if (!['currency','tickets','extra','income','goal'].every(k => Number.isSafeInteger(plan[k]) && plan[k] >= 0 && plan[k] <= 1e8) || !plan.goal) return null
  const passes = plan.tickets + (game === 'arknights' ? plan.extra * 10 : 0)
  const available = passes + Math.floor(plan.currency / cost)
  const future = passes + Math.floor((plan.currency + plan.income) / cost)
  return { available, future, gap:Math.max(0, plan.goal - future), missing:Math.max(0,(plan.goal - passes)*cost - plan.currency - plan.income) }
}

// Rows come from the server in chronological order, including the original ten-pull order.
export function archiveStats(game, records) {
  const meta = archives[game], grouped = new Map()
  let high = 0
  for (const r of records) {
    let pool = grouped.get(r.pool)
    if (!pool) {
      pool = { id:r.pool, label:meta.pools[r.pool] || r.banner, total:0, events:[], months:{}, counts:{}, pity:null, unknown:0 }
      grouped.set(r.pool,pool)
    } else if (!meta.pools[r.pool] && r.banner !== '未知寻访') pool.label = r.banner
    pool.total++
    const month = r.time.slice(0,7)
    pool.months[month] = (pool.months[month] || 0) + 1
    pool.counts[r.rank ?? '?'] = (pool.counts[r.rank ?? '?'] || 0) + 1
    if (r.rank === meta.high) {
      pool.events.push({ ...r, interval:pool.pity == null ? null : pool.pity+1 })
      pool.pity = 0
      high++
    } else if (r.rank == null) {
      pool.unknown++
      pool.pity = null
    } else if (pool.pity != null) pool.pity++
    pool.latest = r.time
  }
  const pools = [...grouped.values()].map(pool => {
    pool.events.reverse()
    return { ...pool, ...periodStats(pool,''), high:pool.events.length }
  })
  const priority = id => meta.priority.includes(id) ? meta.priority.indexOf(id) : 99
  pools.sort((a,b) => priority(a.id) - priority(b.id) || b.latest.localeCompare(a.latest))
  return { total:records.length, high, pools, latest:records.at(-1)?.time }
}

// Only ordinary banner types with an explicit continuity check have a known denominator.
// Collaborations keep the conditional text below and never borrow an ordinary banner's meter.
const warpCaps = { 1: 90, 11: 90, 12: 80 }
export function verifiedCap(game, pool, confirmed) {
  const cap = game === 'star_rail' && Object.hasOwn(warpCaps, pool.id) ? warpCaps[pool.id] : null
  return confirmed && Number.isSafeInteger(pool.pity) && pool.pity >= 0 && pool.pity < cap ? cap : null
}

export function ruleNote(game, pool, confirmed) {
  if (game === 'arknights') {
    if (!['normal','classic'].includes(pool.id)) return '本期单独统计，未合并到标准或中坚寻访。请以当期说明为准。'
    return '标准与中坚分别累计。50 抽未出六星后，下一抽起概率递增，勿将 50 抽视为必出。'
  }
  if (pool.id === '2') return '始发跃迁按新手规则处理，不重复推算保底。'
  if (!confirmed || pool.pity == null) return '仅统计已归档的跃迁。缺页或未包含最近一次五星时，无法核对剩余保底。'
  const limit = warpCaps[pool.id] ?? (pool.id === '22' ? 80 : 90)
  if (pool.pity >= limit) return '当前数据超过该池的保底范围，请检查记录是否有遗漏。'
  if (['21','22'].includes(pool.id))
    return '联动池独立累计。若当期五星上限为 ' + limit + ' 抽，按连续记录还需至多 ' + (limit-pool.pity) + ' 抽。请核对当期联动说明。'
  return '按已确认的连续记录，距下一次五星最多 ' + (limit - pool.pity) + ' 抽。未判断是否为当期 UP。'
}

const format = 'game-manage-draw-archive'
export function archiveBackup(game, profile) {
  const {uid,timezone,records,plan} = profile
  return {format, version:1, game, uid, timezone, records, plan:plan || null}
}
export function archiveUids(game, data) {
  if (data?.format === format) {
    if (data.game !== game || data.version !== 1 || typeof data.uid !== 'string' || !/^\d{1,20}$/.test(data.uid))
      throw Error('备份的游戏、UID 或版本不匹配')
    return [data.uid]
  }
  return game === 'arknights' ? arknightsUids(data) : parseStarRail(data).map(p => p.uid)
}
export function parseArchive(game, data, uid='', category='') {
  if (data?.format === format) {
    const [id] = archiveUids(game,data)
    if (uid && uid !== id) throw Error('请选择与备份匹配的 UID')
    const fields = new Set('id pool banner name rank time order bannerId itemId kind isNew'.split(' '))
    const planKeys = Object.keys(newPlan(game))
    if (!Array.isArray(data.records) || data.records.some(row=>!row || typeof row!=='object' || Array.isArray(row) ||
          Object.entries(row).some(([k,v])=> !fields.has(k) || typeof v === 'object' && v !== null ||
            typeof v === 'string' && !isArchiveText(v,k==='id'?160:128)))
      || data.plan != null && (!budget(game,data.plan) || (data.plan.target!=='' && !isArchiveText(data.plan.target,40)) || Object.keys(data.plan).some(k=>!planKeys.includes(k)))
      || !Number.isInteger(data.timezone)) throw Error('备份字段无效，请重新导出')
    return {uid:id,timezone:data.timezone,records:data.records,plan:data.plan}
  }
  if (game === 'arknights') return { timezone:8, ...parseArknights(data,uid,category) }
  const all = parseStarRail(data)
  const selected = all.find(p=>p.uid === uid) || (!uid && all.length === 1 && all[0])
  if (!selected) throw Error('请选择文件中需要导入的 UID')
  return selected
}

// The relative order of two pages within one batch is known. Across separate
// paste events it is ambiguous, so do not choose a ten-pull order for the user.
export function appendScreenshot(draft, text) {
  const current=draft.trim(), next=text.trim()
  if (!current) return next
  if (('\n'+current+'\n').includes('\n'+next+'\n'))
    throw Error('已经有这组识别结果，请核对截图是否重复选择')
  const oldRows=current.split(/\r?\n/), newRows=next.split(/\r?\n/)
  const timestamp=line=>line.trim().match(/^20\d\d-\d\d-\d\d \d\d:\d\d:\d\d/)?.[0]
  const seen=new Set(oldRows.map(timestamp).filter(Boolean))
  if (newRows.some(line=>seen.has(timestamp(line))))
    throw Error('不同批次含同一秒的记录，无法确定十连顺序。请一次选中这些截图，或按顺序手动补录。')
  const all=[...oldRows,...newRows]
  if (all.length>500) throw Error('草稿超过 500 抽，请先核对和导入已有内容')
  if (all.every(timestamp)) all.sort((a,b)=>timestamp(a).localeCompare(timestamp(b)))
  return all.join('\n')
}

export function previewManual(game, uid, pool, text, zone, banner='') {
  uid = uid.trim()
  if (!/^\d{1,20}$/.test(uid)) throw Error('请填写游戏 UID')
  const meta = archives[game]
  const title = meta.pools[pool] || banner.trim()
  if (!isArchiveText(title,60)) throw Error('请填写本期卡池的名称')
  if (pool === 'other') pool = arknightsPoolKey(title)
  const lines = text.split(/\r?\n/).map(s=>s.trim()).filter(Boolean)
  if (!lines.length || lines.length > 500) throw Error('每次可补录 1 至 500 抽')
  const seen = new Map()
  const records = lines.map((line,i) => {
    const m = line.match(/^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s+([3456])(?:星|★)?\s+(.+)$/)
    const iso = m && m[1].replace(' ','T')+'.000Z'
    if (!m || +m[2]>meta.high || !Number.isFinite(Date.parse(iso)) || new Date(iso).toISOString() !== iso ||
        !isArchiveText(m[3]))
      throw Error('请检查第 '+(i+1)+' 行的时间、星级和名称，未知星级请核对后填写')
    const time=m[1], order=seen.get(time) || 0
    if (order>=10) throw Error('同一秒最多补录 10 抽，请检查截图或输入是否重复')
    seen.set(time,order+1)
    return {id:'manual:'+pool+':'+time.replace(/\D/g,'')+':'+order, time, order, name:m[3].trim(), pool, banner:title, rank:+m[2]}
  })
  return {uid,timezone:zone,records,warning:'补录按同秒输入顺序归档。请按从旧到新的顺序填写，同一十连一次录完。'}
}

// Explicitly requested preview only. Never appears in the user's account list or a request.
export function exampleProfile(game) {
  const ak = game === 'arknights', meta = archives[game]
  const items = ak ? ['克洛丝','桃金娘','芬','玫兰莎','砾','芙蓉'] : ['琥珀','物穰','轮契','丹恒','三月七','离弦']
  const names = ak ? ['能天使','银灰','塞雷娅','夜莺','风笛','泥岩','山','棘刺','伊芙利特'] : ['希儿','景元','银狼','卡芙卡','姬子','镜流','阮•梅','黄泉','流萤']
  const records=[]
  for (const [pool,n,hits] of [
    ak ? ['normal',347,[19,73,105,164,201,265,316]] : ['11',407,[24,98,153,214,278,297,375]],
    ak ? ['classic',119,[34,94]] : ['12',119,[28,94]],
    ak ? ['other:demo',83,[48]] : ['1',23,[18]],
  ]) {
    for (let n1=1;n1<=n;n1++) {
      const i=records.length, hit=hits.indexOf(n1), rank=hit>=0 ? meta.high : n1%10===0 ? meta.high-1 : ak && n1%3===0 ? 4 : 3
      const time = new Date(Date.UTC(2026,6,3,8,18)+Math.floor(i/10)*212400000).toISOString().slice(0,19).replace('T',' ')
      const name=hit>=0 ? pool==='12' ? ['于夜色中','拂晓之前'][hit] : pool === '1' ? '瓦尔特' : pool==='other:demo' ? '黍' : names[hit+(pool==='classic'?7:0)]
        : !ak && rank===4 ? ['丹恒','三月七','停云'][i%3] : ak && rank===5 ? '白面鸮' : ak && rank===4 ? '砾' : items[ak?[0,2,3,5][i%4]:[0,1,2,5][i%4]]
      records.push({id:String(1000000+i),pool,banner:meta.pools[pool] || '限定寻访 · 示例',name,rank,time,order:i%10})
    }
  }
  return {uid:'000000000',timezone:8,records,plan:{target:'下一期活动',currency:ak?18420:8270,tickets:12,extra:ak?1:0,goal:90,income:ak?6000:1600}}
}

// Store view choices only. Never persist a snapshot, a role or a login.
const key = (owner, page) => 'gm-view:v1:' + JSON.stringify([owner || null,page])
export function readView(owner, page) {
  try { return JSON.parse(localStorage.getItem(key(owner,page))) ?? null }
  catch { return null }
}
export function saveView(owner, page, value) {
  try {
    localStorage.setItem(key(owner,page), JSON.stringify(value))
    if (['nte','endfield','wuthering_waves','arknights','star_rail'].includes(page))
      localStorage.setItem(key(owner,'last'),JSON.stringify(page))
  } catch { /* Private browsing can deny storage. */ }
}

// Scroll this strip only. Moving document focus would jump the archive on load.
function revealActive(nav) {
  const active = nav.querySelector?.('button[aria-pressed=true],button.active')
  if (!active || nav.scrollWidth <= nav.clientWidth) return
  const box = active.getBoundingClientRect(), frame = nav.getBoundingClientRect()
  if (box.left < frame.left || box.right > frame.right)
    nav.scrollLeft += box.left - frame.left - (frame.width - box.width)/2
}
export const vSectionTrack = {
  mounted:revealActive,
  updated(nav,{value,oldValue}) { if (value !== oldValue) revealActive(nav) },
}

function localDay(time) {
  const date = new Date(time)
  return [date.getFullYear(),date.getMonth()+1,date.getDate()].map(n=>String(n).padStart(2,'0')).join('-')
}
export function dateGroups(events, now) {
  const groups = new Map()
  for (const event of events) {
    const { start, end, kind } = event.geometry
    const side = start > now ? 'start' : 'end'
    const stamp = side === 'start' ? start : end
    const dateOnly = side === 'end' && (!event.end_at && event.end_date || event.end_precision === 'day')
    const title = kind === 'invalid' ? '日期待核对' : event.permanent ? '常驻活动' :
      end != null && end <= now ? '已结束' : stamp == null ? '截止待确认' : localDay(stamp - (dateOnly ? 1 : 0))
    if (!groups.has(title)) groups.set(title,[])
    groups.get(title).push({ event, side, stamp })
  }
  const rank = title => /^\d{4}-/.test(title) ? title : title === '已结束' ? 'z' : 'x'
  return [...groups].sort(([a],[b])=>rank(a).localeCompare(rank(b))).map(([title,items])=>({
    title, items:items.sort((a,b)=>title === '已结束' ? b.stamp-a.stamp : a.stamp-b.stamp),
  }))
}

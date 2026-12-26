import { DAY_MS, beijingDayStart, formatBeijingDateTime } from '../../calendar.js'

export const statuses = {
  signed: '本次签到成功', already: '此前已签', unsigned: '尚未签到', verify: '需本人验证',
  expired: '请重新授权', unavailable: '暂不可用', retryable: '暂未成功', unknown: '待确认',
}

function summary(items) {
  if (!items.length) return '无记录'
  if (items.some(item => !Object.hasOwn(statuses, item.status) || item.status === 'unknown')) return '待确认'
  if (items.every(item => ['already', 'signed'].includes(item.status))) return '已签'
  if (items.every(item => item.status === 'unavailable')) return '暂不可用'
  if (items.some(item => ['verify', 'expired'].includes(item.status))) return '需处理'
  return '查看'
}

export function checkinDays(items, today) {
  const end = beijingDayStart(today)
  if (today == null || end === null || !Array.isArray(items)) throw new Error('签到记录格式异常')
  return Array.from({ length: 30 }, (_, index) => {
    const date = formatBeijingDateTime(end - (29 - index) * DAY_MS).slice(0, 10)
    const rows = items.filter(item => item.day === date)
    return { date, label: summary(rows), items: rows }
  })
}

export const kinds = { game: '游戏', community: '社区' }
export const slots = { night: '凌晨 00:10–02:00', morning: '早上 06:00–08:00', noon: '中午 12:00–14:00', evening: '晚上 18:00–20:00' }
export const notifications = { daily: '每日汇总', errors: '仅异常', silent: '静默' }

import { parseBeijingTime } from '../calendar.js'
import { sceneArt } from '../web/app/art.js'
import { beijingDay, clock } from '../web/app/format.js'
import { longDate } from './calendar-sheet.js'

/** Scenes for articles whose cover is not there; none of them is at the top. */
const PLACES = {
  wuthering_waves: ['wuwa-scene-jinxi', 'wuwa-scene-shorekeeper', ...Array.from({ length: 10 }, (_, index) => `wuwa-place-${index + 1}`)],
  nte: ['nte-city-6', ...[1, 2, 3, 4, 5, 7, 8, 9, 10].map(index => `nte-city-${index}`)],
  endfield: ['endfield-dam', 'endfield-duo', 'endfield-steel', 'endfield'],
}
const addressOf = name => name.startsWith('wuwa-scene') ? `/art/event/${name}.webp` : sceneArt(name).replace('/api/art/', '/art/event/')

/** Every article with its line and picture. `day` is a date the server read. */
export function readNews(articles, pictures, now) {
  const used = new Set()
  return articles.map((article, index) => {
    const usable = address => !pictures.failed.has(address), own = article.cover_url && pictures.images.has(article.cover_url) && usable(article.cover_url) ? article.cover_url : ''
    const places = own ? [] : PLACES[article.game_id].map(addressOf).filter(address => pictures.art.has(address.slice(11, -5)) && usable(address))
    if (!own && article.cover_url) pictures.missing.add(article.title)
    const src = own || places.find(address => !used.has(address)) || places[0] || ''
    used.add(src)
    const time = parseBeijingTime(article.published_at), year = time == null ? '' : new Date(time + 8 * 3600000).getUTCFullYear(), current = new Date(now + 8 * 3600000).getUTCFullYear()
    return { id: `${article.game_id}:${index}`, gameId: article.game_id, name: article.title, src, text: `${article.category}，${time == null ? '日期未知' : (current - year > 1 || current - year === 1 && now - time > 180 * 86400000 ? `${year}年` : '') + longDate(time)}` }
  })
}

/** One line for every game whose articles are old, unread or missing. */
export function newsNotes(sources, articles, now) {
  return sources.flatMap(({ game_id: gameId, state, stale, fetched_at: read, readable, left_out: hidden, old }) => {
    const time = parseBeijingTime(read), at = time == null ? '更新时间未知' : `更新于 ${beijingDay(time) === beijingDay(now) ? '' : `${longDate(time)} `}${clock(time)}`
    if (!readable) return [{ gameId, text: state === 'never' ? '还没有公告数据' : '公告数据读取失败' }]
    if (stale) return [{ gameId, text: `公告数据已过期，${at}` }]
    if (!articles.some(article => article.game_id === gameId)) return [{ gameId, text: hidden ? '最近只有宣传内容，没有列出' : '没有公告' }]
    return old ? [{ gameId, text: `${old} 条公告的数据已过期，${at}` }] : []
  })
}

export const updatedText = (source, now) => { const time = parseBeijingTime(source?.fetched_at); return time == null ? '' : `公告更新于 ${beijingDay(time) === beijingDay(now) ? '' : `${longDate(time)} `}${clock(time)}。` }

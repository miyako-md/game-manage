import { clock, dayName, until } from '../app/format.js'
import { gameOf } from '../app/games.js'

const SOON = 4 * 3600000
const order = card => card.stamina.state === 'full' ? 0 : card.stamina.state === 'filling' && card.stamina.at != null ? 1 : card.expired ? 2 : card.stamina.state === 'filling' ? 3 : 4
/** Full stamina is being lost now; then what fills up first; then what needs the reader for another reason. */
export const mostUrgent = cards => [...cards].sort((a, b) => order(a) - order(b) || (a.stamina.at ?? Infinity) - (b.stamina.at ?? Infinity))[0]

/** What is still to do in one game, from rows the timetable already judged. Old readings say nothing. */
export function leftToDo(rows, game) {
  return rows.filter(row => row.game === game && row.kind === '日常' && !row.done && row.group !== 'pending')
    .map(row => row.total != null ? `${row.title}还差 ${Math.max(0, row.total - row.current)}` : `${row.title.replace(/剩余$/, '')}${/剩 [^，]+/.exec(row.detail)?.[0].replace('剩', '还剩') || '还没做完'}`)
}

/** One sentence for the first screen: the conclusion, then what it rests on. Unknown and old readings are named as such. */
export function advice(card, rows, now) {
  const { stamina, game_id: game, display_name: name } = card, resource = gameOf(game).resource
  const left = leftToDo(rows, game), rest = left.length ? `${left.slice(0, 3).join('，')}。` : ''
  if (card.expired) return { title: `${name}的授权过期了`, text: '重新授权后会继续更新，已有的记录都还在。', action: '重新授权', href: `#/accounts?login=${game}` }
  if (stamina.state === 'none') return { title: `${resource}还没有接入`, text: `理智来自森空岛档案，连接后才能提醒。${rest}`, action: '连接森空岛', href: '#/accounts?focus=skland' }
  if (stamina.state === 'unknown') return { title: `还不知道${resource}有多少`, text: `${stamina.text}。${rest}` }
  if (stamina.state === 'old') return { title: `${resource}是上次的数据`, text: `上次读到 ${stamina.value} / ${stamina.maximum}，现在可能已经变了。` }
  if (stamina.state === 'full') return { title: `${resource}已满，先清它`, text: `满了以后不再恢复。${rest}` }
  if (stamina.at == null) return { title: `${resource} ${stamina.value} / ${stamina.maximum}`, text: `${stamina.text}。${rest}` }
  const when = `${dayName(stamina.at, now)} ${clock(stamina.at)} 回满，${until(stamina.at, now)}。`
  return { title: stamina.at - now < SOON ? `${resource}快满了` : `${resource}还早，不用急`, text: when + rest }
}

import { shallowRef } from 'vue'
import { gameOf } from './games.js'

// The addresses are those of the current site: #/, #/calendar?game=&event=, #/game/<id>?tab=, #/accounts, #/sessions.
const HOME = { page: 'today', game: '', query: new URLSearchParams() }

export function parseRoute(hash) {
  try {
    const url = new URL((hash || '').replace(/^#/, '') || '/', 'http://local'), query = url.searchParams
    const [page, id] = url.pathname.split('/').filter(Boolean).map(decodeURIComponent)
    if (page === 'game') return gameOf(id) ? { page, game: id, query } : HOME
    if (page === 'calendar') return { page, game: gameOf(query.get('game')) ? query.get('game') : '', query }
    if (page === 'accounts') return { page, game: '', query }
    if (page === 'sessions') return { page: 'accounts', section: 'sessions', game: '', query }
  } catch { /* A malformed bookmark opens the first page. */ }
  return HOME
}

/** The address of a page. Empty values are left out: address('/calendar', { game: '' }) is #/calendar. */
export function address(path, query = {}) {
  const params = new URLSearchParams(Object.entries(query).filter(([, value]) => value))
  return '#' + path + (params.size ? '?' + params : '')
}
export const gameAddress = (id, tab) => address('/game/' + encodeURIComponent(id), { tab })
export const calendarAddress = (game, event) => address('/calendar', { game: game === 'all' ? '' : game, event })

export function createRouter() {
  const route = shallowRef(parseRoute(location.hash))
  const changed = () => { route.value = parseRoute(location.hash) }
  addEventListener('hashchange', changed)
  return {
    route,
    go(hash) { location.hash = hash },
    /** Changes the query of the current address without a new history entry. */
    replaceQuery(changes) {
      const [path, query] = (location.hash || '#/').split('?'), params = new URLSearchParams(query)
      for (const [key, value] of Object.entries(changes)) value ? params.set(key, value) : params.delete(key)
      history.replaceState(history.state, '', path + (params.size ? '?' + params : ''))
      changed()
    },
    dispose() { removeEventListener('hashchange', changed) },
  }
}

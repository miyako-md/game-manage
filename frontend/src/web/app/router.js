import { shallowRef } from 'vue'
import { confirm } from './confirm.js'
import { gameOf, linkedGameOf } from './games.js'

// The addresses, kept from the former interface so that bookmarks still open: #/, #/calendar?game=&event=, #/game/<id>?tab=, #/accounts, #/sessions.
// #/qq-login/<ticket> is the link the bot sends: its own page, for anyone who has it.
const HOME = { page: 'today', game: '', query: new URLSearchParams() }

export function parseRoute(hash) {
  try {
    const url = new URL((hash || '').replace(/^#/, '') || '/', 'http://local'), query = url.searchParams
    const [page, id] = url.pathname.split('/').filter(Boolean).map(decodeURIComponent)
    if (page === 'game') return gameOf(id) ? { page, game: id, query } : HOME
    if (page === 'calendar') return { page, game: linkedGameOf(query.get('game'))?.game_id || '', query }
    if (page === 'accounts') return { page, game: '', query }
    if (page === 'qq-login') return { page, game: '', ticket: /^[\w-]{1,256}$/.test(id || '') ? id : '', query }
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
  const route = shallowRef(parseRoute(location.hash)), unsaved = new Set()
  let shown = location.hash
  const hasUnsaved = next => [...unsaved].some(check => check(next, route.value))
  const read = () => { shown = location.hash; route.value = parseRoute(shown) }
  /** Asks before unsaved input is lost; true at once when there is none. */
  const mayLeave = async () => !hasUnsaved() || confirm({ title: '放弃未保存的修改？', text: '离开后，刚才填写的内容不会保留。', action: '放弃修改' })
  async function changed() {
    const wanted = location.hash
    if (wanted === shown) return
    if (!hasUnsaved(parseRoute(wanted))) { read(); return }
    // The browser has moved already: put the address back, and go again once the reader agrees.
    history.replaceState(history.state, '', shown || '#/')
    if (await mayLeave()) { unsaved.clear(); location.hash = wanted }
  }
  const closing = event => { if (hasUnsaved()) { event.preventDefault(); event.returnValue = true } }
  addEventListener('hashchange', changed)
  addEventListener('beforeunload', closing)
  return {
    route,
    go(hash) { if (hash === location.hash) read(); else location.hash = hash },
    /** Takes the current address out of the address bar and the history; the page itself stays. */
    hideAddress() { shown = '#/'; history.replaceState(history.state, '', shown) },
    /** Changes the query of the current address without a new history entry. */
    replaceQuery(changes) {
      const [path, query] = (location.hash || '#/').split('?'), params = new URLSearchParams(query)
      for (const [key, value] of Object.entries(changes)) value ? params.set(key, value) : params.delete(key)
      history.replaceState(history.state, '', path + (params.size ? '?' + params : ''))
      read()
    },
    mayLeave,
    /** Registers a check for unsaved input; returns its removal. Closing or reloading the browser tab asks as well.
     * The check gets the next and current route, so a page that stays open can allow it. Without a next route the page is lost. */
    guard(check) { unsaved.add(check); return () => unsaved.delete(check) },
    dispose() { removeEventListener('hashchange', changed); removeEventListener('beforeunload', closing) },
  }
}

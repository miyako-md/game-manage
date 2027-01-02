import { computed, inject, onScopeDispose, provide, ref, watch } from 'vue'
import { collectCalendarEvents } from '../../calendar.js'
import { calendarEventKey } from '../../calendar-tools.js'
import { accountCapabilities, getPublicSnapshot } from '../../accounts-api.js'
import { createCloudDashboard } from '../../cloud-dashboard.js'
import { dataReadIssue } from '../../cloud-display.js'
import { endfieldChannelLabel, endfieldFallbackCandidates, endfieldRoleChoices } from '../../endfield-accounts.js'
import { summaryFor } from '../../dashboard.js'
import { getMe, revokeSession } from '../../identity-api.js'
import { expiredAccess, ordered } from '../../overview-planner.js'
import { collectionState } from '../../snapshot-state.js'
import { sourceForGame } from '../../source-status.js'
import { GAMES, PUBLIC_CAPABILITIES, gameOf, gameOfAccount, linkedGameOf, sourceName } from './games.js'
import { createRouter } from './router.js'
import { staminaOf } from './stamina.js'
import { useMarks, usePlanner } from './stored.js'

const KEY = Symbol('workspace'), POLL_MS = 60000, CLOCK_MS = 15000
const privateParts = snapshots => Object.entries(snapshots || {}).filter(([cap]) => ![...PUBLIC_CAPABILITIES, 'announcement', 'teams'].includes(cap))
const usable = account => account.state !== 'revoked'
const defaultRole = account => account?.roles?.find(role => role.is_default)?.role_id || account?.roles?.[0]?.role_id || ''

/**
 * Who is signed in, which character each game shows, and the cached data of the open page.
 * dashboard (cloud-dashboard.js) owns the private snapshots and drops late answers; this adds the
 * public ones, the address and the minute check. Call it once, inside a component or an effect scope.
 */
export function createWorkspace() {
  const dashboard = createCloudDashboard(), { state } = dashboard
  const router = createRouter(), { route } = router
  const linkedPage = computed(() => route.value.page === 'game' && !!linkedGameOf(route.value.game))
  const now = ref(Date.now()), signingOut = ref(false), refreshing = ref(false)
  const user = computed(() => state.user ? String(state.user.user_id) : '')
  const marks = useMarks(user), planner = usePlanner(user)

  // --- Public snapshots, for every game --------------------------------------------------------
  const publicSnapshots = ref({}), publicErrors = ref({}), calendarLoading = ref(false)
  const reads = new Map(), readVersions = new Map()
  let generation = 0, calendarRead = 0
  function clearPublic() {
    generation++; calendarRead++; reads.clear(); readVersions.clear()
    publicSnapshots.value = {}; publicErrors.value = {}; calendarLoading.value = false; chosen.value = {}
  }
  function readPublic(game, cap, force = false) {
    const key = `${generation}:${game}:${cap}`
    if (!force && reads.has(key)) return reads.get(key)
    const pending = performRead(game, cap).finally(() => { if (reads.get(key) === pending) reads.delete(key) })
    reads.set(key, pending)
    return pending
  }
  async function performRead(game, cap) {
    const started = generation, owner = user.value, key = `${game}:${cap}`, version = (readVersions.get(key) || 0) + 1
    readVersions.set(key, version)
    const current = () => started === generation && owner === user.value && version === readVersions.get(key)
    const store = snapshot => { publicSnapshots.value = { ...publicSnapshots.value, [game]: { ...publicSnapshots.value[game], [cap]: snapshot } } }
    try {
      const snapshot = await getPublicSnapshot(game, cap)
      if (!current()) return
      store(snapshot); delete publicErrors.value[key]
    } catch (error) {
      if (!current() || error.name === 'AbortError') return
      // What was read before stays; the reader sees that it is not new.
      store({ ...(publicSnapshots.value[game]?.[cap] || { payload: null }), state: 'error', error: error.message })
      publicErrors.value[key] = error.message
    }
  }
  const loadPublic = (game, force) => user.value ? Promise.all(PUBLIC_CAPABILITIES.map(cap => readPublic(game, cap, force))) : Promise.resolve()
  async function loadCalendar(force = false) {
    if (!user.value || (calendarLoading.value && !force)) return
    const read = ++calendarRead
    calendarLoading.value = true
    try { await Promise.all(GAMES.map(game => readPublic(game.game_id, 'events', force))) }
    finally { if (read === calendarRead) calendarLoading.value = false }
  }

  // --- Characters ------------------------------------------------------------------------------
  // Endfield merges the Hypergryph and Skland sources of one character; the other games have one source.
  const endfieldChoices = computed(() => endfieldRoleChoices(state.accounts))
  const sameSource = (source, account, role) => source?.account.account_id === account?.account_id && source.role === role
  const isChoice = (choice, account, role) => sameSource(choice, account, role) || Object.values(choice.sources).some(source => sameSource(source, account, role))
  const characters = computed(() => Object.fromEntries(GAMES.map(({ game_id }) => {
    if (game_id === 'endfield') return [game_id, endfieldChoices.value.filter(choice => usable(choice.account)).map(choice => {
      const role = choice.account.roles?.find(row => row.role_id === choice.role), { hypergryph, skland } = choice.sources
      return { ...choice, name: role?.display_name || '未命名角色', server: endfieldChannelLabel(choice.account.channel), uid: role?.game_uid ? String(role.game_uid) : '',
        source: hypergryph && skland ? '鹰角与森空岛' : choice.account.provider === 'skland' ? '森空岛档案' : '鹰角寻访',
        isDefault: !!choice.account.is_default && choice.role === defaultRole(choice.account) }
    })]
    const accounts = state.accounts.filter(account => usable(account) && gameOfAccount(account) === game_id)
    return [game_id, accounts.flatMap((account, index) => (account.roles?.length ? account.roles : [{ role_id: '' }]).map((role, number) => ({
      key: `${account.account_id}:${role.role_id}`, account, role: role.role_id, sources: {}, name: role.display_name || (role.role_id ? `角色 ${number + 1}` : '暂无角色'),
      server: accounts.length > 1 ? `授权 ${index + 1}` : '', uid: '', source: sourceName(account), isDefault: role.role_id === defaultRole(account) && index === 0,
    })))]
  })))
  const games = computed(() => GAMES.filter(game => state.accounts.some(account => usable(account) && gameOfAccount(account) === game.game_id)))
  /** The character the first page shows for each game. */
  const entries = computed(() => Object.fromEntries(games.value.map(({ game_id }) => {
    const rows = characters.value[game_id]
    return [game_id, rows.find(row => row.isDefault) || rows.find(row => row.role === defaultRole(row.account)) || rows[0]
      || { account: state.accounts.find(account => usable(account) && gameOfAccount(account) === game_id), role: '', sources: {}, name: '未命名角色', source: '' }]
  })))
  const selected = computed(() => {
    const game = gameOfAccount(state.selected)
    return game === 'endfield' ? characters.value[game].find(row => isChoice(row, state.selected, state.role)) : characters.value[game]?.find(row => sameSource(row, state.selected, state.role))
  })
  const chosen = ref({})
  async function choose(game, key) {
    const row = characters.value[game]?.find(other => other.key === key)
    if (!row || !await router.mayLeave()) return
    chosen.value[game] = key
    dashboard.selectAccount(row.account, row.role)
  }
  // Each game keeps its own choice. A lost Endfield authorization leaves nothing selected on purpose
  // (cloud-dashboard.js), so only arriving at a game selects one.
  function enterGame(game) {
    if (!state.user) return
    if (gameOfAccount(state.selected) !== game) {
      const row = characters.value[game].find(other => other.key === chosen.value[game]) || entries.value[game]
      if (row?.account) dashboard.selectAccount(row.account, row.role)
    }
    loadPublic(game)
  }
  // The Endfield authorization guide names the entries it could not choose between.
  const endfieldCandidates = computed(() => Object.fromEntries(['hypergryph', 'skland'].map(provider => [provider, endfieldFallbackCandidates(endfieldChoices.value, selected.value, provider)])))

  // --- What the first page and search read -----------------------------------------------------
  const overviewGames = computed(() => games.value.map(game => {
    const entry = entries.value[game.game_id], sources = Object.values(entry.sources)
    const capabilities = new Set((sources.length ? sources : [entry]).flatMap(source => accountCapabilities(source.account)))
    if (entry.sources.skland) { capabilities.add('stamina'); capabilities.add('progress') }
    return { game_id: game.game_id, display_name: game.display_name, capabilities: [...capabilities], credentials_configured: true }
  }))
  const overviewSnapshots = computed(() => Object.fromEntries(games.value.map(({ game_id }) => {
    const entry = entries.value[game_id]
    const read = source => {
      const cached = source && state.overview[source.account?.account_id]
      return cached?.role === source?.role ? cached?.snapshots || {} : {}
    }
    let snapshots = read(entry)
    if (game_id === 'endfield') {
      const passport = read(entry.sources.hypergryph), profile = read(entry.sources.skland).account
      snapshots = { ...passport, passport_account: passport.account || null }
      if (profile) {
        const part = value => ({ ...profile, payload: value ? { schema_version: 1, ...value } : null }), { base, stamina, progress } = profile.payload || {}
        snapshots.skland_account = profile
        if (base) snapshots.account = part({ nickname: base.name, level: base.level })
        snapshots.stamina = part(stamina)
        snapshots.progress = part(Array.isArray(progress) && { items: progress })
      }
    }
    return [game_id, { ...snapshots, ...publicSnapshots.value[game_id] }]
  })))
  const overviewAccounts = computed(() => Object.fromEntries(games.value.map(({ game_id }) => {
    const entry = entries.value[game_id], accounts = [entry.account, ...Object.values(entry.sources).map(source => source.account)]
    return [game_id, { state: accounts.some(account => ['expired', 'auth_expired'].includes(account?.state)) ? 'expired' : 'connected' }]
  })))
  const overviewErrors = computed(() => Object.fromEntries(games.value.flatMap(({ game_id }) => {
    const failed = privateParts(overviewSnapshots.value[game_id]).map(([, snapshot]) => snapshot?.error || snapshot?.poll_status?.error).find(Boolean)
    return failed ? [[game_id, failed]] : []
  })))
  const overviewPublicIssues = computed(() => Object.fromEntries(games.value.map(({ game_id }) =>
    [game_id, ['events', 'news'].map(cap => dataReadIssue(cap, overviewSnapshots.value[game_id][cap])).filter(Boolean)])))
  const overviewCollection = computed(() => games.value.flatMap(({ game_id }) => privateParts(overviewSnapshots.value[game_id]).map(([capability, snapshot]) => ({
    game_id, capability, last_success_at: snapshot?.poll_status?.last_success_at || snapshot?.fetched_at, consecutive_failures: snapshot?.poll_status?.consecutive_failures || 0,
    state: snapshot?.poll_status?.state === 'auth_expired' || snapshot?.state === 'auth_expired' ? 'auth_expired' : collectionState(snapshot) === 'failed' ? 'error' : snapshot?.state || 'never',
  }))))
  /** One row per game of this user, in the reader's order: its character, stamina and whether its data can be trusted. */
  const cards = computed(() => ordered(overviewGames.value, planner.saved.value.order).map(game => {
    const id = game.game_id, snapshots = overviewSnapshots.value[id], source = sourceForGame(id, overviewCollection.value), summary = summaryFor(game, snapshots)
    const expired = expiredAccess(overviewAccounts.value[id], snapshots) || source?.state === 'auth_expired', error = overviewErrors.value[id] || ''
    return { ...game, entry: entries.value[id], snapshots, source, summary, expired, error, outdated: expired || !!error || source?.state === 'error',
      stamina: staminaOf(summary, { outdated: expired || !!error || source?.state === 'error', now: now.value }) }
  }))

  // --- Reading the open page -------------------------------------------------------------------
  // Only an explicit refresh asks the archive page to reload. It keeps any edits or preview in progress.
  const archiveRevision = ref(0)
  const readCharacter = async () => { if (state.user && state.selected?.state !== 'revoked') await dashboard.loadSelectedSnapshots() }
  function readPage(force = false) {
    const { page, game } = route.value
    if (!state.user || page === 'qq-login') return Promise.resolve()
    // The side bar shows every game's stamina on every page.
    const reads = [dashboard.loadOverview()]
    if (page === 'calendar') reads.push(loadCalendar(force))
    else if (page === 'accounts') reads.push(dashboard.loadSessions())
    else if (linkedPage.value) reads.push(readCharacter(), loadPublic(game, force))
    else if (page === 'game' && force) archiveRevision.value++
    else if (page === 'today') reads.push(readCharacter(), ...games.value.map(row => loadPublic(row.game_id, force)))
    return Promise.all(reads)
  }
  /** “更新显示”: reads the caches again and never asks a game for new data. */
  async function refreshPage() {
    if (refreshing.value) return
    refreshing.value = true
    try { if (route.value.page === 'accounts') await dashboard.loadAccounts(); await readPage(true) } finally { refreshing.value = false }
  }
  /** “同步”: asks the games for new data of the selected character. */
  const syncing = computed(() => Object.values(state.refreshPending).some(Boolean))
  const sync = capability => capability === 'gacha' && state.selected?.provider === 'tajiduo' ? dashboard.refresh('gacha') : dashboard.refreshSelected()

  // Changes with the user, the character or its authorization: pages keyed by it start over, and late answers find nobody.
  const dataKey = computed(() => `${user.value}:${state.selected?.account_id}:${state.role}:${state.revision}`)
  const ready = ref(false)
  watch(user, clearPublic, { flush: 'sync' })
  watch(dataKey, () => { if (ready.value && route.value.page === 'today') readPage(); else if (ready.value && linkedPage.value) readCharacter() })
  // The calendar's game is only a filter.
  watch(() => route.value.page === 'game' ? 'game:' + route.value.game : route.value.page, (page, before) => {
    // The page of a one-time link reads nothing of the site. Whoever goes on from it arrives like a new visitor.
    if (page === 'qq-login') return
    if (before === 'qq-login') { enter(); return }
    if (!ready.value || !state.user) return
    if (linkedPage.value) enterGame(route.value.game)
    readPage()
  })
  watch(() => state.accounts, () => {
    const { page, game } = route.value
    if (ready.value && page === 'game' && state.selected && gameOfAccount(state.selected) !== game && games.value.some(row => row.game_id === game)) enterGame(game)
  }, { flush: 'post' })

  async function enter() {
    await dashboard.initialize()
    ready.value = true
    if (!state.user) return
    if (linkedPage.value) enterGame(route.value.game)
    await readPage()
  }
  async function signOut() {
    if (signingOut.value || !await router.mayLeave()) return
    signingOut.value = true; clearPublic()
    try { await dashboard.logout() } finally { signingOut.value = false }
  }
  /** Revoking the own session signs this browser out, so the identity is checked again before the list is read. */
  async function endSession(id) {
    try { await revokeSession(id); await getMe(); await dashboard.loadSessions(); return '' }
    catch (error) { return error.status === 401 || error.name === 'AbortError' ? '' : error.message }
  }

  // --- The event sheet, on every page ------------------------------------------------------------
  // Kept by key: a refreshed snapshot replaces the event, and the open sheet follows it.
  // On the calendar the address names the event, so a link to it can be shared.
  const sheetKey = ref('')
  const openedKey = computed(() => route.value.page === 'calendar' ? route.value.query.get('event') || '' : sheetKey.value)
  const allEvents = computed(() => collectCalendarEvents(GAMES, publicSnapshots.value).map(event => ({ ...event, key: calendarEventKey(event) })))
  const openedEvent = computed(() => openedKey.value ? allEvents.value.find(event => event.key === openedKey.value) || null : null)
  const showEvent = key => { if (route.value.page === 'calendar') router.replaceQuery({ event: key }); else sheetKey.value = key }
  const openEvent = event => showEvent(calendarEventKey(event)), closeEvent = () => showEvent('')
  watch([() => route.value.page, () => route.value.game, user], () => { sheetKey.value = '' }, { flush: 'sync' })

  // --- The minute check ------------------------------------------------------------------------
  let polling = false, lastPoll = Date.now(), timer
  async function poll() {
    // A hidden tab waits and catches up when shown again; a running sync settles first.
    if (document.hidden || !state.user || route.value.page === 'qq-login' || syncing.value || polling) return
    polling = true; lastPoll = Date.now()
    try { await dashboard.initialize(); await readPage() } finally { polling = false }
  }
  const schedule = () => { clearInterval(timer); timer = setInterval(poll, POLL_MS) }
  const shown = () => { if (document.hidden) return; now.value = Date.now(); if (Date.now() - lastPoll > POLL_MS) { schedule(); poll() } }
  const ticking = setInterval(() => { if (!document.hidden) now.value = Date.now() }, CLOCK_MS)
  document.addEventListener('visibilitychange', shown)
  schedule()
  onScopeDispose(() => {
    clearInterval(timer); clearInterval(ticking); document.removeEventListener('visibilitychange', shown)
    router.dispose(); dashboard.dispose(); clearPublic()
  })

  return {
    state, route, go: router.go, replaceQuery: router.replaceQuery, guard: router.guard, mayLeave: router.mayLeave, hideAddress: router.hideAddress, now, user, marks, planner, dashboard,
    isAdmin: computed(() => state.user?.is_admin === true), gameOf,
    publicSnapshots, publicErrors, calendarLoading, loadCalendar, allEvents, openedKey, openedEvent, openEvent, closeEvent,
    games, cards, characters, entries, selected, choose, endfieldCandidates,
    overview: { games: overviewGames, snapshots: overviewSnapshots, accounts: overviewAccounts, errors: overviewErrors, publicIssues: overviewPublicIssues, collection: overviewCollection },
    dataKey, archiveRevision, refreshing, refreshPage, syncing, sync, enter, signOut, signingOut, endSession,
  }
}
export const provideWorkspace = workspace => { provide(KEY, workspace); return workspace }
export const useWorkspace = () => inject(KEY)

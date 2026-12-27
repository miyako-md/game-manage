import { reactive, toRaw } from 'vue'
import { getAccountScope, isCloudMode, requestJson } from './http-client.js'
import { progressFor } from './role-progress.js'

// The panel and the item list share the same choice for the exact response.
// A replaced snapshot (or a different account) gets a new state, even for the same character.
const choices = new WeakMap()

function variants(report) {
  const withdrawn = report.needs_choice === true && report.play === ''
  if (!Array.isArray(report.plays) || report.plays.length < (withdrawn ? 1 : 2) || report.plays.length > 8) return null
  const variants = new Map()
  for (const entry of report.plays) {
    const play = entry?.play
    const view = play === report.play ? report : entry?.report
    if (typeof play !== 'string' || !play.trim() || play.length > 40 || variants.has(play) ||
        typeof view?.title !== 'string' || !view.title.trim() || !Array.isArray(view.lines) || !view.lines.length ||
        !view.lines.every(line => typeof line === 'string' && line.trim())) return null
    variants.set(play, view)
  }
  return withdrawn || variants.has(report.play) ? variants : null
}

export function rolePlays(game, response, character, requestKey) {
  const report = progressFor(game, response, character, requestKey)
  if (!report || !['nte', 'wuthering_waves'].includes(game)) return { report }
  const views = variants(report)
  if (!views) return { report }
  const key = toRaw(report)
  if (!choices.has(key)) choices.set(key, reactive({ active: report.play, saving: false, error: false }))
  const state = choices.get(key)
  const current = views.get(state.active) ?? report
  // A training-only alternative has no gear marks. Do not fall through to the old weights.
  const marks = current.marks ?? ([...views.values()].some(view => Array.isArray(view.marks)) ? [] : undefined)
  const suffix = ' · ' + state.active
  const title = current.title.endsWith(suffix) ? current.title.slice(0, -suffix.length) : current.title

  async function choose(play) {
    if (state.saving || play === state.active || !views.has(play)) return
    state.saving = true
    state.error = false
    try {
      let base = '/api'
      if (isCloudMode()) {
        const scope = getAccountScope()
        if (!scope?.account_id || !scope.role_id ||
            (response.account_id && response.account_id !== scope.account_id) ||
            (response.role_id && response.role_id !== scope.role_id)) throw new Error('scope changed')
        base += '/accounts/' + encodeURIComponent(scope.account_id) + '/roles/' + encodeURIComponent(scope.role_id)
      }
      const path = base + '/assessment/' + game + '/' + encodeURIComponent(character) + '/play'
      const answer = await requestJson(path, { method: 'PUT', body: { play }, timeoutMs: 10000 })
      if (answer?.play !== play) throw new Error('selection changed')
      state.active = play
    } catch {
      state.error = true
    } finally {
      state.saving = false
    }
  }
  return { report: { ...current, title, marks }, names: [...views.keys()], state, choose }
}

export function marksForPlay(...args) {
  return rolePlays(...args).report?.marks
}

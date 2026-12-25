import { createApp, nextTick } from 'vue'
import AccountSheet from './AccountSheet.vue'
import AchievementsSheet from './AchievementsSheet.vue'
import AreasSheet from './AreasSheet.vue'
import CalendarSheet from './CalendarSheet.vue'
import CarsSheet from './CarsSheet.vue'
import ChallengesSheet from './ChallengesSheet.vue'
import CombatSheet from './CombatSheet.vue'
import GuideSheet from './GuideSheet.vue'
import HelpSheet from './HelpSheet.vue'
import HousesSheet from './HousesSheet.vue'
import IncomeSheet from './IncomeSheet.vue'
import LandsSheet from './LandsSheet.vue'
import MedalsSheet from './MedalsSheet.vue'
import NewsSheet from './NewsSheet.vue'
import NoticeSheet from './NoticeSheet.vue'
import OverviewSheet from './OverviewSheet.vue'
import PlanSheet from './PlanSheet.vue'
import PullsSheet from './PullsSheet.vue'
import RegionsSheet from './RegionsSheet.vue'
import RoleSheet from './RoleSheet.vue'
import RosterSheet from './RosterSheet.vue'
import ShipSheet from './ShipSheet.vue'
import SummarySheet from './SummarySheet.vue'
import TeamsSheet from './TeamsSheet.vue'
import TrialSheet from './TrialSheet.vue'
import { GAMES } from './games.js'
import { createPictures } from './pictures.js'
import { auditLayout } from '../layout-audit.js'
import '@fontsource/noto-sans-sc/400.css'
import '@fontsource/noto-sans-sc/700.css'
import '@fontsource/noto-sans-sc/900.css'
import './sheet.css'

const SHEETS = { account: AccountSheet, calendar: CalendarSheet, guide: GuideSheet, help: HelpSheet, news: NewsSheet, overview: OverviewSheet, plan: PlanSheet, pulls: PullsSheet, role: RoleSheet, roster: RosterSheet, summary: SummarySheet, tip: NoticeSheet, trial: TrialSheet,
  lands: LandsSheet, combat: CombatSheet, income: IncomeSheet, areas: AreasSheet, achievements: AchievementsSheet, houses: HousesSheet, cars: CarsSheet, teams: TeamsSheet, regions: RegionsSheet, challenges: ChallengesSheet, ship: ShipSheet, medals: MedalsSheet }
const INTERNAL_NAME = /角色[ \t]*\d{3,}|共鸣者[ \t]*\d{3,}|角色\/弧盘|fork_[a-z_]+|CHARACTER_[A-Z_]+|char_\d+_[a-z]+/g
const frame = () => new Promise(resolve => requestAnimationFrame(resolve))
let app = null

window.disposeLongRender = async () => {
  if (app) app.unmount()
  app = null
  document.querySelector('#app').replaceChildren()
  await nextTick(); await frame()
}

/** The smallest text that is shown, in pixels. */
function smallestText(root) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  let node, smallest = Infinity
  while ((node = walker.nextNode())) if (node.textContent.trim()) smallest = Math.min(smallest, parseFloat(getComputedStyle(node.parentElement).fontSize))
  return smallest === Infinity ? null : smallest
}

/**
 * A number is one line. Where a real one is longer than the approved picture had room for, it gets smaller,
 * never below the smallest text; the large ones of one row stay equally large.
 */
function fitNumbers(root) {
  const numbers = [...root.querySelectorAll('.num')].filter(number => number.textContent.trim())
  const tooWide = number => {
    let box = number.parentElement
    while (box !== root && getComputedStyle(box).display.startsWith('inline')) box = box.parentElement
    const area = box.getBoundingClientRect(), style = getComputedStyle(box), range = document.createRange()
    range.selectNodeContents(number)
    const text = range.getBoundingClientRect()
    return text.right > area.right - parseFloat(style.borderRightWidth) - parseFloat(style.paddingRight) + 1 || box.scrollWidth > box.clientWidth + 1
  }
  for (const number of numbers) {
    const row = number.closest('.big2, .st3'), together = row ? [...row.querySelectorAll('.num')] : [number]
    for (let size = parseFloat(getComputedStyle(number).fontSize); size > 26 && tooWide(number);) {
      size = Math.max(26, size * .95)
      for (const each of together) each.style.fontSize = `${size}px`
    }
  }
}

window.mountLongRender = async request => {
  const state = { job_id: request.job_id, input_fingerprint: request.input_fingerprint }
  window.__LONG_RENDER_STATE__ = { ...state, state: 'loading' }
  try {
    await window.disposeLongRender()
    const { snapshot } = request, sheet = SHEETS[snapshot.kind]
    if (!sheet) throw Error('unknown_sheet')
    const pictures = createPictures(request), root = document.createElement('div')
    root.className = ['qq-sheet', GAMES[snapshot.game]?.style].filter(Boolean).join(' ')
    document.querySelector('#app').append(root)
    app = createApp(sheet, { snapshot }); app.provide('pictures', pictures); app.mount(root); await nextTick()
    // Decoding tells a picture's shape, which may change how it is shown; an unreadable one makes way for the next choice.
    const decoded = new WeakMap()
    for (let round = 0; round < 8; round++) {
      const pending = [...root.querySelectorAll('img')].filter(image => decoded.get(image) !== image.getAttribute('src'))
      if (!pending.length) break
      await Promise.all(pending.map(async image => {
        const source = image.getAttribute('src'); image.loading = 'eager'
        try {
          await image.decode(); decoded.set(image, source)
          if (!pictures.sizes.has(source)) pictures.sizes.set(source, { width: image.naturalWidth, height: image.naturalHeight })
        } catch { pictures.failed.add(source); pictures.missing.add(image.alt || '图片') }
      }))
      await nextTick()
    }
    if ([...root.querySelectorAll('img')].some(image => !image.complete || !image.naturalWidth)) throw Error('unresolved_image')
    await document.fonts.ready; await frame(); await frame(); await document.fonts.ready
    // Text in a font that did not arrive has other widths and weights than the approved picture.
    if ([...document.fonts].some(face => face.status === 'error' || face.status === 'loading')) throw Error('font_unavailable')
    fitNumbers(root)
    // Whole pixels, or the page behind shows through in the last row.
    root.style.height = `${Math.ceil(root.getBoundingClientRect().height)}px`
    const box = root.getBoundingClientRect(), overflow = []
    for (const element of root.querySelectorAll('*')) {
      // Its frame cuts an enlarged picture off, and the frame is checked itself.
      if (element.parentElement.matches('.sl')) continue
      const area = element.getBoundingClientRect()
      if (area.width && area.height && (area.left < box.left - 2 || area.right > box.right + 2 || area.bottom > box.bottom + 2)) overflow.push('outside_image')
    }
    const audit = auditLayout(root, root), badNames = [...root.innerText.matchAll(INTERNAL_NAME)].map(match => match[0])
    window.__LONG_RENDER_STATE__ = {
      ...state, state: 'ready', width: Math.ceil(box.width), height: Math.ceil(box.height), overflow,
      layout_issues: audit.issueCount, layout_details: audit.issues.slice(0, 8), min_font: smallestText(root),
      bad_names: badNames.length, bad_name_matches: badNames.slice(0, 4), missing_assets: [...pictures.missing].slice(0, 64),
      fonts: [...new Set([...document.fonts].filter(face => face.status === 'loaded').map(face => `${face.family.replaceAll('"', '')} ${face.weight}`))].sort(),
    }
  } catch { window.__LONG_RENDER_STATE__ = { ...state, state: 'failed', error: 'render_readiness_failed' } }
}

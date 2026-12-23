import { sceneArt } from '../../app/art.js'

// Each region's picture on the official site's map page, which names them (拉海洛 lies under 罗伊冰原, 布法罗山脉 in 新联邦).
const LANDS = { 瑝珑: 'huanglong', 黎那汐塔: 'rinascita', 罗伊冰原: 'roya', 新联邦: 'federation', 黑海岸: 'shores' }
export const landArt = name => Object.hasOwn(LANDS, name) ? sceneArt(`wuwa-land-${LANDS[name]}`) : ''

const NEAR = 85
const full = part => part.progress != null && part.progress >= 100
/** 100 less a share like 98.2, without the noise of the subtraction. */
const left = progress => Number((100 - progress).toFixed(2))

/** One region with its areas in the order to visit them: nearly full first, unknown last; full ones and those at 0 apart. */
export function regionView({ name, progress, areas }) {
  const done = areas.filter(full), fresh = areas.filter(area => area.progress === 0), unknown = areas.filter(area => area.progress == null)
  return { name, progress, total: areas.length, done, fresh, unknown: unknown.length, picture: landArt(name),
    open: [...areas.filter(area => area.progress > 0 && !full(area)).sort((a, b) => b.progress - a.progress), ...unknown],
    finished: full({ progress }) && done.length === areas.length,
    // Every number has to say 0; one unknown area is enough to say nothing.
    untouched: progress === 0 && fresh.length === areas.length }
}
/** The regions still open in front, those that are finished or say nothing behind, and the areas that need one last visit. */
export function explorationView(map) {
  const regions = map.regions.map(regionView), quiet = region => region.finished || (region.progress == null && !region.total)
  const open = regions.filter(region => !quiet(region))
  return { open: open.length ? [...open.filter(region => !region.untouched), ...open.filter(region => region.untouched)] : regions, rest: open.length ? regions.filter(quiet) : [],
    near: regions.flatMap(region => region.open.filter(area => area.progress >= NEAR).map(area => ({ ...area, region: region.name, left: left(area.progress) }))).sort((a, b) => b.progress - a.progress) }
}
/** "共 16 个区域，6 个已完成"; without areas only what the region itself says. */
export function areaCount(region) {
  if (!region.total) return region.finished ? '全部探索完' : '来源没有提供各区域的进度'
  if (region.untouched) return `共 ${region.total} 个区域`
  return [`共 ${region.total} 个区域`, region.done.length === region.total ? '全部完成' : `${region.done.length} 个已完成`, region.unknown && `${region.unknown} 个未知`].filter(Boolean).join('，')
}

/** The echoes by level with their shares of the bar. `unlisted` are those of the total that no level names. */
export function echoLevels({ total, levels }) {
  const sum = levels.reduce((all, row) => all + (row.value ?? 0), 0), whole = levels.every(row => row.value != null)
  return { rows: levels.map((row, index) => ({ ...row, share: row.value > 0 ? row.value / sum * 100 : 0, strength: Math.round(100 - 70 * (levels.length - 1 - index) / Math.max(1, levels.length - 1)) })), unlisted: whole && levels.length && typeof total === 'number' && total > sum ? total - sum : 0 }
}

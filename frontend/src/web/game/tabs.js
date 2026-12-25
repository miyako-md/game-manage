import { sectionsFor } from '../../search-index.js'
import { lazyPage } from '@/app/lazy-page.js'

const PAGES = {
  wuthering_waves: {
    profile: () => import('./wuwa/ProfileTab.vue'), roles: () => import('./wuwa/RolesTab.vue'), gacha: () => import('./wuwa/GachaTab.vue'),
    exploration: () => import('./wuwa/ExplorationTab.vue'), combat: () => import('./wuwa/CombatTab.vue'), activities: () => import('./wuwa/ActivitiesTab.vue'),
    resources: () => import('./wuwa/ResourcesTab.vue'), history: () => import('./wuwa/HistoryTab.vue'), news: () => import('./NewsTab.vue'),
  },
  nte: {
    overview: () => import('./nte/OverviewTab.vue'), characters: () => import('./nte/CharactersTab.vue'), gacha: () => import('./nte/GachaTab.vue'),
    assets: () => import('./nte/AssetsTab.vue'), teams: () => import('./nte/TeamsTab.vue'), news: () => import('./NewsTab.vue'), all: () => import('./nte/AllTab.vue'),
  },
  endfield: {
    overview: () => import('./endfield/OverviewTab.vue'), operators: () => import('./endfield/OperatorsTab.vue'), gacha: () => import('./endfield/GachaTab.vue'),
    regions: () => import('./endfield/RegionsTab.vue'), ship: () => import('./endfield/ShipTab.vue'), honor: () => import('./endfield/HonorTab.vue'),
    challenges: () => import('./endfield/ChallengesTab.vue'), news: () => import('./endfield/NewsTab.vue'), map: () => import('./endfield/MapTab.vue'), blueprints: () => import('./endfield/BlueprintsTab.vue'),
  },
}
const COMPONENTS = Object.fromEntries(Object.entries(PAGES).map(([game, pages]) => [game, Object.fromEntries(Object.entries(pages).map(([tab, load]) => [tab, lazyPage(load)]))]))
// Shorter names than the shared ones (workspace search), and the characters first. The rest keep the order they had.
const LABELS = {
  wuthering_waves: { gacha: '抽卡', exploration: '探索', resources: '资源', history: '成长', news: '公告' },
  nte: { gacha: '抽卡', assets: '收藏', teams: '配队', news: '公告' },
  endfield: { operators: '干员', gacha: '抽卡', regions: '地区', honor: '光荣之路', challenges: '挑战', news: '公告', map: '地图图鉴', blueprints: '蓝图' },
}
const FIRST = { wuthering_waves: ['roles', 'profile', 'combat', 'gacha'], nte: ['characters', 'overview', 'gacha', 'assets', 'teams'], endfield: ['operators', 'overview', 'ship', 'challenges', 'gacha', 'blueprints'] }
/** The name of a tab here; search uses it too. */
export const tabLabel = (game_id, id, label) => LABELS[game_id]?.[id] || label
// Names used by older addresses and bookmarks.
const ALIASES = { wuthering_waves: { characters: 'roles', overview: 'profile', all: 'profile' }, nte: { guides: 'characters' }, endfield: {} }

/** The tabs a game shows with these capabilities: [{ id, label, component }]. */
export function tabsFor(game_id, capabilities) {
  const place = ([id]) => { const at = FIRST[game_id].indexOf(id); return at < 0 ? 99 : at }
  const sections = sectionsFor({ game_id, capabilities }).map(([id, label]) => [id, tabLabel(game_id, id, label)]).sort((a, b) => place(a) - place(b))
  if (game_id === 'nte') sections.push(['all', '全部'])
  return sections.map(([id, label]) => ({ id, label, component: COMPONENTS[game_id][id] }))
}
/** The tab an address, or the browser's memory, asks for; '' when the game has no such tab. */
export function findTab(game_id, tabs, asked) {
  const id = ALIASES[game_id]?.[asked] || asked
  return tabs.some(tab => tab.id === id) ? id : ''
}

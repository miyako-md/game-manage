import { sectionsFor } from '../../search-index.js'
import { lazyPage } from '@/app/lazy-page.js'

// The tabs and their names are those search opens (search-index.js), so both always agree.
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
// Names used by older addresses and bookmarks.
const ALIASES = { wuthering_waves: { characters: 'roles', overview: 'profile', all: 'profile' }, nte: { guides: 'characters' }, endfield: {} }

/** The tabs a game shows with these capabilities: [{ id, label, component }]. */
export function tabsFor(game_id, capabilities) {
  const sections = sectionsFor({ game_id, capabilities }).map(([id, label]) => [id, label])
  if (game_id === 'nte') sections.push(['all', '全部'])
  return sections.map(([id, label]) => ({ id, label, component: COMPONENTS[game_id][id] }))
}
/** The tab an address, or the browser's memory, asks for; '' when the game has no such tab. */
export function findTab(game_id, tabs, asked) {
  const id = ALIASES[game_id]?.[asked] || asked
  return tabs.some(tab => tab.id === id) ? id : ''
}

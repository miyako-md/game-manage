import { archiveCovers, archives } from '../../archive-games.js'

/** Games with grants and public feeds. `game_id` is also the `line-*` class in style.css. */
export const GAMES = [
  { game_id: 'wuthering_waves', display_name: '鸣潮', mark: '鸣', resource: '结晶波片', providers: ['kuro'] },
  { game_id: 'nte', display_name: '异环', mark: '异', resource: '本性像素', providers: ['tajiduo'] },
  { game_id: 'endfield', display_name: '终末地', mark: '终', resource: '理智', providers: ['hypergryph', 'skland'] },
]
/** Draw archives have their own account-scoped routes outside the public feed. */
export const ARCHIVES = Object.entries(archives).map(([game_id, { title, short, mark, icon }]) => ({
  game_id, display_name: title, short, mark, icon, cover: archiveCovers[game_id],
}))
/** Every signed-in user may read these for each game, with or without an account of their own. */
export const PUBLIC_CAPABILITIES = ['news', 'events']
/** Where a grant's data comes from, as the reader knows it. */
export const sourceName = account => ({ kuro: '库街区', tajiduo: '塔吉多', hypergryph: '鹰角寻访', skland: '森空岛档案' })[account?.provider] || '游戏授权'
export const linkedGameOf = id => GAMES.find(game => game.game_id === id)
export const archiveOf = id => ARCHIVES.find(game => game.game_id === id)
export const gameOf = id => linkedGameOf(id) || archiveOf(id)
export const gameOfAccount = account => GAMES.find(game => game.providers.includes(account?.provider))?.game_id || ''

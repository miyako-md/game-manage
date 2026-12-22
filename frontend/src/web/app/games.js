/** The three lines, in the order the site lists them. `game_id` is also the `line-*` class in style.css. */
export const GAMES = [
  { game_id: 'wuthering_waves', display_name: '鸣潮', mark: '鸣', resource: '结晶波片', providers: ['kuro'] },
  { game_id: 'nte', display_name: '异环', mark: '异', resource: '本性像素', providers: ['tajiduo'] },
  { game_id: 'endfield', display_name: '终末地', mark: '终', resource: '理智', providers: ['hypergryph', 'skland'] },
]
/** Every signed-in user may read these for each game, with or without an account of their own. */
export const PUBLIC_CAPABILITIES = ['news', 'events']
export const gameOf = id => GAMES.find(game => game.game_id === id)
export const gameOfAccount = account => GAMES.find(game => game.providers.includes(account?.provider))?.game_id || ''

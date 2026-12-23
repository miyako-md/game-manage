import { endfieldChannelLabel } from '../../endfield-accounts.js'
import { readAt } from '../app/format.js'
import { GAMES, gameOfAccount, sourceName } from '../app/games.js'

export const STATES = { active: '正常', connected: '正常', configured: '正常', expired: '已过期', auth_expired: '已过期', revoked: '已撤销', unconfigured: '未授权', credential_unavailable: '授权凭据不可用', role_unavailable: '角色不在授权范围内' }
export const works = account => ['active', 'connected', 'configured'].includes(account.state)
/** What each of Endfield's two grants is good for; the other games have one grant for everything. */
export const GIVES = { hypergryph: '抽卡记录', skland: '理智和干员' }
const LEVELS = { wuthering_waves: '联觉等级', endfield: '权限等级' }

const isRefused = snapshot => [snapshot?.state, snapshot?.poll_status?.state].includes('auth_expired')

/** Where a Skland grant comes from, when the server says so. */
export function originOf(account, accounts) {
  if (account.provider === 'hypergryph') return endfieldChannelLabel(account.channel)
  if (account.provider !== 'skland') return ''
  if (account.authorization_source === 'manual') return '手动连接'
  if (account.authorization_source !== 'passport') return '来源未提供'
  const parent = accounts.find(row => row.account_id === account.parent_account_id && row.provider === 'hypergryph'), role = parent?.roles?.find(row => row.role_id === account.parent_role_id)
  return `来自鹰角授权${role?.display_name ? `“${role.display_name}”` : ''}${parent?.state?.startsWith('revoked') ? '（已撤销）' : ''}`
}

/**
 * One card per game: whose account it shows, what its grants give and whether anything needs the reader.
 * `rows` are the first page's cards (workspace.js). A grant that stopped working outweighs one that works,
 * unless another grant of the same source still does; a revoked grant is as good as none.
 */
export function gameCards(accounts, rows, now) {
  return GAMES.map(({ game_id, display_name, providers }) => {
    const all = accounts.filter(account => gameOfAccount(account) === game_id), usable = all.filter(account => account.state !== 'revoked'), row = rows.find(card => card.game_id === game_id)
    const sources = providers.map(provider => { const own = usable.filter(account => account.provider === provider); return { provider, name: sourceName({ provider }), gives: GIVES[provider], count: own.length, state: !own.length ? 'missing' : own.some(works) ? 'ok' : 'broken', reason: own.length && !own.some(works) ? STATES[own[0].state] || '状态未知' : '' } })
    // The game can refuse a grant the site still lists as good; the readings say which of Endfield's two it was.
    const refused = row?.expired && !sources.some(source => source.state === 'broken') && usable.length ? sources.find(source => source.provider === 'skland' && source.count && isRefused(row.snapshots?.skland_account)) || sources.find(source => source.count) : null
    if (refused) Object.assign(refused, { state: 'broken', reason: '已过期' })
    const broken = sources.find(source => source.state === 'broken'), state = !usable.length ? 'none' : broken ? 'expired' : row?.error ? 'failed' : 'ok'
    const read = row?.summary?.fetchedAt, kept = read ? `显示的是${readAt(read, now)} 的数据` : '还没有同步过数据'
    const entry = row?.entry, server = row?.snapshots?.account?.payload?.extra?.server_name || (/^授权 \d/.test(entry?.server || '') ? '' : entry?.server)
    return { game: game_id, title: display_name, accounts: all, state, sources, repair: broken?.provider || '',
      name: state === 'none' ? '还没连接账号' : row?.summary?.nickname || entry?.name || '未命名角色',
      about: state === 'none' ? '' : [server, row?.summary?.level != null && `${LEVELS[game_id] || '等级'} ${row.summary.level}`].filter(Boolean).join('，'),
      note: { none: '连接后同步体力和角色进度', expired: broken && `${providers.length > 1 ? broken.name : ''}${broken.reason}，${kept}`, failed: `同步失败，${kept}`, ok: read ? `${readAt(read, now)} 更新` : '还没有同步过数据' }[state] }
  })
}

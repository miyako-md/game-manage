import { echoBadges, echoStatFlags, isDefaultScore, nteBadges, nteStatFlags, scoreHero } from '../assessment-display.js'

/**
 * Everything the picture of one character says about its score: the number at the top, the mark of each piece,
 * which rows are effective, and whose weights these are. Nothing is calculated here. Replace this file and
 * RoleScore.vue to show another score.
 *
 * `pieces` are the worn ones in order; `source` is what the assessment names them by.
 */
export function readScore(game, assessment, source, pieces) {
  const echoes = game === 'wuthering_waves', word = echoes ? '声骸' : '装备', rows = echoes ? '副词条' : '词条'
  const badges = echoes ? echoBadges(assessment, source) : nteBadges(assessment, source), flags = echoes ? echoStatFlags(assessment, source) : nteStatFlags(assessment, source)
  const hero = scoreHero(assessment), scored = pieces.filter(piece => badges.has(piece.item)).length
  const left = pieces.map((piece, index) => ({ ...piece, place: index + 1 })).filter(piece => !badges.has(piece.item))
  const places = list => `第 ${list.map(piece => piece.place).join('、')} 件`
  const bare = left.filter(piece => !piece.rows), other = left.filter(piece => piece.rows)
  const missing = [bare.length ? `${places(bare)}没有${rows}数据` : '', other.length ? `${places(other)}不能评分` : ''].filter(Boolean).join('，')
  const total = { scored: () => ({ value: hero.value, title: `${word}评分（${scored || pieces.length} 件合计）`, text: [hero.grade ? `${hero.grade} 级` : '', hero.max ? `满分 ${hero.max}` : ''].filter(Boolean).join('，') }),
    partial: () => ({ value: hero.value, title: `${word}评分（${hero.count} 件合计）`, text: missing }),
    none: () => ({ title: '没有评分', text: '这名角色还没有默认权重' }),
    unscorable: () => ({ title: '不能评分', text: missing || '读到的数据不够' }),
    absent: () => ({ title: '没有评分', text: '还没有算过' }) }[hero.kind]()
  if (!pieces.length) Object.assign(total, { value: undefined, title: '没有评分', text: `没有${word}数据` })
  const shown = total.value != null
  return {
    total, badge: piece => badges.get(piece) || null,
    /** true: effective, false: not, undefined: unknown. */
    effective: (piece, key) => flags.get(piece)?.get(key), marked: flags.size > 0,
    // 异环工坊 asks every page showing its weights to credit it in these words.
    credit: !shown ? '' : isDefaultScore(assessment) ? { xwuid_snapshot: `${word}评分非官方，权重取自开源插件 XWUID。`, nte_workshop: `${word}评分非官方，权重配置来自：异环工坊。` }[assessment.attribution] || `${word}评分非官方。`
      : assessment?.origin === 'user_configured' ? `${word}评分用的是个人权重。` : `${word}评分非官方。`,
  }
}

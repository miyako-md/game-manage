import { beijing } from './fake-cloud.js'
// Invented data for the wuwa pages, in the shapes the server sends. Character, weapon and echo names are
// those of the game; the accounts, the records and every number are made up. See createFakeCloud.
const HOUR = 3600000, DAY = 24 * HOUR
export const SERVER = '76402e5b20be2c39f095a152090afddc'
const UID = '100000001', OTHER = '100000002'
const plain = time => beijing(time).slice(0, 19)
const utc = time => new Date(time).toISOString()
const stat = (attribute_name, attribute_value) => ({ attribute_name, attribute_value })
const own = (uid = UID) => ({ schema_version: 1, role_id: uid, server_id: SERVER })

// id, name, attribute, weapon, stars, level, chain, breach, total skill level, main
const ROSTER = [
  [1304, '今汐', '衍射', '长刃', 5, 90, 2, 6, 46, true], [1505, '守岸人', '衍射', '音感仪', 5, 90, 0, 6, 40], [1205, '长离', '热熔', '迅刀', 5, 90, 6, 6, 50], [1409, '卡提希娅', '气动', '迅刀', 5, 80, 1, 5, 33],
  [1506, '菲比', '衍射', '音感仪', 5, 70, 0, 4, 24], [1503, '维里奈', '衍射', '音感仪', 5, 60, 3, 4, 18], [1402, '秧秧', '气动', '迅刀', 4, 60, 6, 4, 15], [1102, '散华', '冷凝', '迅刀', 4, 70, 6, 5, 28], [1204, '莫特斐', '热熔', '佩枪', 4, 50, 4, 3, 12],
  [1303, '渊武', '导电', '臂铠', 4, 20, 5, 1, 5], [1602, '丹瑾', '湮灭', '迅刀', 4, 1, 0, 0, 5],
  // Not everything is known: a level the source left out, a form of the lead, a character with a long name and nothing else.
  [1202, '炽霞', '热熔', '佩枪', 4, null, null, null, null], [1408, '漂泊者', '气动', '迅刀', 5, 90, 6, 6, 44], [9901, '名字特别长的示例联动共鸣者·限定演出形态', null, null, null, 40, 0, 2, null],
]
const roster = (rows, uid, now) => rows.map(([role_id, name, attribute, weapon, star_level, level, chain, breach, total, main]) => ({
  role_id, name, level, attribute, breach, chain, star_level, weapon, icon_url: null, is_main: !!main,
  extra: { role_id, role_name: name, level, is_main_role: !!main, total_skill_level: total, account_role_id: uid, server_id: SERVER, provenance: { endpoint: 'roleData', fetched_at: utc(now - 180000) } },
}))

const SKILLS = ['常态攻击', '共鸣技能', '共鸣回路', '共鸣解放', '变奏技能', '固有技能']
const ECHOES = [['角', 4, [['暴击', '22%'], ['攻击', '150']]], ['霁息兽尊', 3, [['衍射伤害加成', '30%'], ['攻击', '100']]], ['天傀劫煞', 3, [['攻击', '30%'], ['攻击', '100']]], ['融躯战士', 1, [['攻击', '18%'], ['生命', '2280']]], ['不熄猎手', 1, [['攻击', '18%'], ['生命', '2280']]]]
const SUBS = [['暴击', '8.7%'], ['暴击伤害', '17.4%'], ['攻击', '9.4%'], ['共鸣效率', '10%'], ['防御', '50']]
/** The panel of one character. `shift` makes an older record differ from the current one. */
export function fakeDetail([role_id, role_name, attribute_name, weapon_type_name, star_level, level, chain, breach], shift = 0) {
  const own = level == null ? null : Math.max(1, level - shift)
  return {
    level: own, role: { role_id, role_name, attribute_name, weapon_type_name, star_level, level: own, breach, chain_unlock_num: chain, is_main_role: role_id === 1304, future_field: '来源新增的内容' },
    role_skin: { skin_id: 1, skin_name: '默认外观', quality_name: '初始', is_addition: false },
    role_attribute_list: own == null ? [] : [stat('生命', String(120 * own + 4000)), stat('攻击', String(18 * own + 420)), stat('防御', String(11 * own + 200)), stat('共鸣效率', '119.2%'), stat('暴击', '63.4%'), stat('暴击伤害', '241.6%'), stat(`${attribute_name || '全'}伤害加成`, '52%')],
    weapon_data: own == null ? null : { level: own, breach, reson_level: 1, weapon: { weapon_id: 21010026, weapon_name: role_id === 1304 ? '时和岁稔' : '示例武器', weapon_star_level: star_level, weapon_icon: null, weapon_effect_name: '示例效果' }, main_prop_list: [stat('攻击', '587'), stat('暴击', '24.3%')] },
    skill_list: own == null ? [] : SKILLS.map((name, index) => ({ level: index === 5 ? null : Math.max(1, Math.ceil(own / 10) - index % 3), skill: { id: index, name: `示例${name}`, type: name, icon_url: null } })),
    chain_list: Array.from({ length: 6 }, (_, index) => ({ order: index + 1, name: `示例共鸣链第${'一二三四五六'[index]}节`, unlocked: chain == null ? null : index < chain, icon_url: null })),
    phantom_data: own == null ? null : { cost: 12, equip_phantom_list: ECHOES.map(([name, cost, main], index) => ({ level: index === 4 ? 10 : 25, cost, quality: 5, phantom_prop: { phantom_id: 390080 + index, name, cost, icon_url: null }, fetter_detail: { group_id: 5, name: '浮星祛暗', num: 5, icon_url: null }, main_props: main.map(row => stat(...row)), sub_props: index === 4 ? null : SUBS.map(row => stat(...row)) })) },
    equip_phantom_attribute_list: [stat('攻击', '680'), stat('暴击', '56.8%')], equip_phantom_add_prop_list: [stat('衍射伤害加成', '30%')],
  }
}

/** The equipped echoes by the built-in weights. The last echo has no substats, so the whole set has no score. */
export function fakeAssessment(id, whole = id === 1304) {
  const base = { model_version: 'builtin-2026-10-28', weight_version: 'builtin-2026-10-28', source: 'builtin_default', origin: 'builtin_default', unofficial: true, attribution: 'xwuid_snapshot', formula: 'wuwa-echo-default-v1', formula_text: '单件等于词条显示值乘以权重的合计，再除以这个 COST 的理论满分，乘以 50。', contributions: [], rounding_adjustment: '0' }
  if (id === 9901 || id === 1202) return { ...base, status: 'unconfigured', reason: 'NO_WEIGHTS', model_version: 'unconfigured', source: 'user_configured', origin: 'user_configured', attribution: null, value: null, grade: null, max_value: null, item_results: [], partial: null, partial_known_total: null }
  const part = (item_id, observation_id, contribution_id, current_value, weight, value) => ({ item_id, observation_id, contribution_id, current_value, unit: contribution_id.endsWith('_flat') ? 'flat' : 'ratio', weight, value, effective: Number(weight) > 0 })
  const items = ECHOES.map(([, cost], index) => {
    const item_id = `echo:${index}:${390080 + index}`
    return index === 4 && !whole ? { ...base, item_id, cost, status: 'unscorable', reason: 'UNKNOWN_STAT_COMPLETENESS', value: null, grade: null, max_value: null }
      : { ...base, item_id, cost, status: 'scored', reason: null, value: (38.52 - index * 2.31).toFixed(2), grade: index < 2 ? 'ss' : 's', max_value: 50, contributions: [part(item_id, 'main_props:0', cost === 3 && !index ? 'spectro_damage' : 'crit_rate', '22', '0.5', '11'), part(item_id, 'sub_props:0', 'crit_rate', '8.7', '2', '17.4'), part(item_id, 'sub_props:1', 'crit_damage', '17.4', '1', '17.4'), part(item_id, 'sub_props:4', 'defense_flat', '50', '0', '0')] }
  })
  const total = items.reduce((sum, item) => sum + Number(item.value || 0), 0).toFixed(2)
  return { ...base, max_value: 250, item_results: items, contributions: whole ? items.flatMap(item => item.contributions) : [], status: whole ? 'scored' : 'unscorable', reason: whole ? null : 'UNKNOWN_STAT_COMPLETENESS', value: whole ? total : null, grade: whole ? 's' : null, partial: !whole, partial_known_total: whole ? null : total }
}
const echoModel = id => ({ game: 'wuthering_waves', character_id: String(id), version: 'builtin-2026-10-28', source: 'builtin_default', attribution: 'xwuid_snapshot', wuwa_weights: {}, nte_profile: null, nte_spec: null,
  wuwa_echo_profile: { main: { 1: { attack_ratio: '0.4' }, 3: { attack_ratio: '0.275', spectro_damage: '0.275' }, 4: { attack_ratio: '0.275', crit_rate: '0.5', crit_damage: '0.25' } }, sub: { attack_ratio: '1.1', crit_rate: '2', crit_damage: '1', energy_regen: '0.175' }, max_main: null, max_sub: null } })
const equipment = () => ECHOES.map(([, cost], index) => ({ id: `echo:${index}:${390080 + index}`, source_id: String(390080 + index), kind: 'echo', cost, stats_complete: index === 4 ? null : true, stats: [{ canonical_id: 'crit_rate', observation_id: 'main_props:0', value: '22', unit: 'percent_points', role: 'main' }, { canonical_id: 'attack_flat', observation_id: 'main_props:1', value: '150', unit: 'flat', role: 'main' }] }))
/** The scoring routes of one character. A saved model replaces the default until it is deleted. */
function assessmentRoutes(id, now) {
  let model = null, saves = 0, rows = [], stored = now - HOUR
  const path = 'assessment/wuthering_waves/' + id, row = data => ({ id: `cfg-${id}-${++saves}`, revision: 1, created_at: utc(stored += 1000), data }), score = items => ({ ...fakeAssessment(id, true), value: items?.length ? (30 * items.length).toFixed(2) : null, status: items?.length ? 'scored' : 'unscorable', reason: items?.length ? null : 'NO_EQUIPMENT', ...(model && { origin: 'user_configured', source: 'user_configured', attribution: null, model_version: model.version, grade: null, max_value: null }) })
  return {
    ['GET ' + path]: () => ({ model: model || (id === 9901 || id === 1202 ? { game: 'wuthering_waves', character_id: String(id), version: 'unconfigured', source: 'user_configured', wuwa_weights: {} } : echoModel(id)), configurations: rows }),
    ['GET ' + path + '/equipped']: () => ({ configuration: { game: 'wuthering_waves', character_id: String(id), name: '当前装备', source: 'equipped_snapshot', observed_at: utc(now - 2 * HOUR), items: equipment() }, assessment: model ? score(equipment()) : fakeAssessment(id) }),
    ['PUT ' + path + '/model']: body => { model = body; return row(body) }, ['DELETE ' + path + '/model']: () => { model = null; return { deleted: true } },
    ['POST ' + path + '/configurations']: body => { const saved = row(body); rows = [...rows, saved]; return saved }, ['POST ' + path + '/score']: body => score(body.configuration.items),
    ['POST ' + path + '/compare']: () => ({ a: score(equipment()), b: score(equipment().slice(1)), model_version: (model || echoModel(id)).version, delta: '-30.00', percent_delta: '-20.00', reason: null }),
    ...Object.fromEntries(Array.from({ length: 5 }, (_, index) => ['DELETE ' + path + `/configurations/cfg-${id}-${index + 1}`, () => { rows = rows.filter(saved => saved.id !== `cfg-${id}-${index + 1}`); return { deleted: true } }])),
  }
}

const team = (...ids) => ids.map(role_id => ({ role_id }))
/** A tower record with `lost` floors without stars in the deep zone. */
export function fakeTower(end, lost = 0) {
  const floors = (offset, cut) => [1, 2, 3, 4].map(floor => ({ floor, star: floor > 4 - cut ? 0 : 3, max_star: 3, role_list: floor > 4 - cut ? [] : team(...[[1304, 1505, 1102], [1205, 1204, 1503], [1409, 1408, 1505]][(floor + offset) % 3]) }))
  const area = (area_name, offset, cut) => ({ area_id: offset + 1, area_name, star: 12 - cut * 3, max_star: 12, floor_list: floors(offset, cut) })
  return { is_unlock: true, season_end_at: utc(end), difficulty_list: [
    { difficulty: 1, difficulty_name: '稳定区', tower_area_list: [{ area_name: '稳定区一层', star: 12, max_star: 12, floor_list: [{ floor: 1, star: 3 }, { floor: 2, star: 0, max_star: null }] }] },
    { difficulty: 2, difficulty_name: '实验区', tower_area_list: [{ area_name: '实验区一层', star: 20, max_star: 24, floor_list: [] }] },
    { difficulty: 3, difficulty_name: '深境区', tower_area_list: [area('残响之塔', 0, 0), area('深境之塔', 1, lost), area('回音之塔', 2, 0)] },
  ] }
}

const OFFICIAL = { 5: ['今汐', '长离', '守岸人', '维里奈', '卡卡罗'], 4: ['秧秧', '散华', '莫特斐', '渊武', '丹瑾'], 3: ['暗夜长刃·玄明', '源能迅刀·测贰', '远行者佩枪·洞察'] }
const POOLS = { 1: ['角色精准调谐', 96, [12, 71]], 2: ['武器精准调谐', 41, [30]], 3: ['角色调谐（常驻池）', 60, [22]], 12: ['未知卡池 12', 3, []] }
/** Pulls of several pools, newest first, as the archive keeps them. */
export function fakePulls(now) {
  return Object.entries(POOLS).flatMap(([pool, [, size, gold]]) => Array.from({ length: size }, (_, index) => {
    const rarity = pool === '12' ? null : gold.includes(index) ? '5' : index % 9 === 4 ? '4' : '3', kind = OFFICIAL[rarity] || ['来源没有名称映射的物品']
    return { draw_id: `${pool}-${String(index).padStart(3, '0')}`, pool, name: pool === '2' && rarity === '5' ? '时和岁稔' : kind[index % kind.length], resource_id: String(1000 + index), resource_type: rarity === '3' || (pool === '2' && rarity === '5') ? '武器' : rarity ? '角色' : null, rarity, count: 1, time: plain(now - (3 + index * 0.6 + Number(pool) * 0.2) * DAY) }
  })).sort((a, b) => b.time.localeCompare(a.time))
}
export function fakeArchive(now, { pulls = fakePulls(now), rules = { 1: { hard_pity: 80, version: '示例规则' } }, limit = 50, offset = 0, uid = UID } = {}) {
  const pools = Object.keys(POOLS).filter(pool => pulls.some(row => row.pool === pool)).map(pool => {
    const rows = pulls.filter(row => row.pool === pool), since = rows.findIndex(row => row.rarity === '5'), rule = rules[pool], status = pool === '12' ? 'unknown' : rule && since >= 0 ? 'exact' : 'lower_bound', count = status === 'unknown' ? null : since < 0 ? rows.length : since
    const rarity_distribution = rows.reduce((all, row) => ({ ...all, [row.rarity ?? 'unknown']: (all[row.rarity ?? 'unknown'] || 0) + 1 }), {})
    return { pool, name: POOLS[pool][0], total: rows.length, rarity_distribution, pity: { status, count, hard_pity_remaining: status === 'exact' ? rule.hard_pity - count : null, up_guarantee: 'unknown', rule_basis: rule ? 'user_configured' : null, rule_version: rule?.version ?? null, missing_requirements: status === 'exact' ? [] : ['pool_reset_sharing_rule', 'latest_records_confirmation'] } }
  })
  const events = pool => { const rows = pulls.filter(row => row.pool === pool), gold = rows.flatMap((row, index) => row.rarity === '5' ? [index] : []); return gold.map((index, position) => ({ name: rows[index].name, time: rows[index].time.replace('T', ' '), interval: gold[position + 1] == null ? null : gold[position + 1] - index, up: null })) }
  const months = pool => pulls.filter(row => row.pool === pool).reduce((all, row) => ({ ...all, [row.time.slice(0, 7)]: (all[row.time.slice(0, 7)] || 0) + 1 }), {}), gold = pulls.filter(row => row.rarity === '5')
  const summaries = pulls.length ? [{ summary_id: 's1', source: 'mcgf', pool: '1', name: '今汐', resource_id: '1304', resource_type: '角色', source_time: '2026-05-01 12:00:00', time_basis: 'source_display_time', period_count: 74, kind: 'five_star_summary', diagnostics: ['CONTINUITY_UNVERIFIED'] }, { summary_id: 's2', source: 'xhh', pool: '1', name: '', resource_id: null, resource_type: null, source_time: '1777600000', time_basis: 'source_unix_timestamp', period_count: 12, kind: 'current_count', diagnostics: ['CONTINUITY_UNVERIFIED', 'SERVER_BOUND_BY_CURRENT_ACCOUNT'] }] : []
  return { ...own(uid), schema_version: 2, state: pulls.length ? 'available' : 'need_import', total: pulls.length, items: pulls.slice(offset, offset + limit), gold: gold.slice(offset, offset + limit), gold_total: gold.length, pools, limit, offset,
    coverage: { earliest: pulls.at(-1)?.time ?? null, latest: pulls[0]?.time ?? null, complete: false, imported_at: pulls.length ? utc(now - 5 * HOUR) : null, source: pulls.length ? 'official_query' : null, failed_pools: pulls.length ? ['7'] : [], message: '仅代表已导入来源窗口' },
    aggregates: { total: summaries.length, five_star_total: 1, items: offset ? [] : summaries },
    analytics: pulls.length ? { updated_at: utc(now - 5 * HOUR), timezone: '来源时间', pools: pools.map(pool => ({ id: pool.pool, label: pool.name, source: '官方链接', total: pool.total, coverage: 'lower_bound', note: '只计入已导入的逐抽记录。', pity: pool.pity.count, pity_status: pool.pity.status, remaining: pool.pity.hard_pity_remaining, target_remaining: null, events: events(pool.pool), months: months(pool.pool) })) } : null }
}

const guidePost = { id: '1600000000000000001', title: 'V3.8 示例角色培养攻略一图流', author: '示例作者', version: '3.8', kind: 'article', url: 'https://www.kurobbs.com/forum/post/1600000000000000001' }
function publicRoutes(now) {
  const updates = query => ({ character_id: query.character_id, name: query.name, attribute: query.attribute, checked_at: utc(now - 9 * HOUR), background: { running: false, last_run_at: utc(now - 9 * HOUR) },
    candidates: [{ ...guidePost, published_at: utc(now - 6 * DAY) }, { ...guidePost, id: '1600000000000000002', url: guidePost.url.replace(/1$/, '2'), title: '示例角色实战演示', version: null, kind: 'video', published_at: utc(now - 8 * DAY) }],
    ...(query.character_id === '9901' && { active_guide: { id: '9901', name: query.name, attribute: '', sourceId: guidePost.id, fetchedAt: utc(now - 9 * HOUR), sources: [{ ...guidePost, publishedAt: plain(now - 6 * DAY).replace('T', ' ') }], sections: [['weapons', '时和岁稔＞赫奕流明', 'extracted'], ['teams', '今汐／守岸人／散华', 'extracted'], ['echo_sets', '浮星祛暗五件套', 'partial'], ['echo_stats', '', 'pending'], ['skill_priority', '共鸣回路＞共鸣解放＞常态攻击', 'extracted']].map(([key, text, status]) => ({ key, text, status, sourceId: guidePost.id, locator: status === 'extracted' ? '第 2 张图' : '' })) } }) })
  const tower = () => ({ guides: [{ id: '1600000000000000003', modes: ['tower'], title: '示例：本期深塔阵容推荐', author: '示例作者', publishedAt: beijing(now - 2 * DAY).slice(0, 16).replace('T', ' '), version: '3.8', format: '图文攻略', scope: '逆境深塔本期', summary: '自动收录的示例帖子，用来检查排版。', url: guidePost.url.replace(/1$/, '3'), status: 'unreviewed', periodStart: utc(now - 6 * DAY), periodEnd: utc(now + 8 * DAY), lineupImages: ['https://prod-alicdn-community.kurobbs.com/forum/example-1.png', 'https://prod-alicdn-community.kurobbs.com/forum/example-2.png'] }], checked_at: utc(now - 9 * HOUR), attempted_at: utc(now - 9 * HOUR), error: null })
  return {
    'GET /api/public/wuwa/guides/updates': (_, url) => updates(Object.fromEntries(url.searchParams)), 'POST /api/admin/wuwa/guides/updates': body => ({ ...updates(body), deferred: true }), 'POST /api/admin/wuwa/guides/updates/extract': body => updates(body),
    'GET /api/public/wuwa/guides/tower': tower, 'POST /api/admin/wuwa/guides/tower/check': () => ({ ...tower(), deferred: true }),
    'GET /api/public/wuwa/guides/discovery': () => ({ checked_at: utc(now - 9 * HOUR), new_posts: [{ title: '示例共鸣者资料页', url: 'https://gachage.win/zh/wuwa/characters/example/' }] }),
  }
}

export function fakeWuwa(now) {
  const month = offset => { const date = new Date(now + 8 * HOUR); date.setUTCDate(1); date.setUTCMonth(date.getUTCMonth() - offset); return date.toISOString().slice(0, 7).replace('-', '') }
  const report = (kind, period, factor = 1) => ({ ...own(), kind, period, provenance: { endpoint: 'resource/' + kind, fetched_at: utc(now - 60000) }, data: { total_coin: Math.round(1843200 * factor), total_star: factor === 0 ? null : Math.round(5480 * factor), coin_inc: '-15%', star_inc: factor === 0 ? null : '+12%', copy_writing: '这个周期主要通过活动获得星声。',
    coin_list: [['日常任务', 640000], ['活动', 520000], ['讨伐', 410000], ['探索', 98000], ['商店', 90000], ['邮件', 60000], ['其他', 25200]].map(([type, num]) => ({ type, num: Math.round(num * factor) })), star_list: [{ type: '活动', num: 2400 }, { type: '逆境深塔', num: 800 }, { type: '每日活跃', num: 1800 }, { type: '版本补偿', num: null }],
    item_list: [{ type: '角色经验材料', num: 340, detail: [{ type: '凝素领域', num: 220 }, { type: '活动', num: 120 }] }, { type: '武器经验材料', num: 96, detail: [] }, { type: '唤取道具', num: 12, detail: null }], recommend: { post_title: '示例推荐帖子', content: '来源附带的推荐说明。' } } })
  const seasons = [19, -9, -37, -65, -93, -121].map(days => now + days * DAY), tower = fakeTower(seasons[0], 2)
  const record = (id, kind, subject, at, payload, delta, season = null) => ({ id, subject: String(subject), season, payload, source: kind, source_at: utc(at), observed_at: utc(at), archived_at: utc(at), delta })
  const history = {
    // A season is read several times while it is played. The last one of the oldest season has no stars at all: they are unknown.
    tower: [[0, 0.25, 2], [0, 3, 3], [0, 6, 4], [1, 10, 0], [1, 14, 1], [1, 19, 3], [1, 20, 4], [2, 38, 1], [2, 47, 4], [3, 66, 2], [3, 75, 3], [4, 94, 0], [5, 122, null]].map(([season, days, lost], index, all) => {
      const payload = lost == null ? { is_unlock: true, season_end_at: utc(seasons[season]), difficulty_list: [{ difficulty: 3, difficulty_name: '深境区', tower_area_list: [{ area_name: '残响之塔', star: null, max_star: 12, floor_list: [] }] }] } : fakeTower(seasons[season], lost)
      return record(200 - index, 'tower', '', now - days * DAY, payload, all[index + 1]?.[0] === season ? { difficulty_list: { before: [], after: payload.difficulty_list, delta: null } } : null, utc(seasons[season]))
    }),
    roles: [record(12, 'roles', 1304, now - DAY, { ...roster(ROSTER, UID, now)[0] }, { level: { before: 80, after: 90, delta: 10 }, chain: { before: 1, after: 2, delta: 1 }, 'extra.total_skill_level': { before: 40, after: 46, delta: 6 }, breach: { before: 5, after: 6, delta: 1 } }), record(8, 'roles', 1304, now - 12 * DAY, { ...roster(ROSTER, UID, now)[0], level: 80, chain: 1 }, null), record(7, 'roles', 1102, now - 12 * DAY, roster(ROSTER, UID, now)[7], null)],
    role_detail: [record(11, 'role_detail', 1304, now - DAY, { ...own(), character_id: '1304', data: fakeDetail(ROSTER[0]), provenance: {} }, { 'data.weapon_data.level': { before: 80, after: 90, delta: 10 }, 'data.phantom_data.equip_phantom_list': { before: [{ level: 20, cost: 4 }], after: [{ level: 25, cost: 4 }], delta: null } }), record(5, 'role_detail', 1304, now - 12 * DAY, { ...own(), character_id: '1304', data: fakeDetail(ROSTER[0], 10), provenance: {} }, null)],
  }
  let pulls = fakePulls(now), rules = { 1: { hard_pity: 80, version: '示例规则' } }, previews = 0, waiting = null
  const page = url => ({ limit: Number(url.searchParams.get('limit')) || 50, offset: Number(url.searchParams.get('offset')) || 0 })
  const routes = {
    'GET wuwa/history': (_, url) => { if (url.searchParams.get('weapons_only')) return { ...own(), weapons: { 1304: '时和岁稔' } }; const kind = url.searchParams.get('kind'), { offset } = page(url); return { ...own(), kind, items: offset ? [] : history[kind], total: history[kind].length, limit: 50, offset, archive_started_at: utc(now - 25 * DAY), complete: false, coverage: '仅保存成功观测' } },
    'POST wuwa/history/backfill': () => ({ inserted: 0, complete: false, sources: ['local_snapshot'], message: '仅回补现存同账号快照，未推测旧记录。' }),
    'GET wuwa/gacha': (_, url) => fakeArchive(now, { pulls, rules, ...page(url) }),
    'GET wuwa/gacha/export': () => ({ ...own(), format: 'wuwa-gacha-archive', format_version: 1, list: pulls, export_page: { offset: 0, next_offset: null } }),
    'POST wuwa/gacha/preview': body => { waiting = `preview-${++previews}`; const aggregate = ['mcgf', 'xhh'].includes(body.source), received = body.url ? 32 : body.records?.list?.length ?? 5; return { ...own(), preview_id: waiting, received, new_records: Math.min(4, received), duplicates: Math.max(0, received - 4), failed_pools: body.url ? ['8'] : [], import_kind: aggregate ? 'aggregate' : 'per_draw', diagnostics: aggregate ? ['CONTINUITY_UNVERIFIED'] : [], message: aggregate ? '汇总不会计入逐抽总数或保底' : '仅按本次来源范围导入，确认不代表完整账号历史' } },
    'POST wuwa/gacha/import': body => { if (body.preview_id !== waiting) return 409; waiting = null; pulls = [...Array.from({ length: 4 }, (_, index) => ({ ...pulls[0], draw_id: `new-${previews}-${index}`, rarity: '3', name: '源能迅刀·测贰', resource_type: '武器', time: plain(now - (4 - index) * HOUR) })).reverse(), ...pulls]; return { ...own(), inserted: 4, received: 32, failed_pools: ['8'], complete: false, state: 'partial', import_kind: 'per_draw' } },
    'POST wuwa/gacha/rules': body => { rules = { ...rules, [body.pool]: body }; return body },
    ...Object.fromEntries(ROSTER.map(row => [`GET wuwa/roles/${row[0]}`, () => ({ fetched_at: utc(now - 60000), state: 'ok', stale: false, payload: { ...own(), character_id: String(row[0]), data: fakeDetail(row), provenance: { endpoint: 'getRoleDetail' } } })])),
    ...Object.fromEntries([['week', '4', 0.3], ['month', month(0), 1], ['month', month(1), 0.8], ['version', '3.8', 0]].map(([kind, period, factor]) => [`GET wuwa/resources/${kind}/${period}`, () => ({ payload: report(kind, period, factor), fetched_at: utc(now - 60000) })])),
    ...ROSTER.reduce((all, [id]) => ({ ...all, ...assessmentRoutes(id, now) }), {}),
  }
  const part = (data, extra) => ({ state: 'ok', data, fetched_at: utc(now - 180000), source: 'example', error: null, ...extra })
  return [{
    role: 'wuwa-1', routes, publicRoutes: publicRoutes(now),
    snapshots: {
      account: { nickname: '示例漂泊者', level: 80, extra: { role_id: UID, server_id: SERVER, provenance: { endpoint: 'baseData' }, profile: { creat_time: now - 500 * DAY, level_name: '联觉等级', next_exp: 13400, exp_limit: 26000, world_level: 8, active_days: 486, achievement_count: 512, achievement_star: null, big_count: 41, small_count: 208, role_num: 14, store_energy: 312, store_energy_limit: 480, store_energy_title: '结晶单质',
        box_list: [{ box_name: '朴素奇藏箱', num: 402 }, { box_name: '基准奇藏箱', num: 215 }, { box_name: '精密奇藏箱', num: 88 }, { box_name: '辉光奇藏箱', num: 0 }, null], treasure_box_list: [{ id: 3, name: '潮汐宝箱', num: null }], phantom_box_list: null, future_count: 3 } } },
      progress: [{ name: '活跃度', cur: 100, total: 100, refresh_at: beijing(now + 9 * HOUR) }, { name: '战歌重奏', cur: 1, total: 3, refresh_at: beijing(now + 4 * DAY) }, { name: '先约电台', cur: 42, total: 70, refresh_at: beijing(now + 24 * DAY) }, { name: '逆境深塔·深境区', cur: 30, total: 36, refresh_at: beijing(seasons[0]) }, { name: '冥歌海墟', cur: 22500, total: 24000, refresh_at: beijing(now - HOUR) }, { name: '结晶单质', cur: 312, total: 480, refresh_at: null }, { name: '来源没有给出数值的示例周期玩法', cur: null, total: 30, refresh_at: null }],
      exploration: { detections: { total: 205, by_level: { 轻波级: 96, 巨浪级: 67, 怒涛级: 30, 海啸级: 12 } }, country_groups: [
        ...[['瑝珑', 66.56, [['今州', 100], ['中曲台地', 100], ['荒石高地', 100], ['云陵谷', 98.2], ['虎口山脉', 91.75], ['归墟港市', 100], ['无光之森', 74.3], ['怨鸟泽', 100], ['虎口山脉·矿坑深处的示例长名区域', 62], ['乘霄山', 88], ['北落野', 100], ['玄方城', 41.6], ['玄幽东岳', 27.9], ['方擎西峰', 12.4], ['落渊南丘', 0], ['梦枢天罗', 0]]],
          ['罗伊冰原', 57.66, [['冰原地表', 100], ['星炬学院', 100], ['浮光林', 96.5], ['研究院', 100], ['黯原', 89.1], ['示例冰谷', 100], ['示例雪岭', 81], ['示例冻湖', 72.8], ['示例裂隙', 66], ['示例断崖', 53.2], ['示例前哨', 44], ['示例矿井', 31.7], ['示例车站', 20], ['示例苔原', 9.5], ...['一', '二', '三', '四'].map(name => [`示例冰层${name}`, 0])]],
          ['黎那汐塔', 49.86, [['拉古那', 100], ['悲叹墓岛', 85], ['拂风水畔', 77.7], ['黎乔利群岛', 100], ['阿维纽林神学院', 64], ['护生半岛', 58.1], ['贝奥海域', 40.4], ['里奥利海域', null], ['七丘', 36], ['巨石原', 22.5], ['分界山', 14], ['三王峰', 0], ['隐海试验场', 0], ['巡游天国', 0], ['卡庇托山麓', 0]]],
          ['新联邦', 0, ['水牛岩', '大盐瑚泉', '无法地带', '荒弃平原', '旧伊甸', '潮汐之心', '沙中海渊'].map(name => [name, 0])], ['黑海岸', 100, [['黑海岸群岛', 100]]]].map(([name, progress, areas]) => ({ name, progress, areas: areas.map(([name, progress]) => ({ name, progress })) })),
        { name: '示例新地区', progress: null, areas: [] }] },
      calabash: { level: 21, base_catch: '100%', catch_quality: 5, cur_exp: 21400, max_count: null },
      roles: roster(ROSTER, UID, now),
      combat: { ...own(), provenance: { endpoint: 'combat' }, tower: part(tower),
        hologram: part({ is_unlock: true, challenge_info: { 1: [{ boss_name: '示例首领·角', difficulty: 5, boss_level: 100, pass_time: 142, roles: team(1304, 1505, 1102) }, { boss_name: '示例首领·角', difficulty: 6, boss_level: 110, pass_time: 208, roles: [{ role_name: '今汐', role_level: 90 }, { role_id: 1503 }] }], 2: [{ boss_name: '名字很长的示例首领·梦魇形态', difficulty: 3, boss_level: 80, pass_time: null, roles: null }], 3: [{ difficulty: 1, pass_time: 90 }],
          // The source lists all difficulties of a boss it has no clear for, with a time of 0 and no team.
          ...Object.fromEntries(['云闪之鳞', '无妄者', '燎照之骑', '无归的谬误', '辉萤军势'].map((boss_name, index) => [index + 4, [1, 2, 3, 4, 5, 6].map(difficulty => ({ boss_name, difficulty, boss_level: 40 + difficulty * 10, pass_time: 0 }))])) } }, { state: 'stale', error: '来源请求失败，请稍后重试', fetched_at: utc(now - 26 * HOUR) }),
        slash: part({ is_unlock: true, difficulty_list: [{ difficulty: 0, difficulty_name: '再生海域·湍渊', all_score: 9200, max_score: 12000, challenge_list: [{ challenge_id: 1, challenge_name: '示例海隙第一关', score: 4800, rank: 'S', half_list: [{ half_name: '上半场', score: 2600, role_list: team(1304, 1505, 1102) }, { half_name: '下半场', score: 2200, role_list: team(1205, 1204, 1503) }] }, { challenge_id: 2, challenge_name: '示例海隙第二关', score: 4400, rank: 'SS', half_list: [{ score: 4400, role_list: [] }, { score: null, role_list: null }] }] }, { difficulty: 1, difficulty_name: '禁忌海域', all_score: null, max_score: 6000, challenge_list: [{ challenge_id: 3, challenge_name: '示例海隙第三关', score: null, rank: null, half_list: [] }] }] }) },
      activities: { ...own(), provenance: { endpoint: 'moreActivity' }, sections: {
        phantom: { title: '示例赏令', sort: 1, level: 43, max_level: 70, exp: 5, next_exp: null, end_time: plain(now + 19 * DAY).replace('T', ' ') }, rouge: { title: '千道门扉的异想', sort: 2, rank: 'A', badge: { count: 34, total: 60 }, card_num: 88, card_total_num: 120, items: [{ title: '示例收藏一', unlock: true }, { title: '示例收藏二', unlock: false }], strange_key: { depth: 1 } },
        collect: { title: '示例收集', num: 3, max_num: 4, animal_num: 12, max_animal_num: 12, map_num: null, max_map_num: 9 }, words: { title: '只有说明的示例玩法', description: '这个玩法没有进度数字。', unlock: false } } },
      resources: { ...own(), provenance: { endpoint: 'resource' }, periods: { week: [{ period: '4', title: '示例第四周' }], month: [{ period: month(0), title: null }, { period: month(1), title: null }], version: [{ period: '3.8', title: null }] }, current: { ...report('month', month(0)), state: 'ok', fetched_at: utc(now - 180000) }, error: null },
    },
  }, {
    // A second character that has nearly nothing, and combat data that still names the first one.
    role: 'wuwa-2', publicRoutes: {}, routes: { 'GET wuwa/history': { ...own(OTHER), kind: 'tower', items: [], total: 0, limit: 50, offset: 0, archive_started_at: null }, 'GET wuwa/gacha': fakeArchive(now, { pulls: [], uid: OTHER }) },
    snapshots: { account: { nickname: '示例小号甲', level: 12, extra: { role_id: OTHER, server_id: SERVER } }, stamina: { current: null, maximum: 240, expected_full_at: null }, roles: roster(ROSTER.slice(10, 12), OTHER, now), activities: { ...own(OTHER), sections: {} }, combat: { ...own(), tower: part(fakeTower(now + DAY)), hologram: part(null), slash: part(null) } },
  }]
}

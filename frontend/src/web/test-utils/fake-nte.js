import { beijing } from './fake-cloud.js'
// Invented data for the nte pages, in the shapes the server sends. Character, disk and vehicle names are
// those of the game; the account, the records and every number are made up. See createFakeCloud.
const HOUR = 3600000, DAY = 24 * HOUR
const plain = time => beijing(time).slice(0, 19).replace('T', ' ')
const stat = (id, name, value) => ({ id, name, value })

const SETS = { 灵: '森林萤火之心', 咒: '真红：双生蝶', 光: '失落光芒', 相: '街头拳王', 暗: '迪亚波罗斯', 魂: '恶魔之血：诅咒' }
const PIECES = [['cell2_style1', 'Ⅱ型驱动'], ['cell3_style3', 'Ⅲ型驱动'], ['cell4_style5', 'Ⅳ型驱动'], ['cell4_style9', 'Ⅳ型驱动']]
function suitOf(element, count) {
  const name = SETS[element] || '示例套装', sub = (id, label, value) => stat(id, label, value)
  return {
    id: 'suit-' + element, name, activation_count: 4,
    core: [{ id: 'nature_orange', name, level: 20, main_properties: [stat('CritBase', '暴击率', '30%')], properties: [sub('critdamagebase', '暴击伤害', '20%'), sub('defadd', '防御力', '80'), sub('atkup', '攻击力百分比', '9.6%')] }],
    pie: PIECES.slice(0, count).map(([shape, title], index) => ({ id: `${shape}_1_${index % 2 ? 'purple' : 'orange'}`, name: title, level: index === 3 ? null : 20,
      main_properties: index === 3 ? [] : [stat('atkadd', '攻击力', '63')], properties: index === 3 ? [] : [sub('critbase', '暴击率', '3%'), sub('hpadd', '生命值', '420')] })),
  }
}
const properties = seed => [stat('hp', '生命值', String(14200 + seed * 310)), stat('atk', '攻击力', String(1650 + seed * 47)), stat('def', '防御力', String(820 + seed * 12)), stat('crit', '暴击率', `${(41 + seed * 2.3).toFixed(1)}%`),
  stat('critdamage', '暴击伤害', `${(88 + seed * 4.1).toFixed(1)}%`), stat('charge', '充能效率', '100%'), stat('ring', '环合强度', String(60 + seed * 8)), stat('heal', '治疗加成', '0%'), stat('light', '光属性异能伤害增强', '0%'), stat('general', '通用伤害增强', '10.2%')]
const skills = level => ['普通攻击', '变轨技能', '极轨终结', '援护技'].map((name, index) => ({ id: 's' + index, name, level: level == null ? null : Math.max(1, level - index), items: [] }))
const role = (id, name, quality, element, level, awaken_level, mix_level, disk, pieces, extra = {}) => ({
  id, name, quality, element, level, awaken_level, mix_level, affinity_exp: level == null ? null : level * 65, icon_url: null,
  weapon: disk ? { id: 'fork-' + id, name: disk, quality, level, mix_level: 1, breakthrough_level: 4, properties: [stat('atk', '基础攻击力', '570'), stat('crit', '暴击率', '18%')] } : null,
  properties: properties(Number(id) % 10), skills: skills(level == null ? null : Math.ceil(level / 10)), city_skills: [{ id: 'c1', name: '都市特技', level: 2, items: [] }],
  awaken_effects: ['初见端倪：效果说明', 'Effect2', '一整段没有标题也很长的觉醒效果说明'], suit: pieces == null ? null : suitOf(element, pieces), ...extra,
})
export const fakeRoles = () => [
  role('1076', '真红', 'S', '光', 80, 2, 3, '穿过胭红蜃景', 4), role('1075', '伊洛伊', 'S', '灵', 80, 0, 1, '错误的门', 3), role('1070', '海月', 'S', '魂', 70, 1, 1, '「银河暂留」', 3),
  role('1057', '明音', 'S', '相', 80, 6, 5, '极速之绵', 4), role('1055', '九原', 'A', '灵', 60, 3, 2, '现实避难所', 2), role('1052', '浔', 'S', '光', 60, 0, 1, '行进于时间之外', 1),
  role('1033', '阿德勒', 'A', '咒', 50, 4, 2, '勿忘伞', 2), role('1021', '埃德嘉', 'A', '光', 40, 6, 1, '扭曲之城的呼唤', 0), role('1020', '哈尼娅', 'A', '魂', 70, 5, 4, '引爆全场', 4),
  role('1019', '薄荷', 'A', '灵', 20, 2, 1, '灵感大逃杀', null), role('1010', '娜娜莉', 'S', '灵', 80, 1, 2, '预备备', 4), role('1003', '早雾', 'S', '咒', 80, 3, 2, '好狗狗走四方', 4),
  // Not everything is known: a level the source left out, a character of a new kind, one without an id.
  role('1004', '安魂曲', 'S', '暗', null, null, null, null, null, { properties: [], skills: [], city_skills: [], awaken_effects: [] }),
  role('1998', '名字特别长的示例联动角色·限定演出形态', null, null, 1, 0, 0, '光波眩晕，迷走狂欢', null, { icon_url: 'https://example.invalid/role.png' }),
  { id: '', name: '编号未知的角色', quality: 'A', element: '相', level: 30, awaken_level: 0, mix_level: 0, affinity_exp: null, icon_url: null, weapon: null, properties: [], skills: [], city_skills: [], awaken_effects: [], suit: null },
]

/** The score of the equipped set by the built-in weights; the last drive cannot be scored. */
function assessmentOf(entry) {
  const base = { model_version: 'nte-default-1', weight_version: 'weights-1', source: 'builtin_default', origin: 'builtin_default', unofficial: true, attribution: 'nte_workshop', formula: 'nte-custom-weighting-v1', formula_text: '按词条权重计算。', contributions: [], rounding_adjustment: '0' }
  if (!entry.suit) return { ...base, status: 'unscorable', value: null, max_value: null, grade: null, reason: 'NO_EQUIPMENT', item_results: [], partial: null, partial_known_total: null }
  const part = (id, stats) => stats.map(([key, value, effective]) => ({ item_id: id, contribution_id: key, value, weight: effective ? '1' : '0', unit: 'ratio', current_value: '0.2', effective }))
  const items = [{ ...base, item_id: 'core:0:nature_orange', status: 'scored', value: '116.05', max_value: '150', grade: 'SSS', reason: null, contributions: part('core:0:nature_orange', [['main:critbase', '50', true], ['sub:critdamagebase', '40.05', true], ['sub:defadd', '0', false], ['sub:atkup', '26', true]]) },
    ...entry.suit.pie.map((piece, index) => piece.level == null ? { ...base, item_id: `pie:${index}:${piece.id}`, status: 'unscorable', value: null, max_value: null, grade: null, reason: 'UNKNOWN_SUBSTATS' }
      : { ...base, item_id: `pie:${index}:${piece.id}`, status: 'scored', value: (11.37 + index).toFixed(2), max_value: '20', grade: index ? 'a' : 's', reason: null, contributions: part(`pie:${index}:${piece.id}`, [['sub:critbase', '11.37', true], ['sub:hpadd', '0', false]]) })]
  const whole = items.every(item => item.status === 'scored'), sum = items.reduce((total, item) => total + Number(item.value || 0), 0).toFixed(2)
  return { ...base, status: whole ? 'scored' : 'unscorable', value: whole ? sum : null, max_value: whole ? String(150 + entry.suit.pie.length * 20) : null, grade: whole ? 'ss' : null, reason: whole ? null : 'UNKNOWN_SUBSTATS',
    item_results: items, contributions: whole ? items.flatMap(item => item.contributions) : [], partial: !whole, partial_known_total: whole ? null : sum }
}
function assessmentRoutes(roles, now) {
  const model = id => ({ game: 'nte', character_id: id, version: 'nte-default-1', source: 'builtin_default', attribution: 'nte_workshop', nte_profile: { character_id: id, version: 'weights-1', source: 'builtin_default', substat_weights: { critbase: '1' }, mainstat_weights: { critbase: '1' } },
    nte_spec: { version: 'nte-custom-weighting-v1', quality_factors: { orange: '1' }, eligible_substats: ['critbase'], mainstat_reference_values: [], catalog: [{ canonical_id: 'critbase', label: '暴击率', kinds: ['drive', 'cartridge'], main: true, sub: true, unit: 'ratio' }], aliases: {} } })
  return Object.fromEntries(roles.filter(entry => entry.id).flatMap(entry => {
    const path = 'assessment/nte/' + entry.id, items = entry.suit ? [{ id: 'core:0:nature_orange', source_group: 'core', kind: 'cartridge', stats: [], stats_complete: true }] : []
    return [['GET ' + path, () => ({ model: model(entry.id), configurations: [] })],
      ['GET ' + path + '/equipped', () => ({ configuration: { game: 'nte', character_id: entry.id, name: '当前装备', source: 'user_configured', observed_at: beijing(now - 180000), items }, assessment: assessmentOf(entry) })]]
  }))
}

/** What Tajiduo's community card tells: recent totals and the S pulls, never the pity of now. */
function communityGacha(now) {
  const pull = (item_id, name, pity, days, lucky_type) => ({ item_id, name, pity, obtained_at: days == null ? null : beijing(now - days * DAY), lucky_type })
  return { schema_version: 1, role_id: 'nte-1', nickname: '示例鉴定师', luck_title: '一般过路人', luck_type: 8, total_draws: 412, total_s: 9, pools: [
    { name: '限定棋盘', total_draws: 268, s_count: 5, average: 53.6, guarantee: 90, details: [pull('1076', '真红', 62, 9, 3), pull('1075', '伊洛伊', 48, 40, 2), pull('1057', '明音', 88, 71, 4), pull('1070', '海月', 17, 96, 1), pull('1052', '浔', 53, 120, 0)] },
    { name: '常驻棋盘', total_draws: 64, s_count: 1, average: 41, guarantee: 90, details: [pull('1010', '娜娜莉', 41, 150, 2)] },
    { name: '弧盘研募', total_draws: 80, s_count: 3, average: null, guarantee: null, details: [pull('fork_lunarphase', '穿过胭红蜃景', 35, 8, 2), pull('fork_door', '错误的门', null, null, null), pull('fork_unlisted', 'fork_unlisted', 45, 60, 99)] },
    // The overview sends pools without their records.
    { name: '联动棋盘', total_draws: null, s_count: null, average: null, guarantee: 90 },
  ] }
}

const POOLS = { limited: 'Lottery_LimitedCharacter', standard: 'Lottery_Permanent', arc: 'Arc_MiracleBox', box: 'Gashapon_MysteryBox' }
/** The pull-by-pull ledger the reader imported. It remembers an import and a rule. */
export function fakeLedger(now) {
  const record = (pool, index, name, rank, type, kind = 'dice') => ({ uid: `${pool}-${index}`, pool_group_id: pool, timestamp: plain(now - index * 7 * HOUR), timestamp_group_ordinal: 0, reward_id: name, reward_name: name, reward_type: type, reward_rank: rank, result_type: kind, quantity: 1, roll_result: kind === 'dice' ? index % 6 + 1 : null, source_type: '' })
  const records = Array.from({ length: 130 }, (_, index) => index === 12 ? record(POOLS.limited, index, '真红', 'S', 'character') : index === 60 ? record(POOLS.limited, index, '伊洛伊', 'S', 'character')
    : index % 17 === 3 ? record(POOLS.arc, index, '灵感大逃杀', 'A', 'arc', 'single_pull') : index % 23 === 5 ? record(POOLS.standard, index, '示例材料礼包', 'B', 'item', 'points_gift') : record(POOLS.limited, index, '示例材料', 'B', 'item'))
  const month = time => plain(time).slice(0, 7)
  const pity = extra => ({ status: 'unknown', count: null, basis: 'unconfirmed', as_of: null, latest_record_at: plain(now), hard_pity_remaining: null, rule_basis: null, missing_requirements: [], ...extra })
  const pools = [
    { pool_id: POOLS.arc, total_records: 7, total_pulls: 7, warnings: [], pity: pity({ status: 'lower_bound', count: 7, basis: 'user_confirmed', as_of: plain(now), missing_requirements: ['hard_pity_rule'] }) },
    { pool_id: POOLS.box, total_records: 3, total_pulls: 0, warnings: [], pity: pity({ missing_requirements: ['latest_records_confirmation', 'continuous_records_confirmation', 'rotation_and_reset_rules', 'hard_pity_rule'] }) },
    { pool_id: POOLS.limited, total_records: 115, total_pulls: 115, warnings: [], pity: pity({ status: 'exact', count: 12, basis: 'user_confirmed', as_of: plain(now), hard_pity_remaining: 78, rule_basis: 'user_configured' }) },
    { pool_id: POOLS.standard, total_records: 5, total_pulls: 0, warnings: ['SCREENSHOT_OCR'], pity: pity({ missing_requirements: ['resolve_source_gaps', 'hard_pity_rule'] }) },
  ]
  const series = (id, label, extra) => ({ id, label, source: '逐抽文件', total: 115, coverage: 'lower_bound', note: '仅含已导入的逐抽记录，不含社区汇总。缺少当期 UP 和目标保底依据。', pity: null, pity_status: 'unknown', remaining: null, target_remaining: null, events: [], months: {}, ...extra })
  const analytics = { updated_at: beijing(now - 3 * DAY), timezone: '源文件时间（时区未知）', pools: [
    series(POOLS.limited, '限定角色棋盘', { pity: 12, pity_status: 'exact', remaining: 78, events: [{ name: '真红', time: plain(now - 84 * HOUR), interval: 44, up: null }, { name: '伊洛伊', time: plain(now - 420 * HOUR), interval: null, up: null }], months: { [month(now)]: 70, [month(now - 30 * DAY)]: 45 } }),
    series(POOLS.arc, '弧盘研募', { total: 7, pity: 7, pity_status: 'lower_bound', months: { [month(now)]: 7 } }),
    series(POOLS.box, '神秘盲盒', { total: null, coverage: 'unknown', note: '缺少盲盒轮换和重置规则，仅计明确的单抽。' }), series(POOLS.standard, '常驻棋盘', { total: 0, source: '截图或录屏' }),
  ] }
  return { records, pools, analytics, rules: [{ pool_id: POOLS.limited, s_hard_pity: 90, reset_reward_type: 'character', source_note: '游戏内规则，示例', basis: 'user_configured' }] }
}
function ledgerRoutes(ledger) {
  const of = pool => ledger.records.filter(row => !pool || row.pool_group_id === pool)
  return {
    'GET nte/gacha/summary': () => ({ role_id: 'nte-1', total_records: ledger.records.length, pools: ledger.pools, analytics: ledger.analytics, missing_requirements: [] }),
    'GET nte/gacha/rules': () => ({ rules: ledger.rules }),
    'GET nte/gacha/records': (body, url) => { const rows = of(url.searchParams.get('pool_id')), start = Number(url.searchParams.get('offset')); return { role_id: 'nte-1', total: rows.length, records: rows.slice(start, start + 100) } },
    'GET nte/gacha/export': (body, url) => {
      const rows = of(url.searchParams.get('pool_id')), start = Number(url.searchParams.get('offset') || 0), paged = url.searchParams.has('offset'), part = paged ? rows.slice(start, start + 90) : rows
      return { format: 'game-assistant-nte-gacha', format_version: 1, user_uid: 'nte-1', records: part, ...(paged && { export_page: { offset: start, limit: part.length, total: rows.length, next_offset: start + part.length < rows.length ? start + part.length : null } }) }
    },
    'POST nte/gacha/preview': body => ({ preview_id: 'ticket-1', role_id: 'nte-1', record_count: body.document.records?.length ?? 0, new_records: 2, duplicates: 1, pools: [POOLS.limited], warnings: [], imported_rules: [], identity_confirmation_required: !body.identity_confirmed,
      missing_requirements: [...(body.identity_confirmed ? [] : ['identity_confirmation']), ...(body.latest_confirmed && body.continuity_confirmed ? [] : ['latest_and_continuity_confirmation'])] }),
    'POST nte/gacha/import': body => { ledger.records.unshift({ ...ledger.records[0], uid: 'new-1' }, { ...ledger.records[0], uid: 'new-2' }); return { imported: 2, duplicates: 1, preview_id: body.preview_id } },
    'POST nte/gacha/rules': body => { const { confirmed, ...rule } = body; ledger.rules = [...ledger.rules.filter(row => row.pool_id !== rule.pool_id), { ...rule, basis: 'user_configured' }]; return rule },
  }
}

const PICTURE = id => `https://webstatic.tajiduo.com/bbs/pic/player_0${id}_256.png`
const section = (key, title, items, pages, note = '') => ({ key, title, items, pages, note })
export function fakeGuides(now) {
  const texts = ['优先「好狗狗走四方」，其次「思考喵」。', '示例队伍：残虹、灵可、早雾、伊洛伊。', '辅助采用音速蓝刺猬。', '主词条考虑暴击率。', '极轨终结 = 变轨技能 > 普通攻击 > 援护技。']
  const sections = (pages, filled = texts, note = '') => [['weapons', '弧盘推荐'], ['teams', '配队推荐'], ['sets', '卡带配装'], ['stats', '卡带词条'], ['skills', '技能加点']].map(([key, title], index) => section(key, title, filled[index] ? [filled[index]] : [], pages, index === 3 ? note : ''))
  const post = id => `https://www.tajiduo.com/bbs/index.html#/post?postId=${id}&id=2`
  const guide = (name, element, position, status, source_id, pages, extra = {}) => ({ id: name, name, aliases: [], element, role: position, status, source_id, pages, sections: sections(pages, status === 'reviewed' || extra.partial_reviewed_at ? texts : [], '词条的先后只在示例中成立。'), ...extra })
  return {
    catalog: {
      reviewed_at: beijing(now - 20 * DAY).slice(0, 10),
      sources: [{ id: 1, title: '示例全角色攻略一图流', author: '示例作者', version: '1.5', url: post(1), published_at: beijing(now - 50 * DAY) }, { id: 2, title: '示例角色培养攻略', author: '示例作者', version: '1.6', url: post(2), published_at: beijing(now - 6 * DAY) }],
      guides: [
        guide('早雾', '咒', '辅助', 'reviewed', 1, [1], { newer_source: { id: 2, title: '示例角色培养攻略', url: post(2), published_at: beijing(now - 6 * DAY) } }), guide('真红', '光', '主 C', 'reviewed', 1, [2]),
        guide('娜娜莉', '灵', '主 C', 'reviewed', 1, [1]), guide('伊洛伊', '灵', '辅助', 'original_only', 1, [2], { partial_reviewed_at: beijing(now - 30 * DAY).slice(0, 10), gap_note: '配队图没有整理成文字。' }),
        guide('主角·零', '光', '副 C', 'original_only', 1, [3]), guide('海月', '魂', '主 C', 'original_only', 1, [3]), guide('明音', null, null, 'original_only', 2, [1, 2], { discovered: true }),
      ],
    },
    source: id => ({ id: Number(id), images: [PICTURE('03'), PICTURE('10'), PICTURE('19')], paragraphs: ['这是合成的原帖文字，用来检查排版。', '第二段。'], fetched_at: beijing(now - 5 * HOUR), published_at: beijing(now - 50 * DAY), edited_at: null, stale: false, error: null, summary_changed: false, refresh_deferred: false }),
  }
}

export function fakeNte(now) {
  const roles = fakeRoles(), guides = fakeGuides(now), counted = (id, name, current, total) => ({ id, name, current, total })
  const house = (id, name, owned, resident_ids, furniture) => ({ id, name, owned, resident_ids, furniture: furniture.map(([title, own], index) => ({ id: `${id}-${index}`, name: title, owned: own })) })
  const car = (id, name, owned, speed, models = []) => ({ id, name, owned, base: [{ name: '极速', value: speed }, { name: '车辆耐久', value: '-1' }, { name: '座位', value: '2' }], advanced: [{ name: '加速', value: '62', maximum: '100' }, { name: '操控', value: '0', maximum: '100' }, { name: '制动', value: '40', maximum: null }], models })
  const team = (id, name, description, images) => ({ id, name, description, icon_url: PICTURE(id), image_urls: images })
  const area = (id, name, current, total, details) => ({ ...counted(id, name, current, total), details: details.map((row, index) => counted(`${id}-${index}`, ...row)) })
  const sources = Object.fromEntries([1, 2].flatMap(id => [[`GET /api/public/nte/guides/sources/${id}`, () => guides.source(id)], [`POST /api/admin/nte/guides/sources/${id}/refresh`, () => ({ ...guides.source(id), refresh_deferred: true })]]))
  return [{
    role: 'nte-1',
    snapshots: {
      account: { schema_version: 1, nickname: '示例鉴定师', role_id: '700000001', server_name: '示例服', level: 57, world_level: 6, tycoon_level: 21, active_days: 131, character_count: roles.length, achievement_count: 286, achievement_total: 520, house_count: 3, house_total: 8, vehicle_count: 4, vehicle_total: null },
      stamina: { schema_version: 1, current: 240, maximum: 240, expected_full_at: null, updated_at: beijing(now - 200000), city_current: 86, city_maximum: 100, daily_activity: 100, weekly_remaining: 2 },
      progress: { schema_version: 1, completed: 286, total: 520, gold: 14, silver: 87, bronze: 185, categories: [counted('a', '主线', 60, 60), counted('b', '都市见闻', 88, 120), counted('c', '引力', 61, 53), counted('d', '收藏', null, 90), counted('e', '战斗', 47, 128), counted('f', '名字很长的示例成就分类', 30, 69)] },
      record: { schema_version: 1, cards: [{ game_name: '异环', role_id: '700000001', nickname: '示例鉴定师', level: 57, server_name: '示例服', url: 'https://example.invalid/card' }] },
      roles: { schema_version: 1, entries: roles },
      exploration: { schema_version: 1, areas: [area('1', '新赫兰', 1768, 1500, [['支线', 14, 13], ['宝箱', 212, 240], ['壁画', null, 30]]), area('2', '旧城区', 640, 1200, [['支线', 6, 12], ['宝箱', 80, 160]]), area('3', '港湾', 0, 800, [['宝箱', 0, 90]]), area('4', '还没有公布目标的示例区域', 25, null, [])] },
      gacha: communityGacha(now),
      realestate: { schema_version: 1, owned_count: 3, total: 8, entries: [house('bigword_l_1', '海景公寓', true, ['1003', '1010', '1999'], [['古董椅', true], ['落地灯', true], ['唱片机', false], ['书架', null]]), house('bigword_l_2', '旧城阁楼', true, [], [['单人床', true]]), house('bigword_ll_1', '街角工作室', true, ['1057'], []), house('bigword_ll_3', '山间别墅', false, [], [['壁炉', false]]), house('h5', '状态没有提供的示例房产', null, [], [])] },
      vehicles: { schema_version: 1, owned_count: 4, total: null, show_id: 'vehicle008', show_name: '街道之星', entries: [car('vehicle018', '折角灯双门轿跑「夜航」限定涂装纪念版', true, '212 km/h'), car('vehicle008', '街道之星', true, '146 km/h', [{ id: 'v008_tyre_03', type: 'evmt_tyre' }, { id: 'p1', type: 'paint-red' }]), car('vehicle003', '示例越野车', true, '118 km/h'), car('vehicle015', '红色小踏板', true, '72 km/h'), car('v3', '示例小电驴', false, '45 km/h'), car('vehicle016', '示例超跑', false, '267 km/h'), car('vehicle010', '名字特别长的示例街头机车第二代改装版', false, '198 km/h'), car('vehicle013', '花篮自行车', false, '-1'), { id: 'v4', name: '资料不全的示例载具', owned: null, base: [], advanced: [], models: [] }] },
      teams: { schema_version: 1, entries: [team('03', '早雾配队', '咒属性队伍。早雾提供增益，残虹主要输出。\n这是合成的说明，用来检查换行。', [PICTURE('03'), PICTURE('10')]), team('10', '娜娜莉配队', '灵属性队伍，围绕娜娜莉的普通攻击，九原和灵可在后台补充伤害。', [PICTURE('10')]), team('04', '主角·零配队', '光属性队伍，没有写明其他队员。', [PICTURE('04')]), team('12', '真红配队', '光属性队伍，围绕变轨技能。', [PICTURE('12'), PICTURE('03')]), team('19', '没有图片的示例配队', null, [])] },
    },
    routes: { ...assessmentRoutes(roles, now), ...ledgerRoutes(fakeLedger(now)) },
    publicRoutes: { 'GET /api/public/nte/guides': () => guides.catalog, ...sources },
  }]
}

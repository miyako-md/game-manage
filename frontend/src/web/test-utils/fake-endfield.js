import { beijing } from './fake-cloud.js'

const HOUR = 3600000, DAY = 24 * HOUR
const pair = (current, total) => ({ current, total, remaining: current == null || total == null ? null : Math.max(0, total - current), percent: current == null || !total ? null : Math.round(current / total * 1000) / 10 })
const count = (rows, key) => rows.reduce((sum, row) => row[key] == null ? sum : { ...sum, [row[key]]: (sum[row[key]] || 0) + 1 }, {})

// Names of the game's own characters, for their public pictures and guides, among invented ones. All numbers are invented.
const operator = (id, name, rarity, level, evolve_phase, potential, profession, property) => ({ id, name, rarity, level, evolve_phase, potential, profession: profession && { key: profession, value: profession }, property: property && { key: property, value: property }, avatar_url: null })
const OPERATORS = [
  operator('op-01', '伊冯', 6, 90, 4, 2, '突击', '寒冷'), operator('op-02', '洁尔佩塔', 6, 80, 3, 0, '辅助', '自然'), operator('op-03', '小刻', 6, 72, 3, 1, '辅助', '自然'),
  operator('op-04', '名字特别长的示例干员丙·第二形态', 6, 60, 2, null, '重装', '物理'), operator('op-05', '示例干员甲', 6, 20, 0, 0, '术师', '灼热'),
  operator('op-06', '弧光', 5, 70, 3, 5, '先锋', '电磁'), operator('op-07', '阿列什', 5, 60, 2, 3, '先锋', '寒冷'), operator('op-08', '示例干员乙', 5, null, null, null, '近卫', null),
  operator('op-09', '示例干员丁', 5, 40, 1, 4, null, '电磁'), operator('op-10', '秋栗', 4, 50, 2, 5, '先锋', '灼热'), operator('op-11', '安塔尔', 4, 20, 0, 1, '辅助', '电磁'),
  operator('op-12', '示例干员戊', 4, 1, 0, 0, '近卫', '物理'), operator('op-13', '示例干员己', null, 30, 1, null, '突击', '寒冷'),
]
const KINDS = [['chests', '宝箱'], ['puzzles', '醚质'], ['blackboxes', '协议采录桩'], ['equipment_chests', '装备制造模板'], ['pieces', '维修灵感点']]
const area = (id, name, ...pairs) => ({ id, name, collections: KINDS.map(([key, label], index) => ({ key, label, ...pair(...(pairs[index] || [null, null])) })) })
const settlement = (id, name, level, current, total, officers, available = true) => ({ id, name, level, coupon: pair(current, total), officers: officers.map(index => ({ id: OPERATORS[index].id, name: OPERATORS[index].name })), officers_available: available })
const resident = (index, mood, trust) => ({ id: OPERATORS[index].id, name: OPERATORS[index].name, mood_raw: mood, trust_raw: trust })
const medal = (index, name, category, level, is_plated, obtained_at) => ({ id: `medal-${index}`, name, category, level, is_plated, obtained_at, icon_url: null })

function profile(now) {
  const base = { name: '示例管理员', role_id: '900001', level: 60, world_level: 5, char_count: 14, main_mission: '第三章 · 合成任务', avatar_url: null }
  const stamina = { current: 74, maximum: 200, expected_full_at: beijing(now + 15.1 * HOUR) }
  const task = (id, name, cur, total) => ({ id, name, cur, total, remaining: pair(cur, total).remaining })
  const progress = [task('daily', '每日活跃', 100, 100), task('weekly', '每周任务', 7, 10), task('battle_pass', '通行证', null, 60)]
  const levels = OPERATORS.map(row => row.level).filter(level => level != null)
  const medals = [medal(1, '远行者', '探索', 3, true, beijing(now - 2 * DAY)), medal(2, '四号谷地勘测', '探索', 2, false, beijing(now - 9 * DAY)), medal(3, '初次交锋', '战斗', 1, false, beijing(now - 30 * DAY)), medal(4, '产线搭建者', '建设', 2, true, beijing(now - 41 * DAY)),
    medal(5, '一枚名称特别长用来检查换行的示例奖章', '建设', 1, null, null), medal(6, '未分类的奖章', null, null, null, beijing(now - 80 * DAY)), ...Array.from({ length: 48 }, (_, index) => medal(10 + index, `示例奖章 ${index + 1}`, ['探索', '战斗', '收藏', '社交', '剧情'][index % 5], index % 3 + 1, index % 4 === 0, beijing(now - (90 + index) * DAY)))]
  const rooms = [
    { id: 'room-1', name: '总控中枢', level: 4, operators_available: true, operators: [resident(0, 8200, 1500), resident(1, 4310, 760), resident(7, 12000, null)] },
    { id: 'room-2', name: '制造舱', level: 3, operators_available: true, operators: [resident(5, 0, 120), resident(9, null, 300)] },
    { id: 'room-5', name: '制造舱二号', level: 3, operators_available: true, operators: [resident(2, 1250, 640), resident(6, 9980, 90), resident(10, 5600, 1100), resident(3, 2000, 410), resident(8, 7730, null)] },
    { id: 'room-3', name: '培育舱', level: 2, operators_available: true, operators: [] }, { id: 'room-4', name: '会客室', level: null, operators_available: null, operators: [] },
  ]
  const regions = [
    { id: 'map01', name: '四号谷地', level: 12, money: pair(4200, 6000), settlements_available: true, settlements: [settlement('s1', '难民暂居处', 4, 180, 300, [0, 5]), settlement('s2', '基建前站', 3, 300, 300, []), settlement('s3', '重建指挥部', 2, null, 300, [], false)],
      areas: [area('map01_lv001', '枢纽区', [18, 18], [22, 30], [4, 4], [2, 3], [5, 8]), area('map01_lv002', '谷地通道', [9, 20], [11, 24], [1, 3], [0, 2], [3, 6]), area('map01_lv005', '源石研究园', [6, 25], [4, 28], [0, 5], [null, 3], [2, 9])] },
    { id: 'map02', name: '武陵', level: 5, money: pair(900, null), settlements_available: false, settlements: [], areas: [area('map02_lv001', '景玉谷', [3, 16], [5, 22])] },
  ]
  const report = { schema_version: 1, observed_at: beijing(now - 5 * 60000), fetched_at: beijing(now - 180000),
    overview: { base, stamina: { ...stamina, remaining: 126, percent: 37 }, progress, todos: progress.filter(row => ['daily', 'weekly'].includes(row.id) && row.remaining > 0) },
    training: { available: true, items: OPERATORS, summary: { listed_count: OPERATORS.length, declared_count: 14, known_levels: levels.length, average_level: Math.round(levels.reduce((sum, level) => sum + level, 0) / levels.length * 10) / 10, max_level: Math.max(...levels), rarity_counts: count(OPERATORS, 'rarity'), phase_counts: count(OPERATORS, 'evolve_phase') } },
    regions: { available: true, items: regions, summary: { region_count: regions.length, settlement_count: null } }, honor: { available: true, items: medals, summary: { declared_count: 71, listed_count: medals.length } },
    ship: { available: true, rooms, summary: { room_count: rooms.length, staffed_rooms: null, operator_slots: null } } }
  return { schema_version: 1, base, stamina, progress, operators: OPERATORS, observed_at: report.observed_at, report }
}

function challenges(now) {
  const stage = (difficulty, name, passed) => ({ difficulty, name, passed }), group = (name, stars, ...results) => ({ name, stars, stages: ['普通', '困难', '险境'].map((difficulty, index) => stage(difficulty, `${name}・${difficulty}`, results[index] ?? null)) })
  const season = (index, name, stars, weeks) => ({ id: `season-${index}`, name, start_at: beijing(now - (index * 42 + 20) * DAY), end_at: beijing(now - (index * 42 - 22) * DAY), stars, weeks })
  const report = (kind, records, extra = {}) => ({ schema_version: 1, kind, supported: true, available: true, stale: false, fetched_at: beijing(now - 180000), records, honors: [], summary: { listed_count: records.length, highest: null, challenge_count: null }, ...extra })
  return { schema_version: 1, reports: [
    report('war', [season(0, '示例赛季四', 21, [{ id: 'w1', name: '第一周', stars: 12, groups: [group('前锋', 6, true, true, false), group('侧翼', 6, true, true)] }, { id: 'w2', name: '第二周', stars: 9, groups: [group('防线', 9, true, false, false)] }]), season(1, '示例赛季三', 27, []), season(2, '示例赛季二', 0, []), season(3, '示例赛季一', null, [])],
      { honors: [{ name: '首个满星', stars: 27, first_pass_at: beijing(now - 60 * DAY) }, { name: '合成荣誉', stars: null, first_pass_at: null }] }),
    report('monument', [{ id: 'm1', name: '示例丰碑', start_at: null, end_at: null, groups: [group('石阶', 3, true, true, true), group('塔心', null, true, false)] }], { stale: true, fetched_at: beijing(now - 3 * DAY) }),
    report('crisis', [{ id: 'c3', name: '第三轮', passed: true, result: 900 }, { id: 'c2', name: '第二轮', passed: false, result: 700 }, { id: 'c1', name: '第一轮', passed: null, result: 400 }].map(row => ({ start_at: null, end_at: null, ...row })), { summary: { listed_count: 3, highest: 900, challenge_count: 0 } }),
  ] }
}

function draws(now) {
  const ago = days => now - days * DAY, six = (name, pool_id, pool_name, days, pulls, status = 'exact') => ({ name, pool_id, pool_name, obtained_at: ago(days), pulls, status })
  const pool = (key, label, kind, data) => ({ key, label, kind, free: 0, gifts: 0, unverified_records: 0, unknown_rarity: 0, gaps: 0, pending: false, last_sync_at: beijing(now - 180000), history_limit: 50, history_total: data.six_star, history_truncated: data.six_star > data.history.length, history_available: data.history.length, ...data })
  const banner = (pool_id, name, total, six_star, five_star, newest, oldest) => ({ pool_id, name, total, six_star, five_star, newest_at: ago(newest), oldest_at: ago(oldest) })
  const pools = [
    pool('E_CharacterGachaPoolType_Special', '特许寻访', 'character', { total: 212, six_star: 4, five_star: 26, four_star: 182, free: 10, gaps: 1, since_last_six: { count: 34, status: 'lower_bound' }, newest_at: ago(2), oldest_at: ago(88),
      history: [six('伊冯', 'sp3', '示例寻访・晨星', 9, 62), six('洁尔佩塔', 'sp2', '示例寻访・冬猎', 37, 18), six('示例干员甲', 'sp2', '示例寻访・冬猎', 44, 71, 'lower_bound')], history_total: 4, history_truncated: true,
      banners: [banner('sp3', '示例寻访・晨星', 96, 1, 12, 2, 14), banner('sp2', '示例寻访・冬猎', 89, 3, 11, 36, 60), banner('sp1', '示例寻访・初火', 27, 0, 3, 70, 88)] }),
    pool('E_CharacterGachaPoolType_Standard', '基础寻访', 'character', { total: 60, six_star: 1, five_star: 8, four_star: null, unknown_rarity: 3, since_last_six: { count: 17, status: 'exact' }, newest_at: ago(20), oldest_at: ago(90), history: [six('小刻', 'st', '基础寻访', 52, 43, 'lower_bound')], banners: [banner('st', '基础寻访', 60, 1, 8, 20, 90)] }),
    pool('weapon:w2', '熔铸申领', 'weapon', { total: 40, six_star: 1, five_star: 7, four_star: 32, gifts: 1, since_last_six: { count: 10, status: 'exact' }, newest_at: ago(5), oldest_at: ago(16), history: [six('破碎君王', 'w2', '熔铸申领', 12, 30)] }),
    pool('weapon:w1', '行舟申领', 'weapon', { total: 20, six_star: 0, five_star: 3, four_star: 17, unverified_records: 3, since_last_six: { count: 0, status: 'lower_bound' }, newest_at: ago(48), oldest_at: ago(58), history: [] }),
  ]
  const analysis = (row, coverage, months, events) => ({ id: row.key, label: row.label, source: '终末地官方寻访记录', updated_at: row.last_sync_at, coverage, note: '仅统计账本已收录记录，官方可查窗口有限；缺少当期 UP 和保底规则依据', total: row.total, months, pity: row.since_last_six.count, pity_status: row.since_last_six.status, remaining: null, target_remaining: null, events })
  const month = days => beijing(ago(days)).slice(0, 7), day = days => beijing(ago(days)).slice(0, 19).replace('T', ' ')
  const analytics = { timezone: '北京时间（UTC+8）', updated_at: beijing(now - 180000), pools: pools.map((row, index) => analysis(row, index ? 'exact' : 'lower_bound', { [month(5)]: Math.min(row.total, 20), [month(50)]: Math.max(0, row.total - 20) }, row.history.map(item => ({ name: item.name, time: day((now - item.obtained_at) / DAY), interval: item.status === 'exact' ? item.pulls : null, up: null })))) }
  const report = { schema_version: 1, role_id: 'end-1', total: 332, six_star: 6, five_star: 44, free: 10, gaps: 1, pending: true, known_exact_intervals: 3, average_exact_pulls: 36.7, pools }
  return { schema_version: 1, role_id: 'end-1', total: 332, complete: false, pools, report, analytics, errors: [{ key: 'weapon:w0', label: '示例武库', message: '接口暂时没有响应' }] }
}

function records(now) {
  const names = [['伊冯', 6], ['弧光', 5], ['秋栗', 4], ['安塔尔', 4], ['示例干员乙', 5], ['示例干员戊', 4]]
  const list = Array.from({ length: 272 }, (_, index) => ({ seq_id: String(9000 - index), pool_key: index % 5 ? 'E_CharacterGachaPoolType_Special' : 'E_CharacterGachaPoolType_Standard', kind: 'character', record_kind: 'draw', pool_name: index % 5 ? '示例寻访・晨星' : '基础寻访', name: names[index % 60 ? 1 + index % 5 : 0][0], rarity: names[index % 60 ? 1 + index % 5 : 0][1], is_free: index % 40 === 7, gacha_ts: now - (index + 4) * 7 * HOUR }))
  const weapon = (seq, pool_key, name, rarity, record_kind, extra) => ({ seq_id: String(seq), pool_key, kind: 'weapon', record_kind, pool_name: pool_key === 'weapon:w2' ? '熔铸申领' : '行舟申领', name, rarity, gacha_ts: now - seq * HOUR, ...extra })
  list.push(weapon(300, 'weapon:w2', '破碎君王', 6, 'draw'), weapon(299, 'weapon:w2', '示例赠礼', 6, 'gift_10', { reward_label: '额外奖励' }), weapon(298, 'weapon:w1', '示例旧武器', 6, null))
  return (_, url) => {
    const query = url.searchParams, offset = Number(query.get('offset')), found = list.filter(row => (!query.get('pool_key') || row.pool_key === query.get('pool_key')) && (!query.get('kind') || row.kind === query.get('kind')))
    return { role_id: 'end-1', total: found.length, records: found.slice(offset, offset + Number(query.get('limit'))) }
  }
}

function loadout(row, now) {
  const slot = (key, name, level) => ({ slot: key, name, level, icon_url: null })
  const full = { ...row, char_id: row.id, obtained_at: row.potential == null ? null : beijing(now - 100 * DAY), weapon: { name: row.name === '小刻' ? '甜美交易' : '示例长枪', level: 80, refine_level: 2, breakthrough_level: null, gem: { name: '示例基质', terms: [{ name: '攻击提升', cost: 3 }, { name: '源石技艺', cost: null }] } },
    equipment: [slot('bodyEquip', '拓荒护甲', 70), slot('armEquip', '拓荒手套', 70), slot('firstAccessory', '示例挂件', 50), { name: '旧记录里的装备', level: 10 }], skills: [{ id: 'k1', name: '普通攻击', level: 9 }, { id: 'k2', name: '示例战技', level: 12, mastery: 3 }, { id: 'k3', name: '示例终结技', level: null }],
    tactical_item: { name: '示例信标', rarity: 5, active_effect: '恢复 <@ba.vup>{heal:0%}</> 生命值。', passive_effect: null } }
  const bare = { ...row, weapon: null, equipment: [], skills: [], tactical_item: null }
  return { operator: row.level == null ? bare : full, fetched_at: beijing(now - 60000), stale: row.id === 'op-02', error: row.id === 'op-02' ? '来源暂时没有响应' : null }
}

function attendance(now) {
  const awards = [['嵌晶玉', 80], ['折金票', 2000], ['示例作战记录', 3], ['理智补剂', 1]]
  const calendar = Array.from({ length: 28 }, (_, index) => ({ id: `award-${index}`, day: index + 1, name: awards[index % 4][0], count: awards[index % 4][1], icon_url: null, done: index < 15, available: index === 15 }))
  return { supported: true, status: 'unsigned', calendar, awards: calendar.slice(0, 15), today_award: calendar[15], records: [{ id: 'r1', name: '折金票', count: 2000, signed_at: beijing(now - DAY) }], signed_at: null, updated_at: beijing(now - 60000), fetched_at: beijing(now - 60000), stale: false, error: null }
}

function tools(_, url) {
  const kind = url.searchParams.get('kind'), named = (label, extra) => Array.from({ length: 26 }, (__, index) => ({ id: `${kind}-${index + 1}`, name: `示例${label} ${index + 1}`, rarity: { value: `${index % 3 + 4}★` }, ...extra(index) }))
  const group = rows => Object.fromEntries(rows.map(row => [row.id, row]))
  const payload = { characters: () => ({ chars: named('干员', () => ({ property: { value: '寒冷' }, profession: { value: '突击' }, weaponType: { value: '长枪' }, skills: [{ id: 'k', name: '示例技能', desc: '造成一次伤害。' }] })) }), weapons: () => ({ weapons: named('武器', () => ({ type: { value: '长枪' }, description: '一把示例武器。', function: '提升攻击', skills: [{ value: '强攻' }] })) }),
    equipment: () => ({ equips: named('装备', () => ({ type: { value: '护甲' }, level: { value: '70' }, function: '提升防御', properties: ['防御', '力量'] })) }), tactical: () => ({ tacticalItems: named('战术物品', () => ({ activeEffect: '恢复生命值。', passiveEffect: '' })) }),
    materials: () => { const rows = named('材料', index => ({ exp: index * 100 })); return { materials: group(rows), charExpMaterials: group(rows.slice(0, 5)), weaponExpMaterials: group([{ id: 'materials-99', name: '示例武器经验', rarity: { value: '4★' }, exp: 500, startLevel: 1, maxLevel: null }]) } } }[kind]
  return payload ? { supported: true, payload: payload(), fetched_at: null, stale: false, error: null } : { supported: false }
}

/** The notebook of share codes: it can be read, added to, changed and cleared. */
function blueprints(now) {
  const row = (id, name, code, notes, days) => ({ id, name, code, notes, created_at: beijing(now - days * DAY), updated_at: beijing(now - days * DAY) })
  let items = [row('b1', '紧凑产线', 'EFO01-EXAMPLE-0001', '占地 12×9，先通电再摆放。', 1), row('b2', '一条名称特别长、用来检查换行的示例蓝图', 'EFO01-' + 'EXAMPLE'.repeat(20), '', 12), row('b3', '药剂装配，自动补料', 'EFO01-EXAMPLE-0003', '建议二级供电。', 30)], next = 4
  const routes = {
    'GET endfield/blueprints': () => ({ items }), 'GET endfield/blueprints/export': () => ({ format: 'game-assistant-endfield-blueprints', version: 1, items }),
    'POST endfield/blueprints': body => { const item = row(`b${next++}`, body.name, body.code, body.notes, 0); items = [item, ...items]; add(item.id); return item },
  }
  function add(id) {
    routes[`PUT endfield/blueprints/${id}`] = body => { items = items.map(item => item.id === id ? { ...item, ...body, updated_at: beijing(now) } : item); return items.find(item => item.id === id) }
    routes[`DELETE endfield/blueprints/${id}`] = () => { items = items.filter(item => item.id !== id); return { deleted: true } }
  }
  items.forEach(item => add(item.id))
  return routes
}

function publicRoutes(now) {
  const maps = [{ id: 'map01', name: '四号谷地', levels: [{ id: 'lv1', name: '枢纽区' }, { id: 'lv2', name: '谷地通道' }] }, { id: 'map02', name: '武陵', levels: [{ id: 'lv9', name: '景玉谷' }] }]
  const categories = [{ id: 'chest', name: '储物箱', main_id: 'm', main_name: '收集' }, { id: 'ore', name: '矿点', main_id: 'm', main_name: '收集' }]
  const marks = Array.from({ length: 130 }, (_, index) => ({ id: `mark${index + 1}`, name: index % 2 ? '蓝铁矿点' : '普通储物箱', type_id: index % 2 ? 'ore' : 'chest', level_id: 'lv1', description: index % 2 ? '可以持续开采。' : '', x: index * 3, y: index % 7, z: index ? index * -2 : null, url: 'https://game.skland.com/map/endfield' }))
  const wiki = { url: 'https://wiki.skland.com/endfield', description: '从森空岛百科首页查找', status: 'unavailable' }
  const site = () => ({ news: { items: [{ id: 'site-1', title: '官网示例公告', summary: '官网公告的摘要。', body: '这是合成的正文。', category: 'notices', url: 'https://example.invalid/endfield/1', published_at: beijing(now - 30 * HOUR), source: 'official', source_name: '终末地官网', content_status: 'full', images: [] }], fetched_at: beijing(now - HOUR), stale: false, error: null },
    tools: [{ id: 'map', name: '官方互动地图', description: '查看地区、资源与探索点位', url: 'https://game.skland.com/map/endfield' }, { ...wiki, id: 'wiki_operators', name: '干员资料' }, { ...wiki, id: 'wiki_weapons', name: '武器资料' }, { ...wiki, id: 'team_guides', name: '配队与养成', description: '进入森空岛官方工具页', url: 'https://game.skland.com/endfield' }] })
  return {
    'GET /api/public/endfield/public': site, 'POST /api/admin/endfield/public/refresh': site,
    'GET /api/public/endfield/guides': { checked_at: beijing(now - 6 * HOUR), new_posts: [{ title: '示例干员养成心得', url: 'https://example.invalid/post/1', published_at: beijing(now - 2 * DAY) }] },
    'GET /api/public/endfield/map': (_, url) => {
      const get = key => url.searchParams.get(key) || '', offset = Number(get('offset')), limit = Number(get('limit')) || 100, found = get('map_id') ? marks.filter(mark => (!get('type_id') || mark.type_id === get('type_id')) && (!get('q') || mark.name.includes(get('q')))) : []
      return { maps, categories, marks: found.slice(offset, offset + limit), total: found.length, offset, limit, level_id: get('level_id'), fetched_at: beijing(now - HOUR), stale: false, error: null }
    },
    ...Object.fromEntries(marks.map(mark => [`GET /api/public/endfield/map/marks/${mark.id}`, { info: { id: mark.id, typeSub: { name: mark.name }, pos: { x: mark.x, y: mark.y, z: mark.z }, desc: '在山坡北侧，需要先打开机关。', link: 'https://example.invalid/guide', linkText: '查看官方说明' }, fetched_at: beijing(now), stale: false, error: null }])),
  }
}

/**
 * Invented data for the endfield pages, in the shapes the server sends. See createFakeCloud.
 * Two sources stay apart, as in the real accounts: 'end-1' (Hypergryph) holds the draws, 'sk-1' (Skland) the profile.
 */
export function fakeEndfield(now) {
  // One object, because saving a blueprint adds the routes that change it.
  const profileRoutes = Object.assign(blueprints(now), { 'GET endfield/skland/attendance': () => attendance(now), 'GET endfield/skland/tools': tools }, Object.fromEntries(OPERATORS.map(row => [`GET endfield/skland/operators/${row.id}`, () => loadout(row, now)])))
  const list = records(now), all = new URL('http://fake/?offset=0&limit=999')
  return [
    { role: 'end-1', snapshots: { gacha: draws(now) }, routes: { 'GET endfield/gacha/records': list, 'GET endfield/gacha/export': () => ({ format: 'game-assistant-endfield-gacha', format_version: 1, role_id: 'end-1', records: list(null, all).records }) } },
    { role: 'sk-1', snapshots: { account: profile(now), combat: challenges(now) }, routes: profileRoutes, publicRoutes: publicRoutes(now) },
  ]
}

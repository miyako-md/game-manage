import { computed, onScopeDispose, ref, watch } from 'vue'
import { getAccountScope, isCloudMode, requestJson, subscribeSessionInvalidation } from '../../http-client.js'
import { attributionLabel, isDefaultScore } from '../../assessment-display.js'

// The logic behind RoleAssessment.vue, for both games. Weights and equipment live as the JSON the
// server takes, so the form, the JSON fields and what is sent can never differ.

export const STAT_NAMES = {
  attack_flat: '攻击', attack_ratio: '攻击百分比', health_flat: '生命', health_ratio: '生命百分比', defense_flat: '防御', defense_ratio: '防御百分比',
  crit_rate: '暴击率', crit_damage: '暴击伤害', energy_regen: '共鸣效率', basic_damage: '普攻伤害加成', heavy_damage: '重击伤害加成',
  skill_damage: '共鸣技能伤害加成', liberation_damage: '共鸣解放伤害加成', aero_damage: '气动伤害加成', glacio_damage: '冷凝伤害加成',
  fusion_damage: '热熔伤害加成', electro_damage: '导电伤害加成', spectro_damage: '衍射伤害加成', havoc_damage: '湮灭伤害加成', healing_bonus: '治疗效果加成',
}
export const UNIT_NAMES = { flat: '平值', ratio: '比例', percent_points: '百分数' }
export const KIND_NAMES = { drive: '驱动', cartridge: '卡带', echo: '声骸' }
export const SOURCE_NAMES = { user_configured: '你的配置', builtin_default: '内置默认，非官方' }
const REASONS = {
  UNKNOWN_COST: '声骸 COST 没有提供或无法识别', NO_MODEL: '请先配置评分模型', NO_WEIGHTS: '请先填写偏好权重', NO_EQUIPMENT: '没有可以评分的装备',
  UNKNOWN_STAT_COMPLETENESS: '还没有核对完整词条列表', NO_POSITIVE_ELIGIBLE_WEIGHTS: '请给有效副词条填写大于 0 的权重', MISSING_EXPLICIT_NTE_INPUT: '请补充装备类型、品质、面积和完整词条',
  UNKNOWN_QUALITY: '装备品质没有提供，或没有配置这种品质的因子', UNKNOWN_AREA: '驱动面积没有提供或无效', UNKNOWN_SUBSTATS: '副词条列表是否完整还没有确认',
  UNKNOWN_STAT: '有词条无法识别或没有数值', UNKNOWN_VALUE: '有词条没有数值', INVALID_VALUE: '词条数值的格式无效', UNIT_MISMATCH: '词条单位与模型不一致', UNKNOWN_UNIT: '词条没有单位',
  UNKNOWN_STAT_ROLE: '还没有说明词条是主词条还是副词条', INELIGIBLE_SUBSTAT: '有词条不适用于这种装备', UNKNOWN_MAINSTAT: '卡带主词条没有提供或没有声明', UNKNOWN_MAIN_VALUE: '主词条没有数值',
  UNKNOWN_MAIN_REFERENCE: '还没有收录这个主词条的满级参考值', REFERENCE_CONTEXT_MISMATCH: '主词条与参考值的适用范围不一致', CONFLICTING_OBSERVATION: '同一条记录出现了不同的词条值',
  AMBIGUOUS_DUPLICATE_STAT: '主副词条重复或不明确', AMBIGUOUS_DUPLICATE_SUBSTAT: '副词条重复或不明确', DUPLICATE_ITEM: '装备标识重复', BOTH_CONFIGURATIONS_REQUIRE_SCORE: '两套配置都能评分后才有差值',
  ZERO_BASELINE: 'A 的分数为零，无法计算百分比', NO_STAT_VALUES: '没有可以核实的词条值', ZERO_MAXIMUM: '这个 COST 的理论满分为零，请检查权重',
}
export const reasonText = code => code ? REASONS[code] || '资料不足或不一致，请核对输入' : ''
export const statusText = value => ({ scored: '已评分', unconfigured: '未配置', unscorable: '无法评分' })[value] || '未配置'
/** No saved model and no default weights for this character: the server answers with an empty placeholder. */
export const lacksDefault = (game, score) => game === 'wuthering_waves' && score?.status === 'unconfigured' && score.model_version === 'unconfigured'
/** Whose weights these are, in words. A built-in default is always called unofficial and names its source. */
export function weightSource(score) {
  if (!score) return ''
  return isDefaultScore(score) ? ['默认权重，非官方', attributionLabel(score)].filter(Boolean).join('。') : (score.origin || score.source) === 'user_configured' && score.status !== 'unconfigured' ? '按你的权重' : ''
}
export const isDecimal = value => value === '' || value == null || /^\d+(\.\d+)?$/.test(String(value))

const json = value => JSON.stringify(value, null, 2)
const plain = value => !!value && typeof value === 'object' && !Array.isArray(value)
function parseJson(raw) { try { return JSON.parse(raw) } catch { throw new Error('JSON 格式无效，请检查后再试。') } }

/** One line per stat of a scored item: its name, where it sits, its value and what it added. */
export function contributionRows(rows, { formula, names = {} } = {}) {
  return (rows || []).map(row => {
    const [, role = '', id = ''] = /^(?:(main|sub):)?(.*)$/.exec(String(row.contribution_id ?? '')) || []
    const part = role || /^(main|sub)_props/.exec(String(row.observation_id ?? ''))?.[1] || ''
    const value = row.current_value == null ? '只计有无' : formula === 'wuwa-echo-default-v1' && row.unit === 'ratio' ? `${row.current_value}%` : String(row.current_value)
    return { name: names[id] || STAT_NAMES[id] || id, role: { main: '主词条', sub: '副词条' }[part] || '', value,
      factors: [`权重 ${row.weight ?? '—'}`, row.factor != null && `因子 ${row.factor}`, row.reference_value != null && `参考值 ${row.reference_value}`].filter(Boolean).join('，'), points: row.value }
  })
}
/** The items of a score with their stats; older answers list the stats only once for the whole set. */
export function scoredItems(score, names) {
  const all = score?.contributions || [], items = score?.item_results || []
  if (!items.length) return all.length ? [{ id: 'all', name: '全部词条', status: score.status, rows: contributionRows(all, { formula: score.formula, names }) }] : []
  return items.map((item, index) => ({ ...item, id: item.item_id, name: `装备 ${index + 1}`,
    rows: contributionRows(item.contributions?.length ? item.contributions : all.filter(row => row.item_id === item.item_id), { formula: score.formula, names }) }))
}

/**
 * State and actions of the tool. props: game, characterId, scopeKey, autoLoad.
 * generation: the character, game or session on screen. revision: the weights and equipment typed in.
 * An answer lands only while what it answers is still current.
 */
export function useAssessment(props, emit) {
  const opened = ref(false), busy = ref(false), error = ref(''), modelJson = ref(''), readModel = ref(''), itemsJson = ref('[]'), name = ref('配置 A'), observedAt = ref(null)
  const saved = ref([]), a = ref(''), b = ref(''), result = ref(null), comparison = ref(null), userModel = ref(false)
  // The equipped score has its own loading state, so it never holds back the editor.
  const equipped = ref(null), loading = ref(false), loadError = ref('')
  let generation = 0, revision = 0, loads = 0
  const superseded = new DOMException('输入已变化', 'AbortError')

  function base() {
    const scope = getAccountScope(), path = `assessment/${props.game}/${encodeURIComponent(props.characterId)}`
    if (!isCloudMode()) return '/api/' + path
    if (!scope?.account_id || !scope.role_id) throw new Error('请先选择已授权的角色。')
    return `/api/accounts/${encodeURIComponent(scope.account_id)}/roles/${encodeURIComponent(scope.role_id)}/${path}`
  }
  const template = () => ({ game: props.game, character_id: props.characterId, version: 'personal-v1', source: 'user_configured', ...(props.game === 'nte' ? {
    nte_profile: { character_id: props.characterId, version: 'weights-v1', source: 'user_configured', substat_weights: {}, mainstat_weights: {} },
    nte_spec: { version: 'nte-custom-weighting-v1', quality_factors: {}, eligible_substats: [], mainstat_reference_values: [], catalog: [], aliases: {} },
  } : { wuwa_weights: {} }) })

  function edited() { revision++; result.value = null; comparison.value = null }
  function clear() {
    generation++; edited()
    opened.value = false; saved.value = []; a.value = b.value = ''; itemsJson.value = '[]'; observedAt.value = null; modelJson.value = readModel.value = ''; name.value = '配置 A'
    error.value = ''; busy.value = false; equipped.value = null; loading.value = false; loadError.value = ''; userModel.value = false
  }
  async function loadEquipped() {
    if (!props.autoLoad || !props.characterId) return
    const version = generation, mine = ++loads, current = () => version === generation && mine === loads
    loading.value = true; loadError.value = ''
    try { const data = await requestJson(base() + '/equipped'); if (current()) equipped.value = data?.assessment || null }
    catch (failure) { if (current()) loadError.value = failure?.message || '评分读取失败，请稍后重试。' }
    finally { if (current()) loading.value = false }
  }
  watch(() => [props.game, props.characterId, props.scopeKey, props.autoLoad], () => { clear(); loadEquipped() }, { flush: 'sync' })
  watch(equipped, value => emit('assessment', value))
  watch(() => ({ loading: loading.value, error: loadError.value, opened: opened.value }), value => emit('state', value))
  // A comparison names no configuration, so it belongs to the pair it was computed for.
  watch([a, b], () => { comparison.value = null }, { flush: 'sync' })
  onScopeDispose(subscribeSessionInvalidation(clear))
  onScopeDispose(() => { generation++ })
  loadEquipped()

  async function run(action) {
    if (busy.value) return
    const version = generation
    busy.value = true; error.value = ''
    try { await action() }
    catch (failure) { if (failure !== superseded && version === generation) error.value = failure?.message || '操作失败，请重试。' }
    finally { if (version === generation) busy.value = false }
  }
  async function call(path, options, fromInput) {
    const version = generation, input = revision, data = await requestJson(base() + path, options)
    if (version !== generation || (fromInput && input !== revision)) throw superseded
    return data
  }
  /** The built-in default serves as the template of a personal model; saving it makes it the user's own. */
  async function read({ keepDraft = false } = {}) {
    const { model, configurations } = await call(''), draft = keepDraft && modelChanged.value ? modelJson.value : null
    userModel.value = model.source === 'user_configured' && model.version !== 'unconfigured'
    readModel.value = modelJson.value = json(model.version === 'unconfigured' ? template() : { ...model, source: 'user_configured', attribution: null })
    if (draft != null) modelJson.value = draft
    saved.value = configurations
    a.value ||= configurations[0]?.id || ''; b.value ||= configurations[1]?.id || ''
  }
  const configuration = () => ({ game: props.game, character_id: props.characterId, name: name.value, source: 'user_configured', observed_at: observedAt.value, items: parseJson(itemsJson.value) })
  async function open() { opened.value = true; await run(read) }
  function close() { opened.value = false; error.value = '' }
  const useEquipped = () => run(async () => {
    const data = await call('/equipped')
    edited()
    itemsJson.value = json(data.configuration.items); observedAt.value = data.configuration.observed_at || null; name.value = '当前装备副本'; result.value = data.assessment
  })
  const saveModel = () => run(async () => { await call('/model', { method: 'PUT', body: parseJson(modelJson.value) }); result.value = null; comparison.value = null; await read(); loadEquipped() })
  /** Deletes the personal model: the default is back, so the editor closes and the equipped score is read again. */
  const restoreDefault = () => run(async () => { await call('/model', { method: 'DELETE' }); edited(); userModel.value = false; opened.value = false; loadEquipped() })
  const saveConfig = () => run(async () => { const data = await call('/configurations', { method: 'POST', body: configuration() }); await read({ keepDraft: true }); b.value = data.id })
  const score = () => run(async () => { result.value = await call('/score', { method: 'POST', body: { configuration: configuration() } }, true) })
  const compare = () => run(async () => { comparison.value = await call('/compare', { method: 'POST', body: { a: a.value, b: b.value } }, true) })
  const removeConfig = id => run(async () => { await call('/configurations/' + encodeURIComponent(id), { method: 'DELETE' }); a.value = b.value = ''; comparison.value = null; await read({ keepDraft: true }) })
  function loadConfig(row) { name.value = row.data.name; itemsJson.value = json(row.data.items); observedAt.value = row.data.observed_at || null; edited() }

  // --- The form. It reads the JSON and writes changes back into it. ---------------------------------
  const model = computed(() => {
    let value
    try { value = JSON.parse(modelJson.value) } catch { /* the JSON field holds an unfinished edit */ }
    if (!plain(value)) return template()
    return props.game === 'nte' ? { ...value, nte_profile: value.nte_profile || template().nte_profile, nte_spec: value.nte_spec || template().nte_spec } : value
  })
  const items = computed(() => { try { const value = JSON.parse(itemsJson.value); return Array.isArray(value) ? value.filter(plain) : [] } catch { return [] } })
  const modelChanged = computed(() => modelJson.value !== readModel.value)
  function changeModel(apply) { const value = structuredClone(model.value); apply(value); modelJson.value = json(value); edited() }
  function changeItems(apply) { const value = structuredClone(items.value); apply(value); itemsJson.value = json(value); edited() }
  function setModelJson(text) { modelJson.value = text; edited() }
  function setItemsJson(text) { itemsJson.value = text; edited() }

  const catalog = computed(() => model.value.nte_spec?.catalog || [])
  const statNames = computed(() => props.game === 'nte' ? Object.fromEntries(catalog.value.map(row => [row.canonical_id, row.label])) : STAT_NAMES)
  const statOptions = computed(() => Object.entries(statNames.value).map(([value, label]) => ({ value, label })))
  /** A stat the source uses but the catalogue lacks stays selected and says so. */
  const optionsFor = stat => [...(stat.canonical_id && !statNames.value[stat.canonical_id] ? [{ value: stat.canonical_id, label: `${stat.canonical_id}（来源词条，还没有声明）` }] : []), ...statOptions.value]
  /** The weights the default gives an echo: main stats depend on its COST. Its formula excludes simple weights. */
  const echoWeights = computed(() => {
    const profile = props.game === 'wuthering_waves' && model.value.wuwa_echo_profile
    if (!profile) return null
    const ids = Object.keys(STAT_NAMES).filter(id => [profile.sub, ...Object.values(profile.main || {})].some(row => row?.[id] != null))
    return ids.map(id => ({ id, name: STAT_NAMES[id], sub: profile.sub?.[id] ?? null, main: ['4', '3', '1'].map(cost => profile.main?.[cost]?.[id] ?? null) }))
  })
  const useOwnWeights = () => changeModel(value => { delete value.wuwa_echo_profile; value.version = 'personal-v1'; value.wuwa_weights = {} })
  const weights = computed(() => props.game === 'nte' ? catalog.value : Object.keys(model.value.wuwa_weights || {}).map(id => ({ canonical_id: id, label: STAT_NAMES[id] || id })))
  const weightOf = (id, role = 'substat') => (props.game === 'nte' ? model.value.nte_profile?.[role + '_weights'] : model.value.wuwa_weights)?.[id] ?? ''
  function setWeight(id, value, role = 'substat') {
    changeModel(next => {
      const target = props.game === 'nte' ? next.nte_profile[role + '_weights'] : next.wuwa_weights
      if (value === '') delete target[id]; else target[id] = String(value)
    })
  }
  function addWeight(id) {
    if (!id) return
    changeModel(next => {
      if (props.game !== 'nte') { next.wuwa_weights ||= {}; next.wuwa_weights[id] ??= ''; return }
      if (next.nte_spec.catalog.some(row => row.canonical_id === id)) return
      next.nte_spec.catalog.push({ canonical_id: id, label: id, kinds: ['drive', 'cartridge'], main: false, sub: true, unit: 'flat' })
      next.nte_spec.eligible_substats.push(id)
    })
  }
  function removeWeight(id) {
    changeModel(next => {
      if (props.game !== 'nte') { delete next.wuwa_weights[id]; return }
      next.nte_spec.catalog = next.nte_spec.catalog.filter(row => row.canonical_id !== id)
      next.nte_spec.eligible_substats = next.nte_spec.eligible_substats.filter(row => row !== id)
      delete next.nte_profile.substat_weights[id]; delete next.nte_profile.mainstat_weights[id]
    })
  }
  function setCatalog(id, key, value) {
    changeModel(next => {
      next.nte_spec.catalog.find(row => row.canonical_id === id)[key] = value
      if (key === 'sub') next.nte_spec.eligible_substats = next.nte_spec.catalog.filter(row => row.sub).map(row => row.canonical_id)
    })
  }
  const setVersion = value => changeModel(next => { next.version = value })
  const qualities = computed(() => Object.entries(model.value.nte_spec?.quality_factors || {}))
  const setQuality = (key, value) => changeModel(next => { next.nte_spec.quality_factors[key] = String(value) })
  const removeQuality = key => changeModel(next => { delete next.nte_spec.quality_factors[key] })
  const references = computed(() => model.value.nte_spec?.mainstat_reference_values || [])
  // The server refuses an empty scope, so an empty one is left out.
  const setScope = (context, value) => { if (value) context.scope = value; else delete context.scope }
  const addReference = () => changeModel(next => next.nte_spec.mainstat_reference_values.push({ canonical_id: '', value: '', unit: 'flat', context: { kind: 'cartridge' } }))
  const setReference = (index, key, value) => changeModel(next => { const row = next.nte_spec.mainstat_reference_values[index]; if (key === 'scope') setScope(row.context, value); else row[key] = String(value) })
  const removeReference = index => changeModel(next => next.nte_spec.mainstat_reference_values.splice(index, 1))

  const manual = () => 'manual:' + crypto.randomUUID()
  const statsOf = item => (props.game === 'nte' ? item.nte?.substats || item.stats : item.stats) || []
  const editable = item => props.game === 'nte' && item.nte ? item.nte.substats ||= [] : item.stats ||= []
  /** Adds an empty item and returns its id. */
  function addItem() { const id = manual(); changeItems(next => next.push({ id, kind: props.game === 'nte' ? null : 'echo', stats: [], stats_complete: null })); return id }
  const removeItem = index => changeItems(next => next.splice(index, 1))
  function setItem(index, key, value) {
    changeItems(next => {
      const item = next[index]
      if (props.game !== 'nte') { item[key] = value; return }
      if (key !== 'kind') { if (item.nte) item.nte[key] = value; return }
      item.kind = value || null
      item.nte = !value ? null : { kind: value, quality: null, area: null, substats_complete: null,
        substats: (item.nte?.substats || item.stats || []).map(stat => ({ canonical_id: stat.canonical_id, observation_id: stat.observation_id || manual(), value: stat.value, unit: stat.unit, context: stat.context || {} })) }
    })
  }
  const addStat = index => changeItems(next => editable(next[index]).push({ canonical_id: null, observation_id: manual(), value: null, unit: null, ...(props.game === 'nte' ? {} : { role: 'sub' }) }))
  const setStat = (index, row, key, value) => changeItems(next => { editable(next[index])[row][key] = value === '' || value == null ? null : String(value) })
  const removeStat = (index, row) => changeItems(next => editable(next[index]).splice(row, 1))
  function setMain(index, key, value) {
    changeItems(next => {
      const { nte } = next[index]
      if (!nte) return
      nte.mainstat ||= { canonical_id: null, value: null, unit: null, context: { kind: 'cartridge' } }
      if (key === 'scope') setScope(nte.mainstat.context ||= { kind: 'cartridge' }, value); else nte.mainstat[key] = value === '' || value == null ? null : String(value)
    })
  }

  return {
    opened, busy, error, equipped, loading, loadError, open, close, loadEquipped,
    model, modelJson, modelChanged, userModel, setModelJson, setVersion, saveModel, restoreDefault, echoWeights, useOwnWeights,
    weights, weightOf, setWeight, addWeight, removeWeight, setCatalog, qualities, setQuality, removeQuality, references, addReference, setReference, removeReference,
    items, itemsJson, setItemsJson, name, observedAt, useEquipped, addItem, removeItem, setItem, statsOf, addStat, setStat, removeStat, setMain, statNames, statOptions, optionsFor,
    saved, a, b, saveConfig, loadConfig, removeConfig, result, score, comparison, compare,
  }
}

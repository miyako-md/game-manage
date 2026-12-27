// These are typographic spans only. Unknown copy stays intact, and every
// score, grade and prerequisite is supplied by the server for this reading.
const headline = /^(声骸品质|空幕词条潜力(?:小计)?|当前练度|角色和武器|角色和弧盘|角色|武器|弧盘|已知小计|声骸已评 \d 件，小计) (\d{1,3}\.\d{2})( \/ \d{1,3}| 分)?(?:（(D|C|B|A|S|SS|SSS|ACE)）)?(.*)$/
const item = /^(第 \d+ 件.*?) (\d{1,3}\.\d{2})( \/ \d{1,3})（(D|C|B|A|S|SS|SSS|ACE)）(.*)$/
const tag = /^(优先|可选|技能|高权重|低权重) · (.*)$/

export function progressLine(h, text, key, element = 'p') {
  const piece = item.exec(text)
  const score = piece || headline.exec(text)
  if (score) {
    const [, label, value, limit, grade, rest] = score
    const number = [h('strong', { class: 'rp-value' }, value), limit || '']
    if (grade) number.push(h('b', { class: 'rp-grade', 'data-grade': grade, 'aria-label': '评级 ' + grade }, '（' + grade + '）'))
    const children = [h('span', { class: 'rp-label' }, label), ' ', h('span', { class: 'rp-number' }, number)]
    if (rest) {
      const suffix = rest.startsWith('，') ? [h('span', { class: 'rp-separator' }, '，'), rest.slice(1)] : rest
      children.push(h('span', { class: 'rp-after' }, suffix))
    }
    return h(element, { key, class: piece ? 'rp-item' : 'rp-metric' }, children)
  }
  const parts = tag.exec(text)
  if (parts) {
    return h(element, { key, class: 'rp-row', 'data-kind': parts[1] }, [
      h('span', { class: 'rp-tag' }, parts[1]), ' · ', parts[2],
    ])
  }
  return h(element, { key, class: 'rp-row' }, text)
}

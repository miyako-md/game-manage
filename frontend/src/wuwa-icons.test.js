import test from 'node:test'
import assert from 'node:assert/strict'
import { tokenizeGuide, characterIcon, safeWuwaIcon } from './wuwa-icons.js'
import { guideIcon } from './wuwa-icons.js'
import guides from './wuwa-guides-catalog.js'
import supplement from '../../src/game_assistant/guide_icons.json' with { type:'json' }

test('all published skill labels resolve to the reviewed form and paired passives preserve the original text',()=>{
  for (const guide of guides.guides) {
    const text = guide.sections.find(s=>s.key==='skill_priority').text
    const tokens = tokenizeGuide(text,'skill_priority',guide.id)
    assert.equal(tokens.map(t=>t.text).join(''),text)
    for (const t of tokens.filter(t=>t.skillType)) {
      assert.ok(safeWuwaIcon(t.icon),guide.name+' / '+t.text)
      if (t.skillType==='固有技能') {
        assert.equal(t.art.length,2)
        assert.equal(new Set(t.art.map(a=>safeWuwaIcon(a.icon))).size,2)
      }
    }
    const wiki = supplement.wikiSkills[guide.id]
    if (wiki) {
      assert.match(wiki.entry,/^\d+$/)
      if (guide.name==='漂泊者') assert.ok(wiki.role.endsWith('-'+guide.attribute))
      else assert.equal(wiki.role,guide.name)
    }
  }
  assert.deepEqual(tokenizeGuide('固有技能','skill_priority','1304')[0].art.map(a=>a.name),['沐光','凝神'])
  assert.equal(tokenizeGuide('回路','skill_priority','1501')[0].name,'万物微尘')
  assert.equal(tokenizeGuide('回路','skill_priority','1604')[0].name,'永夜开明')
})

test('guide images are public and unmapped skills keep explicit category marks',()=>{
  assert.ok(guideIcon('1512','莉莉'))
  assert.ok(guideIcon('1406','漂泊者'))
  assert.equal(guideIcon('9999','漂泊者'),'')
  assert.ok(tokenizeGuide('回路','skill_priority','1311')[0].icon)
  const mark=tokenizeGuide('回路','skill_priority','9999')[0]
  assert.equal(mark.skillType,'共鸣回路')
  assert.equal(mark.icon,'')
})

test('icon tokens preserve recommendation text, connectors and character form', () => {
  const text = '卡提希娅／气动漂泊者／千咲或守岸人。'
  const tokens = tokenizeGuide(text, 'teams', '1409')
  assert.equal(tokens.map(t => t.text).join(''), text)
  assert.equal(tokens.filter(t => t.icon).length, 4)
  assert.ok(characterIcon('1402'))
  assert.notEqual(characterIcon('1402'), characterIcon('1610'))
})

test('skill icons belong to the selected character and preserve equal priority', () => {
  const a = tokenizeGuide('回路＝解放＞技能＞常态', 'skill_priority', '1304')
  const b = tokenizeGuide('回路＝解放＞技能＞常态', 'skill_priority', '1105')
  assert.equal(a.map(t => t.text).join(''), '回路＝解放＞技能＞常态')
  assert.notEqual(a.find(t=>t.icon).icon,b.find(t=>t.icon).icon)
  assert.equal(tokenizeGuide('固有技能', 'skill_priority', '9999').filter(t=>t.icon).length, 0)
})

test('names are matched longest-first and short echo names do not match prose', () => {
  const text = '角色首位角，梦魇·无常凶鹭／无常凶鹭。'
  const tokens = tokenizeGuide(text, 'echo_sets', '1304')
  assert.equal(tokens.map(t=>t.text).join(''),text)
  assert.equal(tokens.filter(t=>t.text==='角' && t.icon).length,1)
  assert.equal(tokens.filter(t=>t.text==='梦魇·无常凶鹭' && t.icon).length,1)
})

test('icons only accept trusted public image URLs', () => {
  for(const u of ['javascript:alert(1)','https://web-static.kurobbs.com.evil.test/a.png','https://u:p@web-static.kurobbs.com/a.png','https://web-static.kurobbs.com/a.svg#x']) assert.equal(safeWuwaIcon(u),'')
})

test('gacha artwork uses exact type, role ID or name and never interprets wiki IDs as resource IDs', async () => {
  const { gachaItemIcon, namedIcon } = await import('./wuwa-icons.js')
  assert.equal(gachaItemIcon({ resource_type: '角色', resource_id: '1102', name: 'Sanhua' }), characterIcon('1102'))
  assert.equal(gachaItemIcon({ name: '苍鳞千嶂' }), namedIcon('weapons', '苍鳞千嶂'))
  assert.equal(gachaItemIcon({ resource_type: '武器', name: '散华', resource_id: '1102' }), '')
  assert.equal(gachaItemIcon({ resource_type: '角色', name: '苍鳞千嶂' }), '')
  assert.equal(gachaItemIcon({ resource_id: '1553149741704716288', name: '未知' }), '')
  assert.equal(gachaItemIcon({ kind: 'current_count', name: '散华' }), '')
  assert.equal(gachaItemIcon({ name: '未收录物品' }), '')
  assert.ok(gachaItemIcon({ name: '莉莉', resource_type: '角色' }))
  assert.ok(gachaItemIcon({ name: '玉阙玄华', resource_type: '武器' }))
})

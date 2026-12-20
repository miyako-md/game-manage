import test from 'node:test'
import assert from 'node:assert/strict'
import {guideFit, wuwaForms} from './guide-fit.js'

test('NTE equipment matches quoted titles but not a different suffix',()=>{
  const fit = name => guideFit('nte',{id:'安魂曲'},[{id:1090,weapon:{name}}]).weapons[0].owned
  assert.equal(fit('「最后一朵玫瑰」'),true)
  assert.equal(fit('「最后一朵玫瑰」改'),false)
})

test('forms stay distinct and gear matches actual observations only',()=>{
  assert.equal(wuwaForms.find(row=>row.id==='1501').attribute,'衍射')
  const roles=[{name:'安可'},{role_id:'1610',name:'秧秧',weapon:'千古洑流'},{name:'维里奈'}]
  const form={id:'1402'}
  const partial=guideFit('wuthering_waves',form,roles)
  assert.deepEqual(partial.teams[0].missing,['秧秧'])
  assert.equal(partial.hasWeapons,false)
  roles[1]={role_id:'1402',weapon_data:{weapon:{weapon_name:'行进序曲'}}}
  const fit=guideFit('wuthering_waves',form,roles)
  assert.deepEqual(fit.teams[0].missing,[])
  assert.deepEqual(fit.weapons[0],{name:'行进序曲',owned:true})
})

test('exact alias and zero form match a complete team, no cross-account carryover',()=>{
  const roles=[{name:'卡厄斯'},{name:'哈索尔'},{name:'哈妮娅'},{id:1051}]
  const result=guideFit('nte',{id:'哈索尔'},roles)
  assert.deepEqual(result.teams[0].names,['卡厄斯','哈索尔','主角·零','哈尼娅'])
  assert.deepEqual(result.teams[0].missing,[])
  roles[3]={id:1046}
  assert.deepEqual(guideFit('nte',{id:'哈索尔'},roles).teams[0].missing,[])
  assert.equal(guideFit('nte',{id:'哈索尔'},[]).hasRoster,false)
})

test('Endfield matches exact names, independent of instance ID',()=>{
  const guide={teams:[['甲','乙','丙','丁']],weapons:['专武']}
  const fit=guideFit('endfield',guide,[{id:'opaque',name:'甲',weapon:{name:'专武'}},{name:'乙二'}])
  assert.deepEqual(fit.teams[0].matched,['甲'])
  assert.equal(fit.weapons[0].owned,true)
})

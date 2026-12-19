import test from 'node:test'
import assert from 'node:assert/strict'
import {guideFit, wuwaForms} from './guide-fit.js'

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
  const roles=[{id:1057},{name:'黑羽'},{name:'哈妮娅'},{name:'伊洛伊',weapon:{name:'预备备'}}]
  const result=guideFit('nte',{id:'明音'},roles)
  assert.deepEqual(result.teams[0].names,['明音','黑羽','哈尼娅','伊洛伊'])
  assert.deepEqual(result.teams[0].missing,[])
  roles[2]={id:1046}
  assert.deepEqual(guideFit('nte',{id:'明音'},roles).teams[0].missing,[])
  assert.equal(guideFit('nte',{id:'明音'},[]).hasRoster,false)
})

test('Endfield matches exact names, independent of instance ID',()=>{
  const guide={teams:[['甲','乙','丙','丁']],weapons:['专武']}
  const fit=guideFit('endfield',guide,[{id:'opaque',name:'甲',weapon:{name:'专武'}},{name:'乙二'}])
  assert.deepEqual(fit.teams[0].matched,['甲'])
  assert.equal(fit.weapons[0].owned,true)
})

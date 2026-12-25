import test from 'node:test'
import assert from 'node:assert/strict'
import { loadVue, mount, content, nodes } from '../test-utils/vue.js'
const Roles=await loadVue(new URL('./WuwaRoles.vue',import.meta.url))
const snap=payload=>({payload,fetched_at:'2026-10-15T04:00:00Z',state:'ok',complete:false,stale:false})

test('wuwa image roster is a read-only complete web roster with zero and unknown',t=>{
 const root=mount(t,Roles,{imageMode:true,snap:snap([{role_id:'first',name:'合成首角色',level:0,chain:null},{role_id:'last',name:'合成末角色',level:null,chain:0}])})
 assert.match(content(root),/合成首角色/);assert.match(content(root),/合成末角色/)
 assert.match(content(root),/Lv\.0/);assert.match(content(root),/未知/)
 assert.equal(nodes(root,'input').length,0)
 assert.equal(nodes(root,'button').filter(n=>String(n.props.class).includes('wuwa-role ')).length,0)
 assert.equal(nodes(root,'article').filter(n=>String(n.props.class).includes('wuwa-role ')).length,2)
})

test('wuwa website roster shows rarity as one tag on the picture while the image keeps stars beside the name',t=>{
 const rows=[{role_id:'a',name:'合成五星',level:2,star_level:5},{role_id:'b',name:'合成四星',level:1,star_level:4},{role_id:'c',name:'合成未知',level:0,star_level:null}]
 const tags=root=>nodes(root,'span').filter(n=>n.props.class==='role-rarity'), stars=root=>nodes(root,'span').filter(n=>String(n.props.class).split(' ').includes('stars'))
 const web=mount(t,Roles,{snap:snap(rows)})
 // Uncatalogued names sort by name under the newest-first default, so compare per role.
 assert.deepEqual(tags(web).map(n=>[content(n),n.props['data-tier'],n.props['aria-label']]).sort((a,b)=>a[2].localeCompare(b[2])),[['★★★★',undefined,'4 星'],['★★★★★','top','5 星'],['未知 星',undefined,'未知 星']])
 assert.ok(tags(web).every(n=>n.parent.props.class==='wuwa-role-art'))
 assert.equal(stars(web).length,0)
 assert.equal(nodes(web,'section')[0].props['data-skin'],'wuwa')
 const image=mount(t,Roles,{imageMode:true,snap:snap(rows)})
 assert.equal(tags(image).length,0);assert.equal(stars(image).length,2);assert.match(content(image),/未知 星/)
 assert.equal(nodes(image,'section')[0].props['data-skin'],undefined)
})

test('wuwa roster line keeps each part whole so an image line never splits "技能 36"',t=>{
 const root=mount(t,Roles,{imageMode:true,snap:snap([{role_id:'a',name:'合成角色',attribute:'衍射',weapon:'长刃',chain:3,extra:{total_skill_level:36}},{role_id:'b',name:'合成无属性',chain:null}])})
 const lines=nodes(root,'span').filter(n=>n.props.class==='wuwa-role-sub')
 assert.deepEqual(lines.map(line=>line.children.filter(n=>n.type==='span').map(content)),[['衍射 ·','长刃 ·','3 链 ·','技能 36'],['未知 ·','未知 链 ·','技能 未知']])
})

test('QQ announcements keep real covers and text while webpage covers remain interactive',async t=>{
 const Announcement=await loadVue(new URL('./AnnouncementList.vue',import.meta.url))
 const cover='https://webstatic.tajiduo.com/bbs/pic/notice-fixture.png'
 const value=snap([{title:'有封面的公告',summary:'完整摘要内容',banner:cover},{title:'没有封面的公告',summary:'保留文字'}])
 const image=mount(t,Announcement,{snap:value,imageMode:true})
 assert.deepEqual(nodes(image,'img').map(n=>n.props.src),[cover])
 assert.equal(nodes(image,'button').length,0)
 assert.match(content(image),/摘要，全文请查看原文。.*有封面的公告.*完整摘要内容.*没有封面的公告.*保留文字/)
 const web=mount(t,Announcement,{snap:value})
 assert.equal(nodes(web,'button').filter(n=>n.props.class==='article-cover').length,1)
 assert.deepEqual(nodes(web,'img').map(n=>n.props.src),[cover])
})

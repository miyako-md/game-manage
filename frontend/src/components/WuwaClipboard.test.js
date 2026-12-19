import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick, reactive } from 'vue'
import { loadVue, mount, nodes, content } from '../test-utils/vue.js'
import { cleanWuwaLink } from '../wuwa-clipboard.js'

const Gacha = await loadVue(new URL('./WuwaGacha.vue',import.meta.url))
const server = '76402e5b20be2c39f095a152090afddc'
const accountKey = '123:' + server
const host = 'aki-gm-resources.aki-game.com'
const link = `https://${host}/aki/gacha/index.html?trace=unrelated#/record?recordId=abcdefgh&playerId=123&serverId=${server}&notes=unrelated`

test('only official matching links survive and extra fields never reach preview', () => {
  const clean = new URL(cleanWuwaLink(link,accountKey))
  assert.equal(clean.hash, '')
  assert.deepEqual(Object.fromEntries(clean.searchParams), { record_id:'abcdefgh', player_id:'123', server_id:server })
  assert.equal(cleanWuwaLink(`https://gmserver-api.aki-game2.com/gacha/record/query?record_id=abc&player_id=123&svr_id=${server}`,accountKey).includes('record_id=abc'),true)
  for (const bad of [link.replace('.com','.net'),link.replace(host,host+'.invalid'),link.replace(host,'user@'+host),
    link.replace('https','http'),link.replace(host,host+':8080'),link.replace('123','456'),link.replace(server,'different'),
    link.replace('trace=unrelated','player_id=123'),link.replace('abcdefgh','%00'),link+' extra', 'note '+link,
    link+'&record_id=dup',link.replace('playerId','fake'),link.replace('serverId','fake'),link+'a'.repeat(8192)]) {
    assert.equal(cleanWuwaLink(bad,accountKey),null)
  }
})

const tick = async () => { await new Promise(resolve=>setTimeout(resolve,0)); await nextTick() }
async function setup(t,readText) {
  const original = Object.getOwnPropertyDescriptor(navigator,'clipboard')
  Object.defineProperty(navigator,'clipboard',{configurable:true,value:{readText}})
  t.after(()=>original ? Object.defineProperty(navigator,'clipboard',original) : delete navigator.clipboard)
  const posts = []
  t.mock.method(globalThis,'fetch',async(path,options)=>{
    if (options.method==='POST') posts.push([path,JSON.parse(options.body)])
    return Response.json(path.endsWith('/preview') ? {preview_id:'ticket',received:3,new_records:3,duplicates:0} :
      {total:1,pools:[],items:[],gold:[],coverage:{}})
  })
  const props = reactive({accountKey})
  let dispose
  const root = mount({after:fn=>{dispose=fn}},Gacha,props)
  const unmount = () => { dispose?.(); dispose = null }
  t.after(unmount)
  await tick()
  const button = name => nodes(root,'button').find(n => content(n)===name)
  return { props,root,posts,button,unmount,click:()=>button('剪贴板预览').props.onClick() }
}

test('clipboard is read only on demand, expands import, confirmation sends only a preview ticket',async t=>{
  let reads=0
  const {posts,click,root,button} = await setup(t,async()=>{reads++;return link})
  assert.equal(reads,0)
  await click()
  await nextTick()
  assert.equal(reads,1)
  assert.equal(nodes(root,'details')[0].props.open,true)
  assert.deepEqual(posts,[['/api/wuwa/gacha/preview',{url:cleanWuwaLink(link,accountKey)}]])
  assert.doesNotMatch(content(root),/abcdefgh|unrelated/)
  await button('确认导入链接预览').props.onClick()
  assert.deepEqual(posts[1],['/api/wuwa/gacha/import',{preview_id:'ticket'}])
})

test('clipboard denial, unrelated text, changed account or unmount never submit stale data',async t=>{
  let release,read=async()=>{throw Error('private text')}
  const {props,root,posts,click,unmount} = await setup(t,()=>read())
  await click()
  await nextTick()
  assert.match(content(root),/手动粘贴/)
  read=async()=> 'private text'
  await click()
  await nextTick()
  assert.doesNotMatch(content(root),/private text/)
  read=()=>new Promise(r=>{release=r})
  const pending=click()
  props.accountKey='456:'+server
  await tick()
  props.accountKey=accountKey
  await tick()
  release(link)
  await pending
  const closing=click()
  unmount()
  release(link)
  await closing
  assert.deepEqual(posts,[])
})

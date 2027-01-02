// Build a portable, self-contained preview from the actual local Vue components.
import { build } from 'vite'
import vue from '@vitejs/plugin-vue'
import { mkdir, writeFile } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root=fileURLToPath(new URL('../',import.meta.url))
const entry=resolve(root,'preview/main.js')
const target=resolve(root,'../data/deliverables/双游戏抽卡档案预览.html')
const bundle=await build({
  root, configFile:false, publicDir:false, logLevel:'error',
  define:{'process.env.NODE_ENV':JSON.stringify('production')},
  plugins:[vue(),{
    name:'archive-preview',
    resolveId: id=> id===entry?entry:null,
    load: id=> id===entry ? "import {createApp} from 'vue'; import Preview from './ArchivePreview.vue'; createApp(Preview).mount('#preview')" : null,
  }],
  build:{
    write:false, cssCodeSplit:false, modulePreload:false,
    lib:{entry,name:'ArchivePreview',formats:['iife']},
  },
})
const {output}=Array.isArray(bundle)?bundle[0]:bundle
const js=output.filter(f=>f.type==='chunk')
const css=output.filter(f=>f.type==='asset' && f.fileName.endsWith('.css'))
if (js.length!==1 || css.length!==1 || output.length!==2) throw Error('Expected one script and one stylesheet')
const html=[
  '<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8">',
  '<meta name="viewport" content="width=device-width, initial-scale=1">',
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data: https://web.hycdn.cn https://act-upload.mihoyo.com https://upload-os-bbs.hoyolab.com https://is1-ssl.mzstatic.com; font-src data:; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; connect-src \'none\'; base-uri \'none\'; form-action \'none\'">',
  '<title>游戏管家 · 明日方舟与星穹铁道抽卡档案预览</title>',
  '<style>'+css[0].source+'</style></head><body><div id="preview"></div>',
  '<script>'+js[0].code.replace(/<\/script/gi,'<\\/script')+'</script></body></html>',
].join('\n')
await mkdir(dirname(target),{recursive:true})
await writeFile(target,html)
console.log('Built',target,Buffer.byteLength(html),'bytes')

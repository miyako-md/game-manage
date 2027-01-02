<script setup>
import { ref } from 'vue'
import { ImageUpIcon } from '@lucide/vue'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'
import ArchiveSelect from './ArchiveSelect.vue'

const { vm } = defineProps({ vm: { type: Object, required: true } })
const screenshot = ref(null)
function read(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (files.length) vm.recognize(files)
}
</script>
<template>
  <div class="grid gap-4 text-sm">
    <div class="grid gap-3 sm:grid-cols-2">
      <label class="grid min-w-0 gap-1.5 font-medium">游戏 UID
        <Input v-model="vm.uid" inputmode="numeric" maxlength="20" aria-label="补录 UID" autocomplete="off" placeholder="请输入本人游戏 UID" />
      </label>
      <label class="grid min-w-0 gap-1.5 font-medium">本批卡池
        <ArchiveSelect v-model="vm.manualPool" label="补录卡池">
          <option v-for="id in vm.meta.priority" :key="id" :value="id">{{ vm.meta.pools[id] }}</option>
          <option v-if="vm.ak" value="other">其他寻访（按本期统计）</option>
        </ArchiveSelect>
      </label>
      <label v-if="vm.ak && vm.manualPool === 'other'" class="grid min-w-0 gap-1.5 font-medium sm:col-span-2">卡池名称
        <Input v-model="vm.banner" maxlength="60" aria-label="卡池名称" placeholder="填入本期卡池名，便于区分复刻" />
      </label>
      <label v-if="!vm.ak" class="grid min-w-0 gap-1.5 font-medium sm:col-span-2">服务器时区
        <ArchiveSelect v-model="vm.zone" label="服务器时区">
          <option v-for="offset in [8, 1, -5]" :key="offset" :value="offset">UTC{{ offset >= 0 ? '+' : '' }}{{ offset }} · {{ offset === 8 ? '国服 / 亚洲' : offset === 1 ? '欧洲' : '美洲' }}</option>
          <option v-if="![8, 1, -5].includes(vm.zone)" :value="vm.zone">UTC{{ vm.zone >= 0 ? '+' : '' }}{{ vm.zone }}</option>
        </ArchiveSelect>
      </label>
    </div>
    <div class="bg-muted flex flex-wrap items-center gap-3 rounded-lg p-3">
      <input ref="screenshot" type="file" multiple hidden accept="image/png,image/jpeg,image/webp" aria-label="选择记录截图" @change="read" />
      <Button variant="outline" type="button" @click="screenshot.click()"><ImageUpIcon data-icon="inline-start" />识别截图</Button>
      <p class="text-muted-foreground min-w-40 flex-1 text-[13px] leading-relaxed">同池截图按从新到旧的页序选择，最多 30 张，每张 8 MiB 以内，合计最多 64 MiB。也可在下方按 Ctrl+V 粘贴截图。图片仅在本机识别。</p>
    </div>
    <label class="grid gap-2 font-medium">逐抽记录
      <Textarea v-model="vm.manual" aria-label="逐抽记录" rows="5" @paste="vm.pasteScreenshots" class="max-h-96 min-h-36 font-mono text-sm"
        :placeholder="vm.ak ? '2026-01-02 19:00:00 6 能天使' : '2026-01-02 19:00:00 5 希儿'" />
    </label>
    <p class="text-muted-foreground -mt-2 leading-relaxed">一行一抽，依次填写服务器时间、星级和名称。按从旧到新排列，同一十连请一次录完。每次最多 500 抽，识别为 ? 的星级需自行核对。</p>
    <Button class="w-fit bg-(--line) text-(--line-on) hover:bg-(--line)/85" :disabled="!vm.uid.trim() || !vm.manual.trim() || !!vm.busy" @click="vm.previewRows">预览记录</Button>
  </div>
</template>

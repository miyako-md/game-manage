<script setup>
import { ExternalLinkIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'

defineProps({ ak: Boolean })
</script>
<template>
  <section class="panel flex min-w-0 flex-col items-start gap-3 p-5 md:p-6">
    <h2 class="title section-title text-xl">{{ ak ? '其他导入方式' : '准备逐抽记录' }}</h2>
    <template v-if="ak">
      <p class="text-muted-foreground text-sm leading-relaxed">已有 JSON 备份可直接导入。需要从官网另存文件时，可通过浏览器脚本管理器安装下方助手，按分类导出。</p>
      <div class="flex flex-wrap gap-2">
        <slot />
        <Button as="a" variant="outline" size="sm" href="/arknights-history.user.js" target="_blank" rel="noopener noreferrer">安装官网助手<ExternalLinkIcon data-icon="inline-end" /></Button>
        <Button as="a" variant="outline" size="sm" href="https://ak.hypergryph.com/user/headhunting" target="_blank" rel="noopener noreferrer">官网寻访记录<ExternalLinkIcon data-icon="inline-end" /></Button>
      </div>
    </template>
    <template v-else>
      <p class="text-muted-foreground text-sm leading-relaxed">官方页可查看五星与垫抽。若要保存完整明细，可导入 UIGF、SRGF 或 gacha-list 文件。普通跃迁可查近 12 个月，联动跃迁可查近 24 个月。</p>
      <div class="flex flex-wrap gap-2">
        <slot />
        <Button as="a" variant="outline" size="sm" href="https://uigf.org/zh/standards/uigf.html" target="_blank" rel="noopener noreferrer">UIGF 格式说明<ExternalLinkIcon data-icon="inline-end" /></Button>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount } from 'vue'
import { MonitorIcon, MoonIcon, SunIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { followSystem, nextThemeMode, setThemeMode, themeMode } from '../theme.js'

const MODES = { light: ['浅色', SunIcon], dark: ['深色', MoonIcon], auto: ['跟随系统', MonitorIcon] }
const mode = computed(() => MODES[themeMode.value])
onBeforeUnmount(followSystem())
</script>

<template>
  <main class="mx-auto flex min-h-dvh max-w-xl flex-col justify-center gap-6 px-6 py-12">
    <div class="border-foreground border-t-2 pt-4">
      <h1 class="text-2xl font-semibold">新界面正在开发</h1>
      <p class="text-muted-foreground mt-2 text-base">这里会是游戏管家的新网页。目前请继续使用现有页面，账号和数据不受影响。</p>
    </div>
    <div class="flex flex-wrap gap-2">
      <Button as="a" href="/">打开现有页面</Button>
      <Button variant="outline" :aria-label="`外观：${mode[0]}，点击切换`" @click="setThemeMode(nextThemeMode())"><component :is="mode[1]" data-icon="inline-start" />{{ mode[0] }}</Button>
    </div>
  </main>
</template>

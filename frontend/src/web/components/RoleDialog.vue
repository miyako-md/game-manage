<script setup>
import { ref, watch } from 'vue'
import { XIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import RoleArt from './RoleArt.vue'
/**
 * The panel of one character: the picture on the left, what is known on the right and the buttons at the foot. On a
 * phone the picture comes first and everything scrolls together. `art` is what RoleArt.vue takes. `wide` gives the
 * right side more room, for reading and for forms. Another `view` starts at its top. The slot `tray` stays above the foot.
 */
const props = defineProps({ open: Boolean, game: { type: String, required: true }, name: { type: String, required: true }, tags: { type: Array, default: () => [] }, dot: Boolean, note: { type: String, default: '' }, art: { type: Object, required: true }, tint: { type: String, default: 'var(--line)' }, wide: Boolean, view: { type: String, default: '' } })
defineEmits(['close'])
const all = ref(null), body = ref(null)
watch(() => props.view, () => { for (const box of [all.value, body.value]) if (box) box.scrollTop = 0 }, { flush: 'post' })
</script>
<template>
  <Dialog :open="open" @update:open="value => { if (!value) $emit('close') }">
    <!-- The spread shadow darkens the page around the panel more than the overlay does. -->
    <DialogContent :show-close-button="false" class="bg-card border-input flex max-h-[calc(100dvh-1.5rem)] w-full max-w-[min(68.75rem,calc(100%-1.5rem))] flex-col gap-0 overflow-hidden rounded-(--radius) border p-0 text-[15px] shadow-[0_0_0_100vmax_rgb(var(--shade)/0.72)] ring-0 sm:max-w-[min(68.75rem,calc(100%-2rem))] lg:h-[min(48rem,calc(100dvh-2rem))]" :class="'line-' + game" :style="{ '--tint': tint }">
      <div ref="all" class="min-h-0 flex-1 overflow-y-auto overscroll-contain lg:grid lg:overflow-hidden lg:transition-[grid-template-columns] lg:duration-300" :class="wide ? 'lg:grid-cols-[minmax(0,0.42fr)_minmax(0,1fr)]' : 'lg:grid-cols-[minmax(0,1.06fr)_minmax(0,1fr)]'">
        <div class="relative h-[min(84vw,21rem)] lg:h-auto"><RoleArt v-bind="art" :name="name" large /><i class="from-card absolute inset-0 z-[2] bg-linear-to-t from-0% to-transparent to-30% lg:bg-linear-to-l lg:to-26%" aria-hidden="true" /></div>
        <div class="flex min-w-0 flex-col lg:min-h-0">
          <!-- The name stays in sight while the rest scrolls, and keeps the close button clear of it. -->
          <p v-if="tags.length" class="bg-muted mx-4.5 mt-3 flex w-fit max-w-[calc(100%-6rem)] md:mx-8 lg:mt-7.5 flex-wrap items-center gap-x-2 rounded-(--button-radius) border px-3 py-1 text-[13px]"><i v-if="dot" class="size-2 rounded-full bg-(--tint)" aria-hidden="true" /><span v-for="(tag, index) in tags" :key="tag" :class="index ? 'border-input text-muted-foreground border-l pl-2' : 'font-bold'">{{ tag }}</span></p>
          <DialogTitle class="title bg-card sticky top-0 z-10 py-2 pr-16 pl-4.5 text-[2rem] leading-[1.18] tracking-[-0.02em] [overflow-wrap:anywhere] md:pl-8 md:text-[2.5rem] lg:static">{{ name }}</DialogTitle>
          <div ref="body" class="focus-visible:ring-ring/50 flex-1 px-4.5 pt-1.5 pb-6 outline-none focus-visible:ring-3 focus-visible:ring-inset md:px-8 lg:overflow-y-auto lg:overscroll-contain" tabindex="0" role="region" :aria-label="`${name}的资料`"><slot /></div>
          <footer class="bg-card sticky bottom-0 z-10 border-t px-4.5 md:px-8 lg:static"><slot name="tray" />
            <div class="flex flex-wrap items-center gap-x-2.5 gap-y-1.5 py-2.5 md:py-3"><slot name="actions" /><DialogDescription class="text-[13px]" :class="note ? 'max-sm:w-full sm:ml-auto' : 'sr-only'">{{ note || '角色的面板和培养攻略' }}</DialogDescription></div>
          </footer>
        </div>
      </div>
      <DialogClose as-child><Button variant="outline" size="icon" class="absolute top-3 right-3 z-20 border-white/20 bg-[rgb(var(--shade)/0.72)] text-white backdrop-blur-sm hover:bg-[rgb(var(--shade)/0.9)] hover:text-white dark:bg-[rgb(var(--shade)/0.72)]"><XIcon /><span class="sr-only">关闭</span></Button></DialogClose>
    </DialogContent>
  </Dialog>
</template>

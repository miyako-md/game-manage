<script setup>
import { TriangleAlertIcon } from '@lucide/vue'
import Picture from '@/components/Picture.vue'
import StarBar from './StarBar.vue'
/**
 * One way to play as a tall picture with its results at the foot. The whole card opens the details.
 * rows: [{ name, note, text, unit, value, max }]; `value` and `max` add a bar, a row without `text` is unknown.
 * Without rows it says why: `badge` names the state and `text` explains it, on a plain ground instead of a picture.
 */
defineProps({ title: { type: String, required: true }, picture: { type: String, default: '' }, focus: { type: String, default: '50% 18%' }, when: { type: String, default: '' }, alert: { type: String, default: '' }, rows: { type: Array, default: () => [] }, badge: { type: String, default: '' }, text: { type: String, default: '' }, game: String, opens: Boolean, low: Boolean })
defineEmits(['open'])
</script>
<template>
  <article class="mode on-art group/mode relative isolate flex items-end overflow-hidden border" :class="[low ? 'min-h-80' : 'min-h-[26.875rem]', !picture && 'empty']">
    <Picture v-if="picture" :candidates="[picture]" class="absolute inset-0 -z-10 size-full object-cover transition-transform duration-500 group-hover/mode:scale-[1.03]" :style="{ objectPosition: focus }" />
    <div v-if="$slots.action" class="absolute top-3 right-3 z-10"><slot name="action" /></div>
    <div class="shade w-full px-4 pb-5 md:px-[1.375rem] md:pb-[1.375rem]" :class="low ? 'pt-20' : 'pt-32'">
      <span v-if="badge" class="rounded-btn mb-2.5 inline-block border border-white/20 bg-white/10 px-2.5 py-[3px] text-xs font-semibold">{{ badge }}</span>
      <h3 class="title text-2xl leading-tight [overflow-wrap:anywhere] md:text-[1.625rem]"><button v-if="opens" type="button" class="text-left outline-none after:absolute after:inset-0 after:rounded-[inherit] focus-visible:after:ring-3 focus-visible:after:ring-(--line) focus-visible:after:ring-inset" @click="$emit('open')">{{ title }}</button><template v-else>{{ title }}</template></h3>
      <p v-if="when" class="mt-0.5 text-[13.5px] text-white/80">{{ when }}</p>
      <p v-if="alert" class="mt-1.5 flex items-start gap-1.5 text-[13.5px]"><TriangleAlertIcon class="mt-[3px] size-3.5 shrink-0 text-(--now)" aria-hidden="true" />{{ alert }}</p>
      <dl v-if="rows.length" class="mt-3.5">
        <div v-for="row in rows" :key="row.name" class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3.5 gap-y-[5px] border-t border-white/15 py-2.5 last:pb-0.5">
          <dt class="text-[14.5px] [overflow-wrap:anywhere] text-white/90">{{ row.name }}<span v-if="row.note" class="ml-2 text-[13px] text-white/75">{{ row.note }}</span></dt>
          <dd><span v-if="row.text == null" class="text-white/75">未知</span><template v-else><b class="num text-xl leading-tight">{{ row.text }}</b><span v-if="row.unit" class="ml-1 text-base font-semibold">{{ row.unit }}</span></template></dd>
          <dd v-if="row.max != null" class="col-span-2"><StarBar :value="row.value" :max="row.max" :label="row.name" :game="game" /></dd>
        </div>
      </dl>
      <p v-if="text" class="mt-3 text-[14.5px] leading-relaxed text-white/85">{{ text }}</p>
    </div>
  </article>
</template>
<style scoped>
.mode { background: rgb(var(--shade)); border-radius: var(--radius); box-shadow: var(--lift); }
.shade { background: linear-gradient(0deg, rgb(var(--shade) / 0.96) 34%, rgb(var(--shade) / 0.74) 68%, transparent); }
/* A drawing-board ground: no picture is borrowed for what is not known. */
.empty { background: radial-gradient(90% 70% at 70% 25%, color-mix(in oklab, var(--line) 12%, transparent), transparent 62%), linear-gradient(90deg, rgb(255 255 255 / 0.05) 1px, transparent 1px) 0 0 / 32px 32px, linear-gradient(0deg, rgb(255 255 255 / 0.05) 1px, transparent 1px) 0 0 / 32px 32px, rgb(var(--shade)); }
.empty .shade { background: linear-gradient(0deg, rgb(var(--shade) / 0.96) 36%, transparent); }
</style>

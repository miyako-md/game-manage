<script setup>
import RoleArt from './RoleArt.vue'
import Picture from './Picture.vue'
/**
 * One character as a card. The name is the button and covers the whole card; what stands in the `corner` lies above it.
 * `look` is the ground of RoleArt.vue; `plate` puts the text under the picture instead of over it. `pressed` turns the
 * button into a choice that is on or off.
 */
defineProps({ name: { type: String, required: true }, label: String, look: { type: String, default: 'glow' }, candidates: { type: Array, default: () => [] }, faces: { type: Array, default: () => [] }, backdrop: String, tint: { type: String, default: 'var(--chart-4)' }, tag: String, grade: String, level: [Number, String], notes: { type: Array, default: () => [] }, gear: String, gearIcon: { type: Array, default: () => [] }, pressed: { type: Boolean, default: undefined }, disabled: Boolean })
defineEmits(['open'])
const RATIOS = { glow: 'aspect-[3/4.1]', poster: 'aspect-[3/3.85]', plate: 'aspect-[303/368] shrink-0' }
</script>
<template>
  <li class="cut on-art group/role relative isolate flex flex-col overflow-hidden rounded-(--radius) border bg-[rgb(var(--shade))] shadow-(--lift) transition-[translate,border-color,opacity] duration-200 hover:border-(--tint) has-[.role-name:enabled]:hover:-translate-y-[3px] has-[.role-name:disabled]:opacity-60 has-[.role-name:focus-visible]:outline-3 has-[.role-name:focus-visible]:-outline-offset-3 has-[.role-name:focus-visible]:outline-white" :class="[look === 'plate' ? 'border-white/12' : 'border-[color-mix(in_oklab,var(--tint)_36%,rgb(255_255_255/0.12))]', pressed && 'outline-3 -outline-offset-3 outline-(--line)']" :style="{ '--tint': tint }">
    <div class="relative overflow-hidden" :class="RATIOS[look]">
      <RoleArt :name="name" :look="look" :figure="candidates" :faces="faces" :backdrop="backdrop" />
      <i v-if="look !== 'plate'" class="absolute inset-x-0 top-[42%] bottom-0 bg-linear-to-t from-[rgb(var(--shade)/0.96)] from-16% via-[rgb(var(--shade)/0.72)] via-50% to-transparent" />
    </div>
    <p v-if="tag || grade" class="absolute top-2 left-2 flex items-center gap-1.5 rounded-(--button-radius) border border-[color-mix(in_oklab,var(--tint)_55%,rgb(255_255_255/0.15))] bg-[rgb(var(--shade)/0.72)] px-2 py-0.5 text-xs font-semibold backdrop-blur-sm md:top-2.5 md:left-2.5 md:px-2.5 md:py-1" :class="look === 'plate' && 'text-(--tint)'">
      <template v-if="tag"><i class="size-2 rounded-full bg-(--tint)" aria-hidden="true" />{{ tag }}</template><span v-if="grade" :class="tag && 'border-l border-white/25 pl-1.5 font-normal'">{{ grade }}</span>
    </p>
    <div class="grid grid-cols-[minmax(0,1fr)_auto] items-end gap-x-2 text-xs leading-snug md:gap-x-2.5 md:text-[13px]" :class="look === 'plate' ? 'flex-1 content-start border-t-3 border-(--tint) px-2.5 pt-2.5 pb-3.5 md:px-3.5' : 'absolute inset-x-0 bottom-0 px-2.5 pb-3 [text-shadow:0_1px_6px_rgb(0_0_0/0.75)] md:px-3.5 md:pb-4'">
      <div class="min-w-0">
        <button type="button" class="role-name title block text-left leading-tight outline-none [overflow-wrap:anywhere] after:absolute after:inset-0" :class="look === 'plate' ? 'text-base md:text-[1.1875rem]' : 'text-lg md:text-[1.375rem]'" :aria-label="label" :aria-pressed="pressed" :disabled="disabled" @click="$emit('open')">{{ name }}</button>
        <p v-for="note in notes" :key="note" class="text-muted-foreground mt-0.5">{{ note }}</p>
      </div>
      <p :class="level == null ? 'text-muted-foreground' : ['num leading-[0.9]', look === 'plate' ? 'text-[2rem] md:text-[2.375rem]' : 'text-[2rem] md:text-[2.625rem]']"><span class="sr-only">等级</span>{{ level ?? '未知' }}</p>
      <p v-if="gear" class="col-span-full flex min-w-0 items-center gap-1.5" :class="look === 'plate' ? 'mt-0.5' : 'mt-1.5 border-t border-white/15 pt-1.5'"><Picture v-if="gearIcon.length" :candidates="gearIcon" class="size-5.5 shrink-0 object-contain max-md:size-4.5" /><span class="max-md:line-clamp-2 md:truncate">{{ gear }}</span></p>
    </div>
    <div class="absolute top-1.5 right-1.5 z-10 flex flex-col items-center gap-1"><slot name="corner" /></div>
    <i v-if="look !== 'plate'" class="absolute inset-x-0 bottom-0 h-1" :class="look === 'poster' ? 'bg-[linear-gradient(90deg,var(--tint)_76%,#22d3ee_76%)]' : 'bg-[linear-gradient(90deg,var(--tint),color-mix(in_oklab,var(--tint)_45%,#fff))]'" aria-hidden="true" />
  </li>
</template>

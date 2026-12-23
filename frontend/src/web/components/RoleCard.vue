<script setup>
import Picture from './Picture.vue'
/**
 * One character as a card. The name is the button and covers the whole card; what stands in the slots
 * lies above it. `plate` puts the text under the picture instead of over it.
 */
defineProps({ name: { type: String, required: true }, label: String, candidates: { type: Array, default: () => [] }, backdrop: String, tint: { type: String, default: 'var(--border)' }, tag: String, level: [Number, String], notes: { type: Array, default: () => [] }, gear: String, gearIcon: { type: Array, default: () => [] }, plate: Boolean, chosen: Boolean, disabled: Boolean })
defineEmits(['open'])
</script>
<template>
  <li class="panel cut group/role relative isolate flex flex-col overflow-hidden has-[.role-name:focus-visible]:ring-3 has-[.role-name:focus-visible]:ring-ring/60" :class="[!plate && 'on-art bg-[#10171b]', chosen && 'outline-3 -outline-offset-3 outline-(--line)']" :style="{ '--tint': tint }">
    <div class="relative overflow-hidden" :class="plate ? 'aspect-[303/360] bg-[radial-gradient(110%_80%_at_50%_20%,#3a4143,#17191a)]' : 'aspect-[3/3.95] bg-[radial-gradient(120%_70%_at_62%_24%,color-mix(in_oklab,var(--tint)_52%,#dfeeee),color-mix(in_oklab,var(--tint)_54%,#10171b)_62%,#10171b)]'">
      <Picture v-if="backdrop" :candidates="[backdrop]" class="absolute inset-x-0 bottom-0 h-[78%] w-full object-cover object-bottom-right opacity-85 [mask-image:linear-gradient(transparent,#000_46%)]" />
      <Picture :candidates="candidates" class="absolute inset-0 size-full origin-bottom object-cover object-top transition-transform duration-500 group-hover/role:scale-[1.04]"><span class="absolute inset-0 grid place-items-center pb-16 text-7xl font-bold text-white/55" aria-hidden="true">{{ [...name][0] }}</span></Picture>
      <i v-if="!plate" class="absolute inset-x-0 bottom-0 h-[62%] bg-linear-to-t from-[#0a0f12] from-12% via-[#0a0f12]/72 via-42% to-transparent" />
    </div>
    <span v-if="tag" class="absolute top-2 left-2 rounded-full bg-black/60 px-2.5 py-0.5 text-xs font-semibold text-white"><i class="mr-1.5 inline-block size-2 rounded-full bg-(--tint)" aria-hidden="true" />{{ tag }}</span>
    <div class="flex flex-1 flex-col px-3 pt-2.5 pb-3.5 md:px-3.5" :class="plate ? 'border-t-[3px] border-(--tint)' : 'absolute inset-x-0 bottom-0'">
      <div class="flex items-end justify-between gap-2">
        <div class="min-w-0"><button type="button" class="role-name title block text-left text-lg leading-snug outline-none [overflow-wrap:anywhere] after:absolute after:inset-0 md:text-xl" :aria-label="label" :disabled="disabled" @click="$emit('open')">{{ name }}</button><p v-for="note in notes" :key="note" class="text-muted-foreground truncate text-[13px] leading-snug">{{ note }}</p></div>
        <p class="shrink-0 text-4xl leading-none font-semibold" :class="level == null && 'text-muted-foreground text-base'"><span class="sr-only">等级</span>{{ level ?? '未知' }}</p>
      </div>
      <p v-if="gear" class="mt-2 flex items-center gap-2 border-t border-current/15 pt-2 text-[13px]"><Picture v-if="gearIcon.length" :candidates="gearIcon" class="size-6 shrink-0 object-contain" /><span class="truncate">{{ gear }}</span></p>
      <slot name="actions" />
    </div>
    <div class="absolute top-1 right-1 z-10 flex"><slot name="corner" /></div>
    <i v-if="!plate" class="absolute inset-x-0 bottom-0 h-1 bg-(--tint)" aria-hidden="true" />
  </li>
</template>

<script setup>
import Picture from './Picture.vue'
/**
 * The picture of one character on the ground of its game: `glow` is the colour of its element, `poster` a dark street
 * with large letters, `plate` a dark workshop. `scene` fills the frame; without one `figure` stands in it, and without
 * that a small square portrait from `faces` takes the same place, so that the characters without an official picture
 * look like the others. `large` is the half of a panel instead of a card, `tall` a narrow card of the draw page, which is a flat line on a phone. The name is always written beside it.
 */
defineProps({ name: { type: String, default: '' }, look: { type: String, default: 'glow' }, scene: { type: Array, default: () => [] }, figure: { type: Array, default: () => [] }, faces: { type: Array, default: () => [] }, backdrop: String, large: Boolean, tall: Boolean })
const GROUNDS = {
  glow: 'bg-[radial-gradient(115%_65%_at_56%_24%,color-mix(in_oklab,var(--tint)_42%,#c9e2e0),color-mix(in_oklab,var(--tint)_38%,rgb(var(--shade)))_58%,rgb(var(--shade)))]',
  poster: 'bg-[rgb(var(--shade))]',
  plate: 'bg-[radial-gradient(100%_70%_at_50%_24%,#2d3331,#171a19_64%,#111312)]',
}
const FIGURES = { glow: ['object-cover object-top', 'left-1/2 bottom-0 h-[95%] w-auto max-w-none -translate-x-1/2 [mask-image:linear-gradient(90deg,transparent,#000_9%,#000_91%,transparent)]'], poster: ['object-cover object-[50%_4%]', 'object-cover object-[50%_4%]'],
  plate: ['object-cover object-top', 'inset-x-[4%] bottom-0 h-[92%] w-[92%] object-contain object-bottom @max-[26rem]:inset-0 @max-[26rem]:size-full @max-[26rem]:object-cover @max-[26rem]:object-top [mask-image:linear-gradient(90deg,transparent,#000_10%,#000_90%,transparent),linear-gradient(transparent,#000_9%)] [mask-composite:intersect]'] }
</script>
<template>
  <div aria-hidden="true" class="@container absolute inset-0 overflow-hidden" :class="GROUNDS[look]">
    <i v-if="large && look === 'plate'" class="absolute inset-0 bg-[linear-gradient(90deg,color-mix(in_oklab,var(--line)_5%,transparent)_1px,transparent_1px),linear-gradient(0deg,color-mix(in_oklab,var(--line)_5%,transparent)_1px,transparent_1px)] bg-size-[48px_48px]" />
    <Picture :candidates="scene" :eager="large" class="absolute inset-0 size-full object-cover object-[48%_10%]">
      <Picture v-if="look === 'glow' && backdrop" :candidates="[backdrop]" :eager="large" class="absolute inset-x-0 bottom-0 h-[77%] w-full object-cover object-bottom-right opacity-80 [mask-image:linear-gradient(transparent,#000_45%)]" />
      <Picture :candidates="figure" :eager="large" class="absolute" :class="large && look !== 'poster' ? FIGURES[look][1] : ['inset-0 size-full origin-bottom transition-transform duration-500 group-hover/role:scale-[1.04]', FIGURES[look][0]]">
        <template v-if="look === 'poster'">
          <Picture :candidates="[backdrop]" :eager="large" class="absolute inset-x-0 h-[36%] w-full object-cover opacity-55 [mask-image:linear-gradient(#000_50%,transparent)]" :class="tall ? 'top-[51%] md:top-[36%]' : 'top-[51%]'" />
          <b class="title absolute left-1/2 -translate-x-1/2 -translate-y-[78%] bg-[linear-gradient(100deg,#fff,color-mix(in_oklab,var(--tint)_70%,#fff)_70%,var(--tint))] bg-clip-text text-[30cqw] leading-none tracking-[-0.03em] whitespace-nowrap text-transparent opacity-85 before:content-['CHARACTERS']" :class="tall ? 'top-[51%] md:top-[36%]' : 'top-[51%]'" />
          <i class="absolute inset-x-0 h-0.5 bg-(--tint)" :class="tall ? 'top-[51%] md:top-[36%]' : 'top-[51%]'" />
        </template>
        <Picture :candidates="faces" :eager="large" class="absolute left-1/2 aspect-square -translate-x-1/2 object-cover [mask-image:linear-gradient(90deg,transparent,#000_9%,#000_91%,transparent),linear-gradient(transparent,#000_7%,#000_66%,transparent)] [mask-composite:intersect]" :class="large ? 'bottom-[6%] w-[82%]' : tall ? 'inset-y-0 h-full md:inset-y-auto md:top-[11%] md:h-[52%]' : 'top-[11%] w-[86%]'"><span v-if="look !== 'poster'" class="absolute inset-0 grid place-items-center pb-[24%] text-[34cqw] font-bold text-white/45">{{ [...name][0] }}</span></Picture>
      </Picture>
    </Picture>
  </div>
</template>

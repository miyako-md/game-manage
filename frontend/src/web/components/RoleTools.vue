<script setup>
import { SearchIcon } from '@lucide/vue'
import { InputGroup, InputGroupAddon, InputGroupInput } from '@/components/ui/input-group'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
/**
 * The row above a list of characters: search, one tray of choices with their own colours ([value, text, tint], a second
 * press clears it), then the menus and buttons of the page and how many are shown.
 */
defineProps({ label: { type: String, required: true }, placeholder: String, choicesLabel: String, choices: { type: Array, default: () => [] }, count: String })
const search = defineModel('search', { type: String }), choice = defineModel('choice', { type: String })
</script>
<template>
  <div class="flex flex-wrap items-center gap-2.5 pb-5 md:pb-6" role="search">
    <InputGroup class="max-sm:order-1 max-sm:min-w-44 max-sm:flex-1 sm:w-auto sm:min-w-48 sm:flex-[0_1_15rem]"><InputGroupAddon><SearchIcon aria-hidden="true" /></InputGroupAddon><InputGroupInput v-model="search" type="search" :aria-label="label" :placeholder="placeholder" autocomplete="off" /></InputGroup>
    <ToggleGroup v-if="choices.length > 1" type="single" class="max-sm:order-3" :model-value="choice" :aria-label="choicesLabel" @update:model-value="value => choice = value || ''">
      <ToggleGroupItem v-for="[value, text, tint] in choices" :key="value" :value="value" class="min-w-10 gap-1.5 px-2.5 max-sm:gap-1 max-sm:px-2 data-[state=on]:text-foreground data-[state=on]:[background:linear-gradient(var(--tint),var(--tint))_bottom/100%_2.5px_no-repeat,color-mix(in_oklab,var(--tint)_24%,var(--muted))]" :style="{ '--tint': tint || 'var(--line)' }"><i v-if="tint" class="size-2 rounded-full bg-(--tint)" aria-hidden="true" />{{ text }}</ToggleGroupItem>
    </ToggleGroup>
    <!-- One row that slides on a phone, so that the characters start early. -->
    <div class="slide flex items-center gap-2.5 max-sm:order-4 max-sm:-mx-4 max-sm:-my-1 max-sm:w-[calc(100%+2rem)] max-sm:overflow-x-auto max-sm:px-4 max-sm:py-1 max-sm:[scrollbar-width:none] sm:contents"><slot /></div>
    <p class="text-muted-foreground text-[13px] max-sm:order-2 sm:ml-auto" role="status">{{ count }}</p>
  </div>
</template>

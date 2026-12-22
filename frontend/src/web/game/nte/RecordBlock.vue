<script setup>
import { safeUrl } from '../../../calendar.js'
import Block from '@/components/Block.vue'
import OutLink from '@/components/OutLink.vue'
import Part from './Part.vue'
import { list, show } from './model.js'
</script>
<template>
  <Block title="社区名片">
    <Part v-slot="{ data }" cap="record" name="社区名片" :empty="payload => !list(payload.cards).length">
      <ul><li v-for="(card, index) in list(data.cards)" :key="index" class="border-b py-2.5 first:pt-1"><p class="font-medium [overflow-wrap:anywhere]">{{ show(card.nickname) }}<span class="text-muted-foreground font-normal">，{{ show(card.level) }} 级</span></p><p class="text-muted-foreground text-[13px]">{{ card.game_name || '异环' }} · {{ show(card.server_name) }} · UID {{ show(card.role_id) }}</p><OutLink v-if="safeUrl(card.url)" :href="safeUrl(card.url)" class="mt-1 text-[13px]">打开社区名片</OutLink></li></ul>
    </Part>
  </Block>
</template>

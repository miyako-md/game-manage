<script setup>
import Block from '@/components/Block.vue'
import BilibiliCollection from './BilibiliCollection.vue'
import BilibiliGrant from './BilibiliGrant.vue'
import GuideUpdates from './GuideUpdates.vue'
import QqGroups from './QqGroups.vue'
</script>
<template>
  <Block title="站点管理" note="仅管理员可见">
    <div class="grid items-start gap-x-10 gap-y-8 lg:grid-cols-2"><BilibiliGrant /><BilibiliCollection /><QqGroups /></div>
    <GuideUpdates class="mt-8" />
  </Block>
</template>

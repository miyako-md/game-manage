<script setup>
import SettingsPanel from '../SettingsPanel.vue'
import BilibiliCollection from './BilibiliCollection.vue'
import BilibiliGrant from './BilibiliGrant.vue'
import GuideUpdates from './GuideUpdates.vue'
import QqGroups from './QqGroups.vue'
</script>
<template>
  <SettingsPanel title="站点管理" note="仅管理员可见"><BilibiliGrant /><BilibiliCollection /><GuideUpdates /><QqGroups /></SettingsPanel>
</template>

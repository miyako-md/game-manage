<script setup>
import DrawPlanner from '@/tools/DrawPlanner.vue'
import CommunityBlock from './CommunityBlock.vue'
import LedgerBlock from './LedgerBlock.vue'
// Three sources that never feed each other: the reader's own plan, the community's recent totals, and the imported pulls.
</script>
<template><div class="flex flex-col gap-8"><DrawPlanner game="nte" /><CommunityBlock /><LedgerBlock /></div></template>

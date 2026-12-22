<script setup>
import { lazyPage } from '@/app/lazy-page.js'
import { useWorkspace } from '@/app/workspace.js'
import Grants from './Grants.vue'
import QqBinding from './QqBinding.vue'
import Sessions from './Sessions.vue'
import SklandConnect from './SklandConnect.vue'
const SiteAdmin = lazyPage(() => import('./admin/SiteAdmin.vue'))
const { isAdmin } = useWorkspace()
</script>
<template>
  <div class="flex flex-col gap-8"><h1 class="text-2xl font-semibold">账号与授权</h1><Grants /><SklandConnect /><div class="grid items-start gap-8 lg:grid-cols-2"><QqBinding /><Sessions /></div><SiteAdmin v-if="isAdmin" /></div>
</template>

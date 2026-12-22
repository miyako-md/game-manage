<script setup>
import { characterIcon, namedIcon, safeWuwaIcon } from '../../../wuwa-icons.js'
import GameIcon from './GameIcon.vue'
/** A team from a combat record. Records often hold only numbers, so names come from the reader's own roster. */
const props = defineProps({ team: { type: Array, required: true }, names: { type: Object, default: () => ({}) }, compact: Boolean })
const nameOf = role => role.role_name || role.name || props.names[role.role_id] || (role.role_id != null ? `角色 ${role.role_id}` : '未知角色')
const iconOf = role => safeWuwaIcon(role.role_icon_url) || characterIcon(role.role_id) || namedIcon('roles', nameOf(role))
</script>
<template>
  <p v-if="!team.length" class="text-muted-foreground text-[13px]">队伍未提供</p>
  <ul v-else class="flex flex-wrap" :class="compact ? 'gap-1' : 'gap-x-4 gap-y-1'"><li v-for="(role, index) in team" :key="index" class="flex items-center gap-1.5" :title="compact ? nameOf(role) : undefined"><GameIcon size="sm" :candidates="[iconOf(role)].filter(Boolean)" :name="nameOf(role)" /><span :class="compact && 'sr-only'">{{ nameOf(role) }}<span v-if="role.role_level != null && !compact" class="text-muted-foreground text-[13px]"> {{ role.role_level }} 级</span></span></li></ul>
</template>

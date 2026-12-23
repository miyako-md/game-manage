<script setup>
import { computed } from 'vue'
import { namedIcon, safeWuwaIcon } from '../../../wuwa-icons.js'
import RoleHead from '@/components/RoleHead.vue'
/** Level, chain and weapon of one character. Until its panel is read, what the roster knows stands there. */
const props = defineProps({ data: Object, role: Object, loading: Boolean })
const numbers = computed(() => [['等级', props.data?.role?.level ?? props.data?.level ?? props.role?.level], ['共鸣链', props.data?.role?.chain_unlock_num ?? props.role?.chain]])
const gear = computed(() => {
  const worn = props.data?.weapon_data, weapon = worn?.weapon
  if (!worn) return { label: '武器', name: props.role?.weapon || '未知', note: props.loading ? '正在读取' : props.data ? '来源没有提供装备的武器' : '' }
  return { label: '武器', name: weapon?.weapon_name || '名称未知', note: `${worn.level == null ? '等级未知' : `${worn.level} 级`}，谐振 ${worn.reson_level ?? '未知'}`, pictures: [safeWuwaIcon(weapon?.weapon_icon), namedIcon('weapons', weapon?.weapon_name)] }
})
</script>
<template><RoleHead :numbers="numbers" :gear="gear" /></template>

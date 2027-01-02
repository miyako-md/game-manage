<script setup>
import { computed } from 'vue'
import { Button } from '@/components/ui/button'
import Meter from '@/components/Meter.vue'
import { Input } from '@/components/ui/input'

const { vm } = defineProps({ vm: { type: Object, required: true } })
const fields = [
  ['goal', '目标抽数'], ['currency', vm.meta.currency], ['tickets', vm.meta.ticket],
  ['extra', vm.ak ? '十连寻访凭证' : '星轨通票'], ['income', '预计新增' + vm.meta.currency],
]
const currentGap = computed(() => vm.estimate && Math.max(0, vm.plan.goal - vm.estimate.available))
</script>
<template>
  <div class="grid min-w-0 items-start gap-5 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)]">
    <section class="panel min-w-0 p-5 md:p-6">
      <h2 class="title section-title text-xl">攒抽规划</h2>
      <p class="text-muted-foreground mt-2 text-sm leading-relaxed">
        每 {{ vm.meta.unit }} {{ vm.meta.currency }}可兑换 1 抽。{{ vm.ak ? '十连凭证按每张 10 抽计算。' : '活动池只计入星轨专票和星琼，星轨通票单列。' }}
      </p>
      <form class="mt-5 grid grid-cols-2 gap-x-3 gap-y-4 md:gap-x-5" @submit.prevent="!vm.demo && vm.profile && vm.savePlan()">
        <label class="col-span-2 grid min-w-0 gap-1.5 text-sm font-medium">目标名称
          <Input v-model="vm.plan.target" :disabled="vm.demo || !!vm.busy" placeholder="想要的角色或卡池" aria-label="目标名称" maxlength="40" />
        </label>
        <label v-for="[key, name] in fields" :key="key" class="grid min-w-0 gap-1.5 text-sm font-medium" :class="key === 'income' && 'col-span-2'">
          {{ name }}
          <Input v-model.number="vm.plan[key]" type="number" :aria-label="name" inputmode="numeric" required class="max-[374px]:px-1.5"
            :min="key === 'goal' ? 1 : 0" :max="100000000" step="1" :disabled="vm.demo || !!vm.busy" />
        </label>
        <div v-if="!vm.demo" class="col-span-2 flex flex-wrap items-center gap-3">
          <Button v-if="vm.profile" type="submit" :disabled="!vm.estimate || !!vm.busy" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85">保存规划</Button>
          <template v-else>
            <p class="text-muted-foreground text-sm">可先试算，导入记录后才能按 UID 保存。</p>
            <Button type="button" variant="outline" @click="vm.select('import')">去导入</Button>
          </template>
        </div>
      </form>
    </section>
    <section class="panel min-w-0 p-5 md:p-6" aria-live="polite">
      <h2 class="title section-title text-xl [overflow-wrap:anywhere]">{{ vm.plan.target.trim() || (vm.ak ? '寻访预算' : '活动跃迁预算') }}</h2>
      <template v-if="vm.estimate">
        <p class="text-muted-foreground mt-5 text-sm">当前可抽</p>
        <p class="mt-1 flex flex-wrap items-baseline gap-x-2">
          <b class="num text-5xl leading-none text-(--line-text)">{{ vm.estimate.available }}</b>
          <span class="text-muted-foreground text-sm">/ 目标 {{ vm.plan.goal }} 抽</span>
        </p>
        <div class="relative mt-4">
          <Meter :game="vm.game" :value="vm.estimate.future" :max="vm.plan.goal" label="计入预计收入" class="h-3 opacity-40" />
          <Meter :game="vm.game" :value="vm.estimate.available" :max="vm.plan.goal" label="当前进度" class="absolute inset-0 h-3 bg-transparent" />
        </div>
        <dl class="mt-5 divide-y">
          <div v-for="[name, value] in [['当前缺口', currentGap], ['计入收入后可抽', vm.estimate.future], ['预计缺口', vm.estimate.gap]]"
            :key="name" class="flex flex-wrap items-baseline justify-between gap-x-2 py-2.5">
            <dt class="text-muted-foreground text-sm">{{ name }}</dt>
            <dd class="text-sm"><b class="num mr-1 text-2xl">{{ value }}</b>抽</dd>
          </div>
          <div v-if="!vm.ak" class="flex items-baseline justify-between gap-2 py-2.5">
            <dt class="text-muted-foreground text-sm">常驻池可用通票</dt>
            <dd class="text-sm"><b class="num mr-1 text-2xl">{{ vm.plan.extra }}</b>张</dd>
          </div>
        </dl>
        <p class="bg-muted mt-3 rounded-lg px-4 py-3 text-sm leading-relaxed">
          {{ vm.estimate.missing ? '计入预计收入后，仍需 ' + vm.estimate.missing.toLocaleString() + ' ' + vm.meta.currency + '。' : '预计可以达到目标抽数。' }}
          <span class="text-muted-foreground">此处只按余额换算，抽数目标不代表必定获得目标角色。</span>
        </p>
      </template>
      <p v-else role="alert" class="text-destructive mt-4 text-sm">目标至少为 1 抽，数量和余额请填写非负整数。</p>
    </section>
  </div>
</template>

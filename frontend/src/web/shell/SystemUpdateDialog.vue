<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { CheckIcon } from '@lucide/vue'
import { canApplySystemUpdate, createSystemUpdateController, systemUpdateReason, systemUpdateStatus, updateIsRunning, updateIsVerified } from '../../system-update-controller.js'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Spinner } from '@/components/ui/spinner'
import OutLink from '@/components/OutLink.vue'
import { readAt } from '@/app/format.js'

const emit = defineEmits(['close'])
const controller = createSystemUpdateController(), { state } = controller
const target = ref('')
const short = sha => sha ? sha.slice(0, 7) : '未知'
const snapshot = computed(() => state.snapshot), latest = computed(() => snapshot.value?.latest)
const running = computed(() => updateIsRunning(snapshot.value)), verified = computed(() => updateIsVerified(state)), canApply = computed(() => canApplySystemUpdate(state))
const reason = computed(() => systemUpdateReason(snapshot.value?.unavailable_reason, snapshot.value?.branch))
const offered = computed(() => snapshot.value?.relation === 'ahead' && snapshot.value.can_apply === true)
const canCheck = computed(() => !state.operation && !state.uncertain && !running.value && !state.sessionEnded)
async function apply() {
  const sha = target.value
  target.value = ''
  if (sha && canApply.value) await controller.apply(sha)
}
function reload() { if (verified.value) location.reload() }
watch(() => [latest.value?.sha, state.sessionEnded], () => { target.value = '' })
onMounted(controller.start); onBeforeUnmount(controller.destroy)
</script>
<template>
  <Dialog :open="true" @update:open="open => { if (!open) emit('close') }">
    <DialogContent class="sm:max-w-lg">
      <DialogHeader><DialogTitle>系统更新</DialogTitle><DialogDescription>更新期间服务会短暂重启。</DialogDescription></DialogHeader>
      <dl class="grid grid-cols-[5rem_minmax(0,1fr)] gap-y-3">
        <dt class="text-muted-foreground">当前版本</dt><dd><code class="font-medium">{{ short(snapshot?.current?.sha) }}</code><span v-if="snapshot?.current?.dirty" class="text-muted-foreground ml-2">安装目录有本地修改</span></dd>
        <dt class="text-muted-foreground">最新版本</dt><dd class="[overflow-wrap:anywhere]"><template v-if="latest"><OutLink :href="`https://github.com/miyako-md/game-manage/commit/${latest.sha}`"><code class="font-medium">{{ short(latest.sha) }}</code></OutLink><p v-if="latest.message" class="mt-1">{{ latest.message }}</p><p class="text-muted-foreground text-[13px]">{{ readAt(latest.committed_at, Date.now()) }}</p></template><template v-else>尚未检查</template></dd>
      </dl>
      <div class="bg-muted flex items-center gap-2.5 rounded-md px-3 py-2.5"><Spinner v-if="running || state.operation" /><CheckIcon v-else-if="verified && !offered" class="text-ok size-4" aria-hidden="true" /><p role="status">{{ systemUpdateStatus(state) }}</p></div>
      <p v-if="state.error && !state.connectionLost" role="alert" class="text-destructive">{{ state.error }}</p>
      <p v-if="reason && !running && !verified && !state.uncertain" class="text-muted-foreground">{{ reason }}</p>
      <p v-if="snapshot?.job" class="text-muted-foreground">最近一次更新的目标是 <code>{{ short(snapshot.job.target_sha) }}</code><template v-if="snapshot.job.error_code">：{{ systemUpdateReason(snapshot.job.error_code, snapshot.branch) }}</template></p>
      <section v-if="target" class="rounded-md border p-3" aria-label="确认更新"><p class="font-medium">更新到 <code>{{ short(target) }}</code>？</p><p class="text-muted-foreground">请先保存正在编辑的内容。</p><div class="mt-3 flex gap-2"><Button size="sm" :disabled="!canApply" @click="apply">确认更新</Button><Button size="sm" variant="outline" @click="target = ''">暂不更新</Button></div></section>
      <DialogFooter>
        <Button v-if="state.timedOut || state.readFailed" variant="outline" :disabled="!!state.operation || state.sessionEnded" @click="controller.retryStatus">重新读取状态</Button>
        <Button variant="outline" :disabled="!canCheck" @click="controller.check">{{ state.operation === 'checking' ? '正在检查' : '检查更新' }}</Button>
        <Button v-if="offered && !target" :disabled="!canApply" @click="target = latest.sha">更新到此版本</Button>
        <Button v-if="verified && !offered" @click="reload">刷新页面</Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>

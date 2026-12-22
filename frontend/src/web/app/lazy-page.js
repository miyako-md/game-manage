import { defineAsyncComponent, h } from 'vue'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'

// A failed download does not prove that a release changed the page, so the reader decides to reload.
const Failed = { inheritAttrs: false, render: () => h('div', { class: 'flex flex-col items-start gap-3 py-10', role: 'alert' }, [
  h('p', '页面加载失败，请刷新页面后重试。'), h(Button, { variant: 'outline', onClick: () => location.reload() }, () => '刷新页面')]) }
const Loading = { inheritAttrs: false, render: () => h('div', { class: 'flex flex-col gap-4 py-2', role: 'status' }, [
  h('span', { class: 'sr-only' }, '正在加载页面'), h(Skeleton, { class: 'h-9 w-48' }), h(Skeleton, { class: 'h-40 w-full' }), h(Skeleton, { class: 'h-64 w-full' })]) }

export const lazyPage = loader => defineAsyncComponent({ loader, loadingComponent: Loading, errorComponent: Failed, delay: 200, timeout: 15000 })

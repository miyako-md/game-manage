import { reactive } from 'vue'

/** The question on screen; ConfirmDialog.vue shows it. One at a time. */
export const question = reactive({ open: false, title: '', text: '', action: '' })
let answer = null

/** Resolves to true when the reader confirms: if (await confirm({ title, text, action })) … */
export function confirm({ title, text, action }) {
  answer?.(false)
  Object.assign(question, { open: true, title, text, action })
  return new Promise(resolve => { answer = resolve })
}
export function settleQuestion(agreed) {
  question.open = false
  answer?.(agreed); answer = null
}

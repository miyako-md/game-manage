<script setup>
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog'
import { question, settleQuestion } from '@/app/confirm.js'
</script>
<template>
  <AlertDialog :open="question.open" @update:open="open => { if (!open) settleQuestion(false) }">
    <AlertDialogContent>
      <AlertDialogHeader><AlertDialogTitle>{{ question.title }}</AlertDialogTitle><AlertDialogDescription>{{ question.text }}</AlertDialogDescription></AlertDialogHeader>
      <AlertDialogFooter><AlertDialogCancel>取消</AlertDialogCancel><AlertDialogAction variant="destructive" @click="settleQuestion(true)">{{ question.action }}</AlertDialogAction></AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
</template>

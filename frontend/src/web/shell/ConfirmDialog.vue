<script setup>
import { AlertDialog, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { question, settleQuestion } from '@/app/confirm.js'
</script>
<template>
  <AlertDialog :open="question.open" @update:open="open => { if (!open) settleQuestion(false) }">
    <AlertDialogContent>
      <AlertDialogHeader><AlertDialogTitle>{{ question.title }}</AlertDialogTitle><AlertDialogDescription>{{ question.text }}</AlertDialogDescription></AlertDialogHeader>
      <!-- A plain button: AlertDialogAction reports the dialog as closed first, which would count as a no. -->
      <AlertDialogFooter><AlertDialogCancel>取消</AlertDialogCancel><Button variant="destructive" @click="settleQuestion(true)">{{ question.action }}</Button></AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
</template>

<template>
  <UEmpty class="flex-1" variant="naked" icon="i-lucide-users" title="Виберіть пацієнта зі списку" description="або додайте нового">
    <template #actions>
      <PatientAdd/>
    </template>
  </UEmpty>
</template>

<script lang="ts" setup>
definePageMeta({
  layout: 'patientlist',
  title: 'Пацієнти',
  resource: 'patients'
})
</script>

<template>
  <UEmpty class="flex-1" variant="naked" icon="i-lucide-stethoscope" title="Виберіть лікаря зі списку" description="або додайте нового">
    <template #actions>
      <DoctorAdd/>
    </template>
  </UEmpty>
</template>

<script lang="ts" setup>
definePageMeta({
  layout: 'doctorlist',
  title: 'Лікарі',
  resource: 'doctors'
})
</script>

<template>
  <ItemAddModal title="Додати відділення" url="/api/v1/departments/" schema="DepartmentCreate" :button="{label:'Додати відділення'}" resource="departments" :required="['name']" @added="added">
    <template #form="{formState}">
      <UFormField label="Назва" name="name" required>
        <UInput v-model="formState.name" class="w-full"/>
      </UFormField>
      <UFormField label="Опис" name="description">
        <UTextarea v-model="formState.description" class="w-full"/>
      </UFormField>
      <UFormField label="Контактний телефон" name="contact_phone">
        <UInput v-model="formState.contact_phone" class="w-full"/>
      </UFormField>
    </template>
  </ItemAddModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';


const emit = defineEmits(['added'])
const added = (row: components["schemas"]["DepartmentRead"]) => {
  emit('added', row)
}
</script>

<script setup lang="ts">
import type { components } from '#open-fetch-schemas/backend'

const form = defineModel<Partial<components['schemas']['TenantAdmin']>>({required: true})
</script>

<template>
  <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <UFormField name="last_name" label="Прізвище" required><UInput v-model="form.last_name" class="w-full"/></UFormField>
    <UFormField name="first_name" label="Ім'я" required><UInput v-model="form.first_name" class="w-full"/></UFormField>
    <UFormField name="middle_name" label="По батькові"><UInput v-model="form.middle_name" class="w-full"/></UFormField>
    <UFormField name="birth_data" label="Дата народження" required><UIDatePicker v-model="form.birth_data"/></UFormField>
    <UFormField name="gender" label="Стать" required><UIGenderPicker v-model="form.gender"/></UFormField>
    <UFormField name="phone_number" label="Телефон" required><UInput v-model="form.phone_number" type="tel" placeholder="+380…" class="w-full"/></UFormField>
    <UFormField name="email" label="Email" required><UInput v-model="form.email" type="email" class="w-full"/></UFormField>
    <UFormField name="password" label="Пароль" required help="Щонайменше 8 символів"><UInput v-model="form.password" autocomplete="off" class="w-full"/></UFormField>
  </div>
</template>

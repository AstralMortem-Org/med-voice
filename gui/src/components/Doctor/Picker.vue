<script setup lang="ts">
const model = defineModel<string>()
model.value ||= useAuthStore().user.doctor_id
</script>

<template>
    <UIPersonPicker v-model="model" resource="doctors" placeholder="Почніть вводити прізвище"/>
</template>

<template>
  <!-- Plain HTML and fixed colours: this is rendered into a PDF, outside the app and its theme. -->
  <div style="width: 560px; padding: 16px; font-family: Roboto; font-size: 11px; line-height: 1.5; color: #111827; background: #ffffff">
    <h1 style="font-size: 16px; text-align: center; margin-bottom: 12px">Медичний звіт за {{ formatDateTime(record.examination_date) }}</h1>
    <p style="margin-bottom: 12px">Відділення: {{ record.department.name }}</p>
    <div style="display: flex; gap: 12px; margin-bottom: 12px">
      <div style="flex: 1; border: 1px solid #9ca3af; border-radius: 6px; padding: 10px">
        <h2 style="font-size: 13px; margin-bottom: 6px">Лікар</h2>
        <p>{{ record.doctor.last_name }} {{ record.doctor.first_name }} {{ record.doctor.middle_name }}</p>
        <p>Посада: {{ record.doctor.specialization }}</p>
        <p>Телефон: {{ record.doctor.phone_number }}</p>
        <p>Email: {{ record.doctor.email }}</p>
      </div>
      <div style="flex: 1; border: 1px solid #9ca3af; border-radius: 6px; padding: 10px">
        <h2 style="font-size: 13px; margin-bottom: 6px">Пацієнт</h2>
        <p>{{ record.patient.last_name }} {{ record.patient.first_name }} {{ record.patient.middle_name }}</p>
        <p>Дата народження: {{ formatDate(record.patient.birth_data) }} ({{ getAge(record.patient.birth_data) }})</p>
        <p>Телефон: {{ record.patient.phone_number }}</p>
        <p v-if="record.patient.email">Email: {{ record.patient.email }}</p>
      </div>
    </div>
    <h2 style="font-size: 13px; margin-bottom: 6px">Транскрипції</h2>
    <div v-for="transcription in record.transcriptions" :key="transcription.transcription_id" style="margin-bottom: 12px">
      <p style="border-bottom: 1px solid #9ca3af; margin-bottom: 4px">Запис від {{ formatDateTime(transcription.created_at) }}</p>
      <p style="white-space: pre-line">{{ transcription.transcription_text }}</p>
    </div>
  </div>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';

defineProps<{record: components["schemas"]["MedRecordDetailRead"]}>()
</script>

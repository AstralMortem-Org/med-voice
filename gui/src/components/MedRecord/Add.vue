<template>
  <ItemAddModal title="Додати медичний запис" url="/api/v1/med-records/" schema="MedRecordCreate" resource="medical_records" :required="['patient_id', 'doctor_id', 'department_id', 'examination_date']" :button="{label:'Новий запис'}" @added="added">
    <template #form="{formState}">
      <UFormField label="Пацієнт" required name="patient_id">
          <PatientPicker v-model="formState.patient_id" class="w-full"/>
      </UFormField>
      <UFormField label="Лікар" required name="doctor_id">
        <DoctorPicker v-model="formState.doctor_id" class="w-full"/>
      </UFormField>
      <UFormField label="Відділення" required name="department_id">
          <DepartmentPicker v-model="formState.department_id" own/>
      </UFormField>
      <UFormField label="Дата прийому" required name="examination_date">
          <UIDatePicker v-model="formState.examination_date" time/>
      </UFormField>
    </template>
  </ItemAddModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';


const emit = defineEmits(['added'])
const added = (row: components["schemas"]["MedRecordDetailRead"]) => {
  emit('added', row)
  navigateTo('/records/' + row.record_id)
}



</script>

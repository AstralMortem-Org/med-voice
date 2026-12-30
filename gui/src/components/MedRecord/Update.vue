<template>
  <ItemUpdateModal :title="'Оновити запис за ' + data" resource="medical_records" url="/api/v1/med-records/{record_id}" :path="{record_id: $props.record.record_id}" :item="$props.record" schema="MedRecordUpdate" :required="['patient_id', 'department_id', 'examination_date']" @updated="updated">
    <template #form="{formState}">
      <UFormField label="Пацієнт" required name="patient_id">
          <PatientPicker v-model="formState.patient_id" class="w-full"/>
      </UFormField>
      <UFormField label="Відділення" required name="department_id">
          <DepartmentPicker v-model="formState.department_id" class="w-full"/>
      </UFormField>
      <UFormField label="Дата прийому" required name="examination_date">
          <UIDatePicker v-model="formState.examination_date" time/>
      </UFormField>
    </template>
  </ItemUpdateModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';
const emit = defineEmits(['updated'])

const updated = (row: components["schemas"]["MedRecordDetailRead"]) => {
  emit('updated', row)
}

const props = defineProps({
  record: {
    type: {} as PropType<components["schemas"]["MedRecordRead"]>,
    required: true
  }
})

const data = computed(() => formatDateTime(props.record.examination_date))

</script>

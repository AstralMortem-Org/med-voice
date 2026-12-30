<template>
    <ItemUpdateModal :title="'Оновити пацієнта ' + name" url="/api/v1/patients/{patient_id}" resource="patients" :path="{patient_id: $props.patient.patient_id}" :item="$props.patient" schema="PatientUpdate" :required="['last_name', 'first_name', 'middle_name', 'birth_data', 'gender', 'phone_number', 'address']" @updated="updated">
      <template #form="{formState}">
        <PatientFields :model-value="formState"/>

      </template>
    </ItemUpdateModal>
  </template>
  
  <script lang="ts" setup>
  import type { components } from '#open-fetch-schemas/backend';
  const emit = defineEmits(['updated'])
  
  const updated = (row: components["schemas"]["DepartmentDetailRead"]) => {
    emit('updated', row)
  }
  
  const props = defineProps({
    patient: {
      type: {} as PropType<components["schemas"]["PatientRead"]>,
      required: true
    }
  })
  
  const name = computed(()=> `${props.patient.last_name} ${props.patient.first_name} ${props.patient.middle_name}`)
  
  </script>

<template>
  <ItemAddModal title="Додати пацієнта" url="/api/v1/patients/" schema="PatientCreate" :button="{label:'Додати пацієнта'}" resource="patients" :required="['last_name', 'first_name', 'middle_name', 'birth_data', 'gender', 'phone_number', 'address']" @added="added">
    <template #form="{formState}">
        <PatientFields :model-value="formState"/>
    </template>
  </ItemAddModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';


const emit = defineEmits(['added'])
const added = (row: components["schemas"]["PatientDetailRead"]) => {
  emit('added', row)
  navigateTo('/patients/' + row.patient_id)
}



</script>

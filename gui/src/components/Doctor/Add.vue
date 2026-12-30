<template>
  <ItemAddModal title="Додати лікаря" url="/api/v1/doctors/" schema="DoctorCreate" :button="{label:'Додати лікаря'}" resource="doctors" :required="['last_name', 'first_name', 'middle_name', 'birth_data', 'gender', 'phone_number', 'email', 'specialization', 'password']" @added="added">
    <template #form="{formState}">
        <DoctorFields :model-value="formState" is-new/>
    </template>
  </ItemAddModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';


const emit = defineEmits(['added'])
const added = (row: components["schemas"]["DoctorDetailRead"]) => {
  emit('added', row)
  navigateTo('/doctors/' + row.doctor_id)
}



</script>

<template>
    <ItemUpdateModal :title="'Оновити лікаря ' + name" url="/api/v1/doctors/{doctor_id}" :path="{doctor_id: $props.doctor.doctor_id}" resource="doctors" :item="item" schema="DoctorUpdate" :required="['last_name', 'first_name', 'middle_name', 'birth_data', 'gender', 'phone_number', 'email', 'specialization']" @updated="updated">
      <template #form="{formState}">
        <DoctorFields :model-value="formState"/>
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
    doctor: {
      type: {} as PropType<components["schemas"]["DoctorDetailRead"]>,
      required: true
    }
  })
  
  // The server sends nested objects but expects ids back.
  const item = computed(() => {
    const {department, role, patients: _, ...doctor} = props.doctor
    return {...doctor, department_id: department?.department_id, role_id: role?.role_id}
  })

  const name = computed(()=> `${props.doctor.last_name} ${props.doctor.first_name} ${props.doctor.middle_name}`)
  
  </script>

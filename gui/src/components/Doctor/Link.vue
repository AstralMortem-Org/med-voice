<template>
    <ULink :to="`/doctors/${doctor.doctor_id}`" class="w-fit block">
        <UUser :name="`${doctor.last_name} ${doctor.first_name} ${doctor.middle_name}`" :description="doctor.phone_number" :avatar="{alt: `${doctor.last_name} ${doctor.first_name}`}"/>
    </ULink>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';
import type { PropType } from 'vue';

defineProps({
  doctor:{
    type: {} as PropType<components["schemas"]["DoctorRead"]>,
    required: true
  }
})
</script>

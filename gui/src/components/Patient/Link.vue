<script setup lang="ts">
import type { components } from '#open-fetch-schemas/backend';



defineProps({
    patient: {
        type: Object as PropType<components["schemas"]["PatientRead"]>,
        required: true
    }
})

</script>

<template>
    <ULink :to="`/patients/${patient.patient_id}`" class="w-fit block">
        <UUser :name="`${patient.last_name} ${patient.first_name} ${patient.middle_name}`" :description="patient.phone_number" :avatar="{alt: `${patient.last_name} ${patient.first_name}`}"/>
    </ULink>
</template>

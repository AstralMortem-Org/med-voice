<script setup lang="ts">
import type { components } from '#open-fetch-schemas/backend';
import type { PropType } from 'vue';


defineProps({
    item: {
        type: Object as PropType<components["schemas"]["PatientRead"]>,
        required: true
    }
})

</script>

<template>
    <ULink class="rounded-md p-3 hover:bg-elevated" :to="`/patients/${item.patient_id}`" active-class="bg-primary/10 ring ring-primary/25">
        <UUser :name="`${item.last_name} ${item.first_name}`" :description="item.phone_number" :avatar="{alt: `${item.last_name} ${item.first_name}`}"/>
    </ULink>
</template>
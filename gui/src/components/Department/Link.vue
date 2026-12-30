<template>
  <ULink class="w-fit hover:underline text-default" :to="`/departments/${$props.department.department_id}`">{{ $props.department.name }}</ULink>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';
import type { PropType } from 'vue';

defineProps({
  department: {
    type: {} as PropType<components["schemas"]["DepartmentRead"]>,
    required: true
  }
})
</script>

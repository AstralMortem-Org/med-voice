<script setup lang="ts">
defineProps({
  label: {
    type: String,
    required: true
  }
})
</script>

<template>
<div class="flex flex-col gap-1 font-medium text-highlighted items-start">
  <p class="text-muted text-sm font-normal">{{label}}</p>
  <slot/>
</div>
</template>

<script setup lang="ts">
const model = defineModel<string>()
</script>

<template>
    <UIPersonPicker v-model="model" resource="patients" placeholder="Почніть вводити прізвище"/>
</template>

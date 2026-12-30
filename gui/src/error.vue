<script setup lang="ts">
import { uk } from '@nuxt/ui/locale'
import type { NuxtError } from '#app'

defineProps<{error: NuxtError}>()
</script>

<template>
  <UApp :locale="uk">
    <UError :error="error" :clear="{label: 'На головну'}"/>
  </UApp>
</template>

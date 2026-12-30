<script setup lang="ts">
import { uk } from '@nuxt/ui/locale'
</script>

<template>
  <UApp :locale="uk">
    <NuxtLoadingIndicator color="var(--ui-primary)" />
    <NuxtLayout>
      <NuxtPage/>
    </NuxtLayout>
  </UApp>
</template>

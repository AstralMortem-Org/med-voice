<script setup lang="ts">
const route = useRoute()
const router = useRouter()
</script>

<template>
  <UDashboardNavbar :title="route.meta.title as string">
    <template #leading>
      <UDashboardSidebarCollapse/>
      <UTooltip v-if="route.params.id" text="Назад">
        <UButton icon="i-lucide-arrow-left" color="neutral" variant="ghost" aria-label="Назад" @click="router.back()"/>
      </UTooltip>
    </template>
    <template #right>
      <UColorModeButton/>
    </template>
  </UDashboardNavbar>
</template>

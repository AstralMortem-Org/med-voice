<template>
  <UDashboardGroup unit="rem">
    <UDashboardSidebar collapsible :ui="{footer: 'border-t border-default'}">
      <template #header="{collapsed}">
        <NuxtLink to="/" class="flex items-center gap-2 font-bold text-lg text-highlighted">
          <UIcon name="i-lucide-audio-lines" class="size-6 text-primary shrink-0"/>
          <span v-if="!collapsed">MedVoice</span>
          <span v-else class="sr-only">MedVoice</span>
        </NuxtLink>
      </template>
      <template #default="{collapsed}">
        <UNavigationMenu :items="links" :collapsed="collapsed" orientation="vertical" tooltip highlight/>
      </template>
      <template #footer="{collapsed}">
        <NavUserMenu :collapsed="collapsed"/>
      </template>
    </UDashboardSidebar>
    <slot name="aside"/>
    <UDashboardPanel>
      <template #header>
        <NavTopBar/>
      </template>
      <template #body>
        <slot/>
      </template>
    </UDashboardPanel>
  </UDashboardGroup>
</template>

<script lang="ts" setup>
const authStore = useAuthStore()

const links = computed(() => [
  { label: 'Календар', icon: 'i-lucide-calendar-days', to: '/', exact: true },
  { label: 'Мед. записи', icon: 'i-lucide-clipboard-list', to: '/records', resource: 'medical_records' },
  { label: 'Пацієнти', icon: 'i-lucide-users', to: '/patients', resource: 'patients' },
  { label: 'Лікарі', icon: 'i-lucide-stethoscope', to: '/doctors', resource: 'doctors' },
  { label: 'Відділення', icon: 'i-lucide-building-2', to: '/departments', resource: 'departments' },
  { label: 'Безпека', icon: 'i-lucide-shield-check', to: '/rbac', resource: 'roles' },
  { label: 'Розпізнавання', icon: 'i-lucide-mic', to: '/models', resource: 'models', action: 'update' }
].filter(link => authStore.hasAccess(link.action ?? 'retrieve', link.resource)))
</script>

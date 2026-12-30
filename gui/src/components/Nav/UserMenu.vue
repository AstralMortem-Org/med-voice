<script setup lang="ts">
defineProps<{collapsed?: boolean}>()

const authStore = useAuthStore()
const {user} = storeToRefs(authStore)

const name = computed(() => `${user.value.last_name} ${user.value.first_name}`)
const items = computed(() => [[{
    label: 'Профіль',
    icon: 'i-lucide-user',
    to: '/doctors/' + user.value.doctor_id
}], [{
    label: 'Вихід',
    icon: 'i-lucide-log-out',
    color: 'error' as const,
    onSelect: () => authStore.logout()
}]])
</script>

<template>
  <UDropdownMenu v-if="authStore.isAuthenticated" :items="items" :content="{side: 'top', align: 'start'}">
    <UButton color="neutral" variant="ghost" class="w-full" :square="collapsed" aria-label="Меню користувача">
      <UUser :avatar="{alt: name}" :name="collapsed ? undefined : name" :description="collapsed ? undefined : user.specialization" size="sm" class="text-left min-w-0"/>
    </UButton>
  </UDropdownMenu>
</template>

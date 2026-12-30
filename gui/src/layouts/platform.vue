<template>
  <div class="min-h-screen bg-muted">
    <header class="bg-default border-b border-default">
      <UContainer class="flex items-center justify-between h-16">
        <NuxtLink to="/platform" class="flex items-center gap-2 font-bold text-lg text-highlighted">
          <UIcon name="i-lucide-audio-lines" class="size-6 text-primary"/>
          MedVoice
          <UBadge label="Керування" color="neutral" variant="subtle"/>
        </NuxtLink>
        <div class="flex items-center gap-2">
          <UColorModeButton/>
          <UButton label="Вихід" icon="i-lucide-log-out" color="neutral" variant="ghost" @click="logout"/>
        </div>
      </UContainer>
    </header>
    <UContainer class="py-6">
      <slot/>
    </UContainer>
  </div>
</template>

<script lang="ts" setup>
const logout = () => {
  useAuthToken().value = ''
  return navigateTo('/platform/login')
}
</script>

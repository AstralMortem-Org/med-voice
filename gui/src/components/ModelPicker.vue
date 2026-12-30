<script setup lang="ts">
import { useIntervalFn } from '@vueuse/core'

// The clinic's own address, or a clinic's address in the admin panel.
const props = withDefaults(defineProps<{url?: string}>(), {url: '/api/v1/asr/'})
const url = props.url as '/api/v1/asr/'

const {$backend} = useNuxtApp()
const {data, refresh, error} = await useAsyncData(`asr-models-${url}`, async () => {
  const [status, models] = await Promise.all([$backend(url), $backend(`${url}models` as '/api/v1/asr/models')])
  return {status, models}
})
useIntervalFn(() => data.value?.status.pending && refresh(), 1000)

const size = (bytes: number) => bytes ? ` · ${(bytes / 1e9).toLocaleString('uk', {maximumFractionDigits: 1})} ГБ` : ''

const select = async (name: string) => {
  try{
    await $backend(url, {method: 'PUT', body: {name}})
  }catch(e){
    backendError(e)
  }
  await refresh()
}
</script>

<template>
  <div class="space-y-4 max-w-3xl">
    <p class="text-muted">Одна модель працює для всіх лікарів клініки. Поки нова завантажується, попередня продовжує працювати.</p>
    <UAlert v-if="error" color="error" variant="subtle" icon="i-lucide-circle-alert" title="Не вдалося отримати список моделей"/>
    <UAlert v-if="data?.status.error" color="error" variant="subtle" icon="i-lucide-circle-alert" :title="data.status.error"/>
    <UCard v-for="model in data?.models" :key="model.name">
      <div class="flex items-center justify-between gap-4">
        <div class="min-w-0">
          <h2 class="font-semibold text-highlighted">{{ model.label }}</h2>
          <p class="text-sm text-muted">{{ model.description }}{{ size(model.size) }}</p>
        </div>
        <UBadge v-if="data?.status.active === model.name" label="Використовується" color="success" variant="subtle" class="shrink-0"/>
        <UButton
          v-else class="shrink-0" color="neutral" variant="outline"
          :icon="model.is_downloaded ? 'i-lucide-check' : 'i-lucide-download'"
          :label="model.is_downloaded ? 'Використовувати' : 'Завантажити'"
          :loading="data?.status.pending === model.name" :disabled="!!data?.status.pending"
          @click="select(model.name)"
        />
      </div>
      <UProgress v-if="typeof model.progress === 'number'" :model-value="model.progress" status class="mt-3" :aria-label="`Завантаження ${model.label}`"/>
    </UCard>
  </div>
</template>

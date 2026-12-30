<script setup lang="ts">
import type { components } from '#open-fetch-schemas/backend'

type Total = {requests: number, failed: number, minutes: number, tokens: number, cost: number}
const props = defineProps<{total: Total, report?: components['schemas']['UsageReport'], failed: boolean}>()
const days = defineModel<number>('days', {required: true})

const periods = [{label: '7 днів', value: 7}, {label: '30 днів', value: 30}, {label: '90 днів', value: 90}]
const figures = computed(() => [
  {label: 'Запити', value: formatNumber(props.total.requests)},
  {label: 'З помилкою', value: formatNumber(props.total.failed)},
  {label: 'Розпізнано, хв', value: formatNumber(props.total.minutes)},
  {label: 'Токени підсумків', value: formatNumber(props.total.tokens)},
  {label: 'Вартість', value: formatCost(props.total.cost)}
])
</script>

<template>
  <UCard>
    <div class="flex items-center justify-between gap-2 mb-4">
      <h2 class="font-semibold text-highlighted">Використання</h2>
      <USelect v-model="days" :items="periods" aria-label="Період"/>
    </div>
    <UAlert v-if="failed" color="warning" variant="subtle" icon="i-lucide-circle-alert" title="Статистика Langfuse тимчасово недоступна"/>
    <UAlert v-else-if="report && !report.is_enabled" color="neutral" variant="subtle" icon="i-lucide-info" title="Langfuse не налаштовано" description="Задайте LANGFUSE_URL і ключі у файлі .env сервера."/>
    <dl v-else class="grid grid-cols-2 sm:grid-cols-5 gap-4">
      <div v-for="figure in figures" :key="figure.label">
        <dt class="text-sm text-muted">{{ figure.label }}</dt>
        <dd class="text-xl font-semibold text-highlighted">{{ figure.value }}</dd>
      </div>
    </dl>
    <slot/>
  </UCard>
</template>

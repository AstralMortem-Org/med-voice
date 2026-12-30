<script setup lang="ts">
import type { TableColumn, TableRow } from '@nuxt/ui'
import type { components } from '#open-fetch-schemas/backend'

type Clinic = components['schemas']['ClinicRead']

definePageMeta({
  layout: 'platform'
})

const showError = usePanelError()
const {data: clinics, error, status} = await useBackend('/api/v1/platform/clinics/', {cache: 'no-store', lazy: true})
watch(error, () => error.value && showError(error.value), {immediate: true})
const {data: report, error: usageError, days, total} = await useUsage()

const rows = computed(() => clinics.value?.map(clinic => ({...clinic, usage: total(clinic.slug)})) ?? [])

const columns: TableColumn<Clinic & {usage: ReturnType<typeof total>}>[] = [
  {accessorKey: 'name', header: 'Клініка'},
  {accessorKey: 'is_active', header: 'Стан'},
  {accessorKey: 'asr_model', header: 'Модель', cell: ({row}) => row.original.asr_model ?? '—'},
  {id: 'doctors', header: 'Персонал', cell: ({row}) => formatNumber(row.original.statistics.doctors)},
  {id: 'patients', header: 'Пацієнти', cell: ({row}) => formatNumber(row.original.statistics.patients)},
  {id: 'records', header: 'Мед. записи', cell: ({row}) => formatNumber(row.original.statistics.records)},
  {id: 'requests', header: 'Запити', cell: ({row}) => formatNumber(row.original.usage.requests)},
  {id: 'minutes', header: 'Розпізнано, хв', cell: ({row}) => formatNumber(row.original.usage.minutes)},
  {id: 'cost', header: 'Вартість', cell: ({row}) => formatCost(row.original.usage.cost)}
]
const open = (_: Event, row: TableRow<Clinic>) => navigateTo(`/platform/${row.original.tenant_id}`)
</script>

<template>
  <div class="space-y-6">
    <PlatformUsageBar v-model:days="days" :total="total()" :report="report ?? undefined" :failed="!!usageError"/>
    <UCard :ui="{body: 'p-0 sm:p-0 overflow-x-auto'}">
      <template #header>
        <div class="flex items-center justify-between gap-2">
          <h1 class="font-semibold text-highlighted">Клініки <UBadge :label="rows.length" color="neutral" variant="subtle" size="sm"/></h1>
          <PlatformAddClinic/>
        </div>
      </template>
      <UTable :data="rows" :columns="columns" :loading="status === 'pending'" :ui="{tr: 'cursor-pointer'}" :on-select="open as never">
        <template #name-cell="{row}">
          <NuxtLink :to="`/platform/${row.original.tenant_id}`" class="font-medium text-highlighted">{{ row.original.name }}</NuxtLink>
          <p class="text-sm text-muted">{{ row.original.slug }}</p>
        </template>
        <template #is_active-cell="{row}">
          <UBadge :label="row.original.is_active ? 'Працює' : 'Призупинено'" :color="row.original.is_active ? 'success' : 'warning'" variant="subtle"/>
        </template>
        <template #empty>
          <UEmpty variant="naked" icon="i-lucide-inbox" title="Ще немає жодної клініки"/>
        </template>
      </UTable>
    </UCard>
  </div>
</template>

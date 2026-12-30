<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { components } from '#open-fetch-schemas/backend'

definePageMeta({
  layout: 'platform'
})

const id = useRoute().params.id as string
const {$backend} = useNuxtApp()
const showError = usePanelError()
// Its own key: the list's cached answer does not have a clinic that was just created.
const {data: clinics, error, refresh} = await useBackend('/api/v1/platform/clinics/', {key: `clinic-${id}`, cache: 'no-store'})
watch(error, () => error.value && showError(error.value), {immediate: true})
const clinic = computed(() => clinics.value?.find(item => item.tenant_id === id))
const {data: report, error: usageError, days, total} = await useUsage()

const address = computed(() => `${window.location.protocol}//${clinic.value?.slug}.${window.location.host.replace(/^admin\./, '')}`)
const figures = computed(() => clinic.value && [
  {label: 'Персонал', value: formatNumber(clinic.value.statistics.doctors)},
  {label: 'Пацієнти', value: formatNumber(clinic.value.statistics.patients)},
  {label: 'Мед. записи', value: formatNumber(clinic.value.statistics.records)},
  {label: 'Записи аудіо, хв', value: formatNumber(Math.round(clinic.value.statistics.audio_seconds / 60))},
  {label: 'Останній мед. запис', value: clinic.value.statistics.last_record_at ? new Date(clinic.value.statistics.last_record_at).toLocaleDateString('uk') : '—'}
])

const usageRows = computed(() => report.value?.items.filter(item => item.clinic === clinic.value?.slug) ?? [])
const usageColumns: TableColumn<components['schemas']['UsageRead']>[] = [
  {accessorKey: 'name', header: 'Запит', cell: ({row}) => row.original.name === 'transcription' ? 'Розпізнавання' : 'Підсумок'},
  {accessorKey: 'model', header: 'Модель'},
  {accessorKey: 'requests', header: 'Кількість', cell: ({row}) => formatNumber(row.original.requests)},
  {accessorKey: 'failed', header: 'З помилкою', cell: ({row}) => formatNumber(row.original.failed)},
  {accessorKey: 'input', header: 'Обсяг', cell: ({row}) => row.original.name === 'transcription' ? `${formatNumber(Math.round(row.original.input / 60))} хв` : `${formatNumber(row.original.input + row.original.output)} токенів`},
  {accessorKey: 'cost', header: 'Вартість', cell: ({row}) => formatCost(row.original.cost)}
]

const name = ref(clinic.value?.name ?? '')
const isSaving = ref(false)
const isSuspending = ref(false)
const update = async (body: components['schemas']['ClinicUpdate']) => {
  isSaving.value = true
  try{
    await $backend('/api/v1/platform/clinics/{tenant_id}', {method: 'PATCH', path: {tenant_id: id}, body})
    await refresh()
    isSuspending.value = false
  }catch(e){
    await showError(e)
  }finally{
    isSaving.value = false
  }
}
</script>

<template>
  <UEmpty v-if="!clinic" icon="i-lucide-search-x" title="Клініку не знайдено"/>
  <div v-else class="space-y-6">
    <div class="flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 class="text-xl font-semibold text-highlighted">{{ clinic.name }} <UBadge v-if="!clinic.is_active" label="Призупинено" color="warning" variant="subtle"/></h1>
        <p class="text-sm text-muted">{{ address }}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <UButton v-if="clinic.is_active" label="Увійти в систему клініки" icon="i-lucide-external-link" :to="`${address}/auth/login`" target="_blank"/>
        <PlatformAddAdmin :clinic-id="id" @added="refresh()"/>
        <UButton v-if="!clinic.is_active" label="Відновити доступ" icon="i-lucide-play" color="success" :loading="isSaving" @click="update({is_active: true})"/>
        <UModal v-else v-model:open="isSuspending" title="Призупинити клініку?" description="Працівники клініки не зможуть увійти, доки ви не відновите доступ. Дані збережуться.">
          <UButton label="Призупинити" icon="i-lucide-pause" color="warning" variant="outline"/>
          <template #footer>
            <div class="flex justify-end gap-2 w-full">
              <UButton label="Скасувати" color="neutral" variant="outline" @click="isSuspending = false"/>
              <UButton label="Призупинити" color="warning" :loading="isSaving" @click="update({is_active: false})"/>
            </div>
          </template>
        </UModal>
      </div>
    </div>
    <UCard>
      <dl class="grid grid-cols-2 sm:grid-cols-5 gap-4">
        <div v-for="figure in figures" :key="figure.label">
          <dt class="text-sm text-muted">{{ figure.label }}</dt>
          <dd class="text-xl font-semibold text-highlighted">{{ figure.value }}</dd>
        </div>
      </dl>
    </UCard>
    <PlatformUsageBar v-model:days="days" :total="total(clinic.slug)" :report="report ?? undefined" :failed="!!usageError">
      <UTable v-if="usageRows.length" :data="usageRows" :columns="usageColumns" class="mt-4"/>
    </PlatformUsageBar>
    <UCard>
      <form class="flex items-end gap-2" @submit.prevent="update({name})">
        <UFormField label="Назва клініки" class="grow max-w-md"><UInput v-model="name" class="w-full"/></UFormField>
        <UButton type="submit" label="Зберегти" :disabled="!name || name === clinic.name" :loading="isSaving"/>
      </form>
    </UCard>
    <section class="space-y-4">
      <h2 class="font-semibold text-highlighted">Модель розпізнавання</h2>
      <ModelPicker :url="`/api/v1/platform/clinics/${id}/asr/`"/>
    </section>
  </div>
</template>

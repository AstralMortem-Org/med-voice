<template>
  <div v-if="data" class="flex flex-col gap-4">
    <UCard>
      <template #header>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex items-center gap-3">
            <h2 class="font-semibold text-highlighted">{{ formatDateTime(data.examination_date) }}</h2>
            <component :is="getRecordStatus(data.examination_date)"/>
          </div>
          <div class="flex items-center gap-1">
            <MedRecordReportButton :record="data"/>
            <MedRecordUpdate :record="data" @updated="refresh()"/>
            <MedRecordDelete :record="data" @deleted="navigateTo('/records', {replace: true})"/>
          </div>
        </div>
      </template>
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <UILabel label="Пацієнт"><PatientLink :patient="data.patient"/></UILabel>
        <UILabel label="Лікар"><DoctorLink :doctor="data.doctor"/></UILabel>
        <UILabel label="Відділення"><DepartmentLink :department="data.department"/></UILabel>
      </div>
    </UCard>

    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <h2 class="font-semibold text-highlighted">Транскрипції</h2>
        <UBadge :label="transcriptions.length" color="neutral" variant="subtle" size="sm"/>
      </div>
      <UButton v-if="canAdd && transcriptions.length" icon="i-lucide-mic" label="Записати прийом" :to="addUrl"/>
    </div>

    <UCard v-for="transcription in transcriptions" :key="transcription.transcription_id">
      <template #header>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex items-center gap-2">
            <span class="font-medium">{{ formatDateTime(transcription.created_at) }}</span>
            <UBadge v-if="transcription.is_processed" icon="i-lucide-sparkles" label="Підсумок ШІ" variant="subtle"/>
          </div>
          <TranscriptionDelete :transcription="transcription" @deleted="refresh()"/>
        </div>
      </template>
      <p class="whitespace-pre-line mb-4">{{ transcription.transcription_text }}</p>
      <TranscriptionAudio :url="transcription.audio_url"/>
    </UCard>
    <UEmpty v-if="!transcriptions.length" icon="i-lucide-mic" title="Ще немає транскрипцій" description="Запишіть прийом, і розмова перетвориться на текст." :actions="canAdd ? [{icon: 'i-lucide-mic', label: 'Записати прийом', to: addUrl}] : []"/>
  </div>
  <UISkeletonCard v-else-if="status === 'pending'"/>
  <UEmpty v-else icon="i-lucide-file-x" title="Запис не знайдено"/>
</template>

<script lang="ts" setup>
definePageMeta({
  title: 'Медичний запис',
  resource: 'medical_records'
})

const route = useRoute()
const addUrl = `/records/${route.params.id}/add-transcription`
const canAdd = useAuthStore().hasAccess('create', 'transcriptions')

const {data, error, status, refresh} = await useBackend('/api/v1/med-records/{record_id}', {
  path:{
    record_id: route.params.id as string
  },
  cache: 'no-cache',
  lazy: true
})

const transcriptions = computed(() => data.value?.transcriptions ?? [])

watch(error, ()=>{
  if(error.value){
    backendError(error.value)
  }
})
</script>

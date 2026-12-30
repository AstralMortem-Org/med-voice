<template>
  <div class="flex-1 flex flex-col lg:flex-row gap-4 min-h-0">
    <UCard class="flex-1 flex flex-col min-h-96" :ui="{body: 'flex-1 flex flex-col gap-3 min-h-0'}">
      <template #header>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="font-semibold text-highlighted">Текст прийому</h2>
          <div class="flex flex-wrap items-center gap-2">
            <UButton v-if="isSummarized" icon="i-lucide-undo-2" label="Повернути оригінал" color="neutral" variant="ghost" @click="undoSummary"/>
            <UButton v-else icon="i-lucide-sparkles" label="Підсумувати" color="neutral" variant="outline" :loading="isSummarizing" :disabled="isBusy || !text.trim()" @click="startSummarize"/>
            <UButton icon="i-lucide-save" label="Зберегти" :loading="isSaving" :disabled="isBusy || isSummarizing || !audioBlob || !text.trim()" @click="saveTranscription"/>
          </div>
        </div>
      </template>
      <UTextarea v-model="text" aria-label="Текст прийому" placeholder="Почніть запис — розпізнаний текст з'явиться тут. Його можна редагувати навіть під час запису." variant="none" :readonly="isSummarizing" class="flex-1" :ui="{base: 'h-full resize-none text-base leading-relaxed'}"/>
      <p v-if="status !== 'idle'" class="text-muted italic border-t border-default pt-3" aria-live="off">
        {{ partial || (status === 'stopping' ? 'Дорозпізнаю останні слова…' : 'Слухаю…') }}
      </p>
    </UCard>

    <div class="lg:w-80 shrink-0 flex flex-col gap-4">
      <UCard :ui="{body: 'flex flex-col items-center gap-4'}">
        <UButton
          :icon="status === 'recording' ? 'i-lucide-square' : 'i-lucide-mic'"
          :color="status === 'recording' ? 'error' : 'primary'"
          :label="status === 'recording' ? 'Зупинити запис' : status === 'stopping' ? 'Завершення…' : audioBlob ? 'Продовжити запис' : 'Почати запис'"
          :loading="status === 'starting' || status === 'stopping'"
          :disabled="!asr?.active || isSummarizing || isSummarized || isSaving"
          size="xl" block
          @click="status === 'recording' ? stopRecording() : startRecording(language)"
        />
        <template v-if="status === 'recording'">
          <p class="text-3xl font-semibold tabular-nums text-highlighted">{{ time }}</p>
          <UProgress :model-value="level" size="sm" aria-label="Гучність мікрофона"/>
        </template>
        <template v-else-if="audioURL">
          <audio :src="audioURL" controls class="w-full"/>
          <UButton icon="i-lucide-eraser" label="Очистити все" color="error" variant="ghost" :disabled="isBusy || isSummarizing || isSaving" @click="clear"/>
        </template>
        <p v-if="asr && !asr.active" class="text-sm text-muted text-center">
          {{ asr.pending ? 'Сервер готує модель розпізнавання…' : 'Адміністратор ще не вибрав модель розпізнавання на сервері.' }}
        </p>
      </UCard>

      <UCard>
        <UFormField label="Мова">
          <USelect v-model="language" :items="[{label: 'Українська', value: 'uk'}, {label: 'English', value: 'en'}]" class="w-full" :disabled="isBusy"/>
        </UFormField>
      </UCard>
      <UAlert v-if="asr?.is_cloud" color="warning" variant="subtle" icon="i-lucide-cloud" title="Хмарне розпізнавання" description="Аудіо прийому надсилається сторонньому сервісу за межі клініки."/>
    </div>

    <UModal v-model:open="isLeaving" title="Вийти без збереження?" description="Запис і текст цього прийому буде втрачено.">
      <template #footer>
        <div class="flex justify-end gap-2 w-full">
          <UButton label="Залишитися" color="neutral" variant="outline" @click="isLeaving = false"/>
          <UButton label="Вийти" color="error" @click="leave"/>
        </div>
      </template>
    </UModal>
  </div>
</template>

<script lang="ts" setup>
import { useIntervalFn, useLocalStorage } from '@vueuse/core'

definePageMeta({
  title: 'Новий запис прийому',
  resource: 'transcriptions',
  action: 'create'
})

const route = useRoute()
const {$backend} = useNuxtApp()
const recordId = route.params.id as string

const text = ref('')
const language = useLocalStorage('asr_language', 'uk')
const {data: asr, refresh} = await useAsyncData('asr', () => $backend('/api/v1/asr/'))
// The model may still be loading after a server restart.
useIntervalFn(() => asr.value?.active || refresh(), 3000)
// Appending (not rebuilding) keeps the doctor's own edits.
const {startRecording, stopRecording, resetRecorder, audioBlob, audioURL, status, partial, level, seconds} = useAudioRecorder((phrase) => {
  text.value += (text.value && !/\s$/.test(text.value) ? ' ' : '') + phrase
})
const {isSummarized, isSummarizing, startSummarize, undoSummary} = useSummary(text)

const isBusy = computed(() => status.value !== 'idle')
const time = computed(() => `${String(Math.floor(seconds.value / 60)).padStart(2, '0')}:${String(seconds.value % 60).padStart(2, '0')}`)

const clear = () => {
  resetRecorder()
  text.value = ''
  isSummarized.value = false
}

const isSaving = ref(false)
let canLeave = false
const saveTranscription = async () => {
  if(!audioBlob.value) return
  isSaving.value = true
  try{
    const file = await fileUpload(audioBlob.value, `records/${recordId}/`, `${Date.now()}.wav`)
    await $backend('/api/v1/med-records/{record_id}/transcriptions', {
      method: 'POST',
      path: { record_id: recordId },
      body: {
        audio_duration: file.duration || 0,
        audio_url: file.file_path,
        asr_model: asr.value?.active ?? 'whisper',
        asr_config: {},
        language: language.value,
        transcription_text: text.value,
        is_processed: isSummarized.value
      },
      cache: 'no-cache'
    })
    canLeave = true
    await navigateTo(`/records/${recordId}`, {replace: true})
  }catch(error){
    backendError(error)
  }finally{
    isSaving.value = false
  }
}

const isLeaving = ref(false)
let target = ''
onBeforeRouteLeave((to) => {
  if(canLeave || (!isBusy.value && !audioBlob.value && !text.value.trim())) return
  target = to.fullPath
  isLeaving.value = true
  return false
})
const leave = () => {
  canLeave = true
  return navigateTo(target)
}
</script>

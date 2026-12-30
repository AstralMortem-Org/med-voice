<template>
  <UCard class="w-full max-w-sm">
    <UForm :state="formState" class="space-y-4" @submit="login">
      <h1 class="text-xl font-semibold text-highlighted">{{ clinic?.name ?? 'Вхід до системи' }}</h1>
      <template v-if="!clinic">
        <UAlert v-if="isOffline" color="warning" variant="subtle" icon="i-lucide-server-off" title="Сервер недоступний" description="Перевірте адресу та з'єднання з інтернетом."/>
        <UAlert v-else-if="reason" color="warning" variant="subtle" icon="i-lucide-circle-alert" :title="reason"/>
        <UAlert v-else-if="!isDesktop" color="info" variant="subtle" icon="i-lucide-info" title="Відкрийте адресу своєї клініки" :description="`Наприклад, clinic.${host}`"/>
        <UFormField v-if="isDesktop" label="Адреса клініки" :error="addressError || undefined">
          <UInput v-model="address" placeholder="clinic.med-voice.com" autocapitalize="off" class="w-full" @keydown.enter.prevent="findClinic"/>
        </UFormField>
        <UButton :label="isDesktop ? 'Підключитися' : 'Спробувати ще раз'" color="neutral" variant="outline" block :disabled="isDesktop && !address" :loading="isSearching" @click="findClinic"/>
      </template>
      <p v-else-if="isDesktop" class="text-sm text-muted flex items-center justify-between gap-2">
        <span class="truncate">{{ url }}</span>
        <UButton label="Змінити" color="neutral" variant="link" size="sm" @click="clinic = null"/>
      </p>
      <UAlert v-if="errorText" color="error" variant="subtle" icon="i-lucide-circle-alert" :title="errorText"/>
      <UFormField label="Email або телефон" name="username">
        <UInput v-model="formState.username" autocomplete="username" autofocus required class="w-full"/>
      </UFormField>
      <UFormField label="Пароль" name="password">
        <UInput v-model="formState.password" type="password" autocomplete="current-password" required class="w-full"/>
      </UFormField>
      <UButton label="Увійти" type="submit" block :disabled="!clinic" :loading="authStore.isPending"/>
    </UForm>
  </UCard>
</template>

<script lang="ts" setup>
import { isTauri } from '@tauri-apps/api/core'
import type { FetchError } from 'ofetch'

definePageMeta({
  layout: 'auth'
})

const authStore = useAuthStore()
const {url, clinic, isOffline, reason, saved, connect, reconnect} = useClinic()
const isDesktop = isTauri()
const {host} = window.location

const isSearching = ref(false)
const errorText = ref('')
const address = ref(saved.value)
const addressError = ref('')
const findClinic = async () => {
  isSearching.value = true
  addressError.value = ''
  const isFound = isDesktop ? await connect(address.value) : await reconnect()
  if(!isFound && !isOffline.value) addressError.value = 'За цією адресою немає клініки MedVoice'
  isSearching.value = false
}

const formState = reactive({username: '', password: ''})
const login = async () => {
  errorText.value = ''
  try{
    await authStore.login(formState.username, formState.password)
  }catch(error){
    if((error as FetchError).statusCode === 401){
      errorText.value = 'Невірний email/телефон або пароль'
    }else{
      backendError(error)
    }
    return
  }
  await navigateTo('/')
}
</script>

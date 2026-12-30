<template>
  <UCard class="w-full max-w-sm">
    <UForm :state="form" class="space-y-4" @submit="login">
      <h1 class="text-xl font-semibold text-highlighted">Керування клініками</h1>
      <UAlert v-if="errorText" color="error" variant="subtle" icon="i-lucide-circle-alert" :title="errorText"/>
      <UFormField label="Email" name="username"><UInput v-model="form.username" type="email" autocomplete="username" autofocus required class="w-full"/></UFormField>
      <UFormField label="Пароль" name="password"><UInput v-model="form.password" type="password" autocomplete="current-password" required class="w-full"/></UFormField>
      <UButton label="Увійти" type="submit" block :loading="isPending"/>
    </UForm>
  </UCard>
</template>

<script lang="ts" setup>
import type { FetchError } from 'ofetch'

definePageMeta({
  layout: 'auth'
})

const {$backend} = useNuxtApp()
const form = reactive({username: '', password: ''})
const errorText = ref('')
const isPending = ref(false)

const login = async () => {
  errorText.value = ''
  isPending.value = true
  const body = new FormData()
  body.append('username', form.username)
  body.append('password', form.password)
  try{
    const response = await $backend('/api/v1/platform/login', {method: 'POST', body: body as never})
    useAuthToken().value = response.access_token
    await navigateTo('/platform')
  }catch(error){
    if((error as FetchError).statusCode === 401) errorText.value = 'Невірний email або пароль'
    else backendError(error)
  }finally{
    isPending.value = false
  }
}
</script>

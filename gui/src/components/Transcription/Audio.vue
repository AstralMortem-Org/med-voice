<script setup lang="ts">
import { useObjectUrl } from '@vueuse/core'

const props = defineProps<{url: string}>()

const {$backend} = useNuxtApp()
const blob = shallowRef<Blob>()
const src = useObjectUrl(blob)
const isLoading = ref(false)

// Recordings need the auth header, which <audio src> cannot send.
const load = async () => {
  isLoading.value = true
  try{
    blob.value = await $backend(props.url as never, {responseType: 'blob'} as never) as Blob
  }catch(error){
    backendError(error)
  }finally{
    isLoading.value = false
  }
}
</script>

<template>
  <audio v-if="src" :src="src" controls autoplay class="w-full max-w-md h-10"/>
  <UButton v-else icon="i-lucide-play" label="Прослухати запис" color="neutral" variant="subtle" :loading="isLoading" @click="load"/>
</template>

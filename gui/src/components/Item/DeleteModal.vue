<template>
  <UModal v-model:open="open" :title="title">
    <slot v-if="authStore.hasAccess('delete', $props.resource)"  name="open">
      <UButton v-bind="{...defaultButton, ...props.button}"/>
    </slot>

    <template #body>
      <slot name="body">
        <p>{{ props.descriptions }}</p>
      </slot>
    </template>

    <template #footer>
      <slot name="footer">
        <div class="flex justify-end gap-2 w-full">
          <UButton variant="outline" color="neutral" label="Скасувати" @click="open = false"/>
          <UButton label="Видалити" color="error" :loading="isDeleting" @click="submitDelete"/>
        </div>
      </slot>
    </template>
  </UModal>

</template>

<script lang="ts" setup generic="P extends Extract<keyof paths, string>">
import type { paths } from '#open-fetch-schemas/backend';
import type { ButtonProps } from '@nuxt/ui';
import type { PropType } from 'vue';

const defaultButton = {
  icon: 'i-lucide-trash-2',
  variant: 'ghost',
  color: 'error',
  'aria-label': 'Видалити'
} as ButtonProps

const props = defineProps({
  title: {
    type: String,
    required: true
  },
  descriptions: {
    type: String,
    default: undefined
  },
  button: {
    type: {} as PropType<ButtonProps>,
    default: {}
  },
  url: {
    type: String as unknown as PropType<P>,
    required: true
  },
  query: {
    type: {} as PropType<object>,
    default: {}
  },
  path: {
    type: {} as PropType<object>,
    default: {}
  },
  resource: {
    type: String,
    default: undefined
  }
})

const emit = defineEmits(['deleted', 'closed'])

const open = defineModel<boolean>('open', {default: false})

watch(open, (newVal) =>{
  if(!newVal){
    emit('closed')
  }
})

const authStore = useAuthStore()
const {$backend} = useNuxtApp()
const isDeleting = ref(false)
const changed = useItemsChanged()

const submitDelete = async () => {
  isDeleting.value = true
  try{
    const response = await $backend(props.url as P, {
      method: 'DELETE',
      path: props.path,
      query: props.query,
      
      cache: 'no-cache',
    } as never)
    open.value = false
    changed.emit(null)
    emit('deleted', response)
  }catch(error){
    backendError(error)
  }finally{
    isDeleting.value = false
  }
}

</script>

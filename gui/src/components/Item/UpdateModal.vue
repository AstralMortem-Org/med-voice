<template>
  <UModal v-model:open="open" :title="title">
    <slot v-if="authStore.hasAccess('update', $props.resource)" name="open">
      <UButton v-bind="{...defaultButton, ...props.button}"/>
    </slot>

    <template #body>
      <slot name="body">
        <UForm ref="formRef" class="space-y-4" :state="formState" :validate="state => validateRequired(state, props.required)" @submit="submitForm">
          <slot name="form" :form-state="formState"/>
        </UForm>
      </slot>
    </template>

    <template #footer>
      <slot name="footer">
        <div class="flex justify-end gap-2 w-full">
          <UButton variant="outline" color="neutral" label="Скасувати" @click="open = false"/>
          <UButton label="Зберегти" :loading="isSaving" @click="formRef?.submit()"/>
        </div>
      </slot>
    </template>
  </UModal>

</template>

<script lang="ts" setup generic="P extends keyof paths, S extends keyof components['schemas']">
import type { components, paths } from '#open-fetch-schemas/backend';
import type { ButtonProps } from '@nuxt/ui';
import type { PropType } from 'vue';

const defaultButton = {
  variant: 'ghost',
  color: 'neutral',
  icon: 'i-lucide-pencil',
  'aria-label': 'Редагувати'
} as ButtonProps

const props = defineProps({
  title: {
    type: String,
    required: true
  },
  button: {
    type: {} as PropType<ButtonProps>,
    default: {}
  },
  url: {
    type: String as unknown as PropType<P>,
    required: true
  },
  schema: {
    type: String as unknown as PropType<S>,
    required: true
  },
  item: {
    type: {} as PropType<components["schemas"][S]> ,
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
  },
  required: {
    type: Array<string>,
    default: () => []
  }
})
const authStore = useAuthStore()
const emit = defineEmits(['updated', 'closed'])

// The shape depends on `schema`, the server validates it.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const formState = ref<any>(JSON.parse(JSON.stringify(props.item)))
const open = defineModel<boolean>('open', {default: false})
watch(open, (newVal) =>{
  if(newVal){
    // Start from the current item: it may have been refreshed since the last edit.
    formState.value = JSON.parse(JSON.stringify(props.item))
  }else{
    emit('closed')
  }
})


const changedData = computed(() => {
  const item = props.item as Record<string, unknown>
  const changes: Record<string, unknown> = {};
  for (const key in formState.value) {
    if (JSON.stringify(formState.value[key]) !== JSON.stringify(item[key])) {
      changes[key] = formState.value[key];
    }
  }
  return changes
});


const formRef = useTemplateRef('formRef')
const isSaving = ref(false)
const changedEvent = useItemsChanged()

const {$backend} = useNuxtApp()

const submitForm = async () => {
  if(Object.keys(changedData.value).length > 0){
    isSaving.value = true
    try{
      const response = await $backend(props.url as P, {
        method: 'PATCH',
        path: props.path,
        query: props.query,
        body: changedData.value,
        
        cache: 'no-cache',
      } as never)
      open.value = false
      changedEvent.emit(null)
      emit('updated', response)
    }catch(error){
      backendError(error)
    }finally{
      isSaving.value = false
    }
  }else{
    open.value = false
  }
  
}

</script>

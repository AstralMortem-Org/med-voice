<template>
  <UModal v-model:open="open" :title="title">
    <slot v-if="authStore.hasAccess('create', $props.resource)" name="open">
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
          <UButton variant="outline" color="neutral" label="Скасувати" @click="cleanForm"/>
          <UButton label="Зберегти" :loading="isSaving" @click="formRef?.submit()"/>
        </div>
      </slot>
    </template>
  </UModal>

</template>

<script lang="ts" setup generic="P extends Extract<keyof paths, string>, S extends keyof components['schemas']">
import type { components, paths } from '#open-fetch-schemas/backend';
import type { ButtonProps } from '@nuxt/ui';
import type { PropType } from 'vue';

const defaultButton = {
  label: 'Додати',
  leadingIcon: 'i-lucide-plus'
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

const emit = defineEmits(['added', 'closed'])

// The shape depends on `schema`, the server validates it.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const formState = ref<any>({})
const open = defineModel<boolean>('open', {default: false})
watch(open, (newVal) =>{
  if(!newVal){
    emit('closed')
  }
})

const authStore = useAuthStore()

const cleanForm = () => {
  formState.value = {}
  open.value = false
}

const formRef = useTemplateRef('formRef')
const isSaving = ref(false)
const changed = useItemsChanged()

const {$backend} = useNuxtApp()

const submitForm = async () => {
  isSaving.value = true
  try{
    const response = await $backend(props.url as P, {
      method: 'POST',
      path: props.path,
      query: props.query,
      // An empty string is not "no value": two patients with an empty email would conflict.
      body: Object.fromEntries(Object.entries(formState.value).filter(([, value]) => value !== '')),
      cache: 'no-cache',
    } as never)
    cleanForm()
    changed.emit(null)
    emit('added', response)
  }catch(error){
    backendError(error)
  }finally{
    isSaving.value = false
  }
}

</script>

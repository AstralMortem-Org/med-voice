<template>
  <UModal v-model:open="open" title="Додати адміністратора клініки">
    <UButton label="Додати адміністратора" icon="i-lucide-user-plus" color="neutral" variant="outline"/>
    <template #body>
      <UForm ref="formRef" :state="form" :validate="() => validateAdmin(form)" @submit="save">
        <PlatformAdminFields :model-value="form"/>
      </UForm>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2 w-full">
        <UButton variant="outline" color="neutral" label="Скасувати" @click="open = false"/>
        <UButton label="Додати" :loading="isSaving" @click="formRef?.submit()"/>
      </div>
    </template>
  </UModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend'

const props = defineProps<{clinicId: string}>()
const emit = defineEmits(['added'])

const open = ref(false)
const form = ref<Partial<components['schemas']['TenantAdmin']>>({})
watch(open, () => { form.value = {} })
const formRef = useTemplateRef('formRef')

const {$backend} = useNuxtApp()
const showError = usePanelError()
const isSaving = ref(false)
const save = async () => {
  isSaving.value = true
  try{
    await $backend('/api/v1/platform/clinics/{tenant_id}/admins', {method: 'POST', path: {tenant_id: props.clinicId}, body: form.value as never})
    open.value = false
    useToast().add({title: 'Адміністратора додано', color: 'success', icon: 'i-lucide-check'})
    emit('added')
  }catch(error){
    await showError(error)
  }finally{
    isSaving.value = false
  }
}
</script>

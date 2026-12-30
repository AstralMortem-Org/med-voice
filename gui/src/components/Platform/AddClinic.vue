<template>
  <UModal v-model:open="open" title="Додати клініку">
    <UButton label="Додати клініку" icon="i-lucide-plus"/>
    <template #body>
      <UForm ref="formRef" :state="form" :validate="validate" class="space-y-4" @submit="save">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <UFormField name="name" label="Назва клініки" required><UInput v-model="form.name" class="w-full"/></UFormField>
          <UFormField name="slug" label="Адреса" required :help="`${form.slug || 'clinic'}.${domain}`"><UInput v-model="form.slug" placeholder="clinic" autocapitalize="off" class="w-full"/></UFormField>
        </div>
        <h3 class="font-semibold text-highlighted">Адміністратор клініки</h3>
        <PlatformAdminFields :model-value="form"/>
      </UForm>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2 w-full">
        <UButton variant="outline" color="neutral" label="Скасувати" @click="open = false"/>
        <UButton label="Створити" :loading="isSaving" @click="formRef?.submit()"/>
      </div>
    </template>
  </UModal>
</template>

<script lang="ts" setup>
import type { FetchError } from 'ofetch'
import type { components } from '#open-fetch-schemas/backend'

type Form = Partial<components['schemas']['TenantAdmin']> & {name?: string, slug?: string}

const open = ref(false)
const form = ref<Form>({})
watch(open, () => { form.value = {} })
const domain = window.location.host.replace(/^admin\./, '')
const formRef = useTemplateRef('formRef')

const validate = (state: object) => [
  ...validateRequired(state, ['name', 'slug']),
  ...(form.value.slug && !/^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$/.test(form.value.slug) ? [{name: 'slug', message: '3–40 малих латинських літер, цифр або дефісів'}] : []),
  ...validateAdmin(form.value)
]

const {$backend} = useNuxtApp()
const showError = usePanelError()
const isSaving = ref(false)
const save = async () => {
  isSaving.value = true
  const {name, slug, ...admin} = form.value
  try{
    const clinic = await $backend('/api/v1/platform/clinics/', {method: 'POST', body: {name, slug, admin} as never})
    open.value = false
    await navigateTo(`/platform/${clinic.tenant_id}`)
  }catch(error){
    if((error as FetchError).statusCode === 409) useToast().add({title: 'Ця адреса вже зайнята', color: 'error', icon: 'i-lucide-circle-alert'})
    else await showError(error)
  }finally{
    isSaving.value = false
  }
}
</script>

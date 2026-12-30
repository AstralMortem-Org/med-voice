<template>
  <UTabs v-if="data" class="w-full" variant="link" :items="tabs">
    <template #info>
      <UCard>
        <template #header>
          <div class="flex items-center justify-between gap-2">
            <UUser size="xl" :name="name" :description="`${formatDate(data.birth_data)} · ${getAge(data.birth_data)}`" :avatar="{alt: `${data.last_name} ${data.first_name}`}"/>
            <div class="flex items-center gap-1">
              <PatientUpdate :patient="data" @updated="refresh()"/>
              <PatientDelete :patient="data" @deleted="navigateTo('/patients', {replace: true})"/>
            </div>
          </div>
        </template>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <UIGenderLabel :gender="data.gender"/>
          <UILabel label="Телефон">{{ data.phone_number }}</UILabel>
          <UILabel label="Email">{{ data.email || '—' }}</UILabel>
          <UILabel label="Адреса">{{ data.address }}</UILabel>
        </div>
      </UCard>
    </template>
    <template #medical_records>
      <MedRecordTable :query="{patient_id: data.patient_id}" :show-patient="false"/>
    </template>
  </UTabs>
  <UISkeletonCard v-else-if="status === 'pending'"/>
  <UEmpty v-else icon="i-lucide-user-x" title="Пацієнта не знайдено"/>
</template>

<script lang="ts" setup>
definePageMeta({
  layout: 'patientlist',
  title: 'Пацієнт',
  resource: 'patients'
})

const tabs = [{
    label: "Інформація",
    icon: 'i-lucide-user',
    slot: 'info' as const
},{
    label: "Мед. записи",
    icon: 'i-lucide-clipboard-list',
    slot: 'medical_records' as const
}]

const route = useRoute()

const {data, error, status, refresh} = await useBackend('/api/v1/patients/{patient_id}',{
  path: {
    patient_id: route.params.id as string
  },
  cache: 'no-cache',
  lazy: true
})

const name = computed(() => `${data.value?.last_name} ${data.value?.first_name} ${data.value?.middle_name}`)

watch(error, () => {
  if(error.value){
    backendError(error.value)
  }
})
</script>

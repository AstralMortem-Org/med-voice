<template>
  <UTabs v-if="data" :items="tabs" class="w-full" variant="link">
    <template #info>
      <UCard>
        <template #header>
          <div class="flex items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-3">
              <UUser size="xl" :name="fullName(data)" :description="data.specialization" :avatar="{alt: `${data.last_name} ${data.first_name}`}"/>
              <UBadge v-if="data.doctor_id === authStore.user.doctor_id" label="Мій профіль" variant="subtle"/>
            </div>
            <div class="flex items-center gap-1">
              <DoctorUpdate :doctor="data" @updated="refresh()"/>
              <DoctorDelete :doctor="data" @deleted="navigateTo('/doctors', {replace: true})"/>
            </div>
          </div>
        </template>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <UILabel label="Відділення">
            <DepartmentLink v-if="data.department" :department="data.department"/>
            <template v-else>—</template>
          </UILabel>
          <UILabel label="Дата народження">{{ formatDate(data.birth_data) }} ({{ getAge(data.birth_data) }})</UILabel>
          <UILabel label="Телефон">{{ data.phone_number }}</UILabel>
          <UILabel label="Email">{{ data.email }}</UILabel>
          <UIGenderLabel :gender="data.gender"/>
          <UILabel label="Роль">{{ data.role.name }}</UILabel>
          <UILabel label="Дозволи" class="sm:col-span-2">
            <div class="flex flex-wrap gap-1.5">
              <UBadge v-for="permission in data.role.permissions" :key="permission.permission_id" variant="subtle" color="neutral" size="sm">{{ resourceLabel(permission.resource) }}: {{ actionLabel(permission.action).toLowerCase() }}</UBadge>
            </div>
          </UILabel>
        </div>
      </UCard>
    </template>
    <template #patients>
      <UCard :ui="{body: 'p-0 sm:p-0 overflow-x-auto'}">
        <template #header>
          <div class="flex justify-between items-center gap-2">
            <div class="flex items-center gap-2">
              <h2 class="font-semibold text-highlighted">Пацієнти</h2>
              <UBadge :label="data.patients.length" color="neutral" variant="subtle" size="sm"/>
            </div>
            <PatientAdd/>
          </div>
        </template>
        <UTable :data="data.patients" :columns="patientColumns" :ui="{tr: 'cursor-pointer'}" @select="(_, row) => navigateTo('/patients/' + row.original.patient_id)">
          <template #empty><UEmpty variant="naked" icon="i-lucide-users" title="Ще немає пацієнтів"/></template>
        </UTable>
      </UCard>
    </template>
    <template #medical_records>
      <MedRecordTable :query="{doctor_id: data.doctor_id}" :show-doctor="false"/>
    </template>
  </UTabs>
  <UISkeletonCard v-else-if="status === 'pending'"/>
  <UEmpty v-else icon="i-lucide-user-x" title="Лікаря не знайдено"/>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend'
import type { TableColumn } from '@nuxt/ui'

definePageMeta({
  layout: 'doctorlist',
  title: 'Лікар',
  resource: 'doctors'
})

const route = useRoute()
const authStore = useAuthStore()

const {data, status, refresh, error} = await useBackend('/api/v1/doctors/{doctor_id}', {
  path: {
    doctor_id: route.params.id as string
  },
  cache: 'no-cache',
  lazy: true
})

watch(error, () => {
  if(error.value){
    backendError(error.value)
  }
})

const fullName = (person: {last_name: string, first_name: string, middle_name: string}) =>
  `${person.last_name} ${person.first_name} ${person.middle_name}`

const tabs = [{
    label: 'Інформація',
    icon: 'i-lucide-user',
    slot: 'info' as const
},{
    label: 'Пацієнти',
    icon: 'i-lucide-users',
    slot: 'patients' as const
},{
    label: 'Мед. записи',
    icon: 'i-lucide-clipboard-list',
    slot: 'medical_records' as const
}]

const patientColumns: TableColumn<components["schemas"]["PatientRead"]>[] = [{
    header: 'ПІБ',
    accessorKey: 'full_name',
    cell: ({row}) => fullName(row.original)
},{
    header: 'Email',
    accessorKey: 'email'
}, {
    header: 'Телефон',
    accessorKey: 'phone_number'
}]
</script>

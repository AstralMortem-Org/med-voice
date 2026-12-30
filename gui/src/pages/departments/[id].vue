<script setup lang="ts">
import type { components } from '#open-fetch-schemas/backend'
import type { TableColumn } from '@nuxt/ui'
import { DoctorLink } from '#components'

definePageMeta({
  title: 'Відділення',
  resource: "departments"
})

const route = useRoute()

const {data, status, error, refresh} = await useBackend('/api/v1/departments/{department_id}',{
    path: {
        department_id: Number(route.params.id as string)
    },
    cache: 'no-cache',
    lazy: true
})

watch(error, ()=> {
    if(error.value){
        backendError(error.value)
    }
})

const columns: TableColumn<components["schemas"]["DoctorRead"]>[] = [{
    header: 'Лікар',
    accessorKey: 'full_name',
    cell: ({row}) => h(DoctorLink, {doctor: row.original})
},{
    header: 'Спеціальність',
    accessorKey: 'specialization'
},{
    header: 'Email',
    accessorKey: 'email'
}]
</script>

<template>
    <div v-if="data" class="flex flex-col gap-4">
        <UCard>
            <template #header>
                <div class="flex items-center justify-between gap-2">
                    <h2 class="font-semibold text-highlighted">{{ data.name }}</h2>
                    <div class="flex items-center gap-1">
                        <DepartmentUpdate :department="data" @updated="refresh()"/>
                        <DepartmentDelete :department="data" @deleted="navigateTo('/departments', {replace: true})"/>
                    </div>
                </div>
            </template>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <UILabel label="Контактний телефон">{{ data.contact_phone || '—' }}</UILabel>
                <UILabel label="Опис">{{ data.description || '—' }}</UILabel>
            </div>
        </UCard>
        <UCard :ui="{body: 'p-0 sm:p-0 overflow-x-auto'}">
            <template #header>
                <h2 class="font-semibold text-highlighted">Лікарі</h2>
            </template>
            <UTable :data="data.doctors" :columns="columns">
                <template #empty><UEmpty variant="naked" icon="i-lucide-stethoscope" title="У відділенні ще немає лікарів"/></template>
            </UTable>
        </UCard>
    </div>
    <UISkeletonCard v-else-if="status === 'pending'"/>
    <UEmpty v-else icon="i-lucide-building-2" title="Відділення не знайдено"/>
</template>

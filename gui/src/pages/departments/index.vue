<template>
  <ItemTable title="Відділення" url="/api/v1/departments/" :columns="columns" @selected="onSelect">
    <template #headerButton="{refresh}">
      <DepartmentAdd @added="refresh"/>
    </template>
    <template #actions-cell="{row, refresh}">
      <div class="flex flex-row justify-end items-center">
        <DepartmentUpdate :department="row.original" @updated="refresh"/>
        <DepartmentDelete :department="row.original" @deleted="refresh"/> 
      </div>
    </template>
  </ItemTable>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';
import type { TableColumn } from '@nuxt/ui';

const columns: TableColumn<components['schemas']['DepartmentRead']>[] = [{
  header: '#',
  accessorKey: 'department_id'
},{
  header: 'Назва',
  accessorKey: 'name',
},
{
  header: 'Опис',
  accessorKey: 'description'
},
{
  header: 'Контактний телефон',
  accessorKey: 'contact_phone'
},
{
  header: '',
  accessorKey: 'actions'
}]

const onSelect = (row: components["schemas"]["DepartmentRead"]) => {
  navigateTo(`/departments/${row.department_id}`)
}


definePageMeta({
  title: 'Відділення',
  resource: "departments"
})

</script>

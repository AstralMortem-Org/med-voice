<script setup lang="ts">
import type { components } from '#open-fetch-schemas/backend';
import type { TableColumn } from '@nuxt/ui';


// Built-in roles, see the server: the administrator is locked and new employees become doctors by default.
const ADMIN = 1, DOCTOR = 3

const roleColumns: TableColumn<components["schemas"]["RoleRead"]>[] = [{
    header: '#',
    accessorKey: 'role_id'
}, {
    header: 'Назва',
    accessorKey: 'name'
}, {
    header: 'Дозволи',
    accessorKey: 'permissions',
    cell: ({row}) => {
        const permissions: Array<components["schemas"]["PermissionRead"]> = row.getValue("permissions")
        const badges = permissions.map((permission) => {
            return h(resolveComponent('UBadge'), {label: `${resourceLabel(permission.resource)}: ${actionLabel(permission.action).toLowerCase()}`, variant:'subtle'})
        })
        return h(resolveComponent("UPopover"), null, {
            default: () => h(resolveComponent("UButton"), {label: String(permissions.length), color: 'neutral', variant: 'subtle', size: 'sm'}),
            content: () => h('div', {class:'p-2 grid grid-cols-4 gap-4'}, badges)
        })
    }  
}, {
    header: '',
    accessorKey: 'actions'
}]

definePageMeta({
    title: 'Безпека',
    resource: 'roles'
})

</script>

<template>
  <ItemTable title="Ролі" url="/api/v1/roles/" :columns="roleColumns">
    <template #headerButton="{refresh}">
      <RoleAdd @added="refresh"/>
    </template>
    <template #actions-cell="{row, refresh}">
      <div class="flex flex-row justify-end items-center">
        <RoleUpdate v-if="row.original.role_id !== ADMIN" :role="row.original" @updated="refresh"/>
        <RoleDelete v-if="![ADMIN, DOCTOR].includes(row.original.role_id)" :role="row.original" @deleted="refresh"/>
      </div>
    </template>
  </ItemTable>
</template>

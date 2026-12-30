<template>
  <ItemUpdateModal :title="'Оновити роль ' + $props.role.name" url="/api/v1/roles/{role_id}" resource="roles" :path="{role_id:role.role_id}" :item="item" schema="RoleUpdate" :required="['name']" @updated="updated">
    <template #form="{formState}">
      <RoleFields :model-value="formState"/>
    </template>
  </ItemUpdateModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';
const emit = defineEmits(['updated'])

const updated = (row: components["schemas"]["RoleRead"]) => {
  emit('updated', row)
}

const props = defineProps({
  role: {
    type: {} as PropType<components["schemas"]["RoleRead"]>,
    required: true
  }
})

const item = computed(() => ({
  name: props.role.name,
  permission_ids: props.role.permissions.map(p => p.permission_id).sort((a, b) => a - b)
}))
</script>

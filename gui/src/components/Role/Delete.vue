<template>
  <ItemDeleteModal url="/api/v1/roles/{role_id}" :path="{role_id:$props.role.role_id}" :title="'Видалити роль ' + $props.role.name" resource="roles" @deleted="$emit('deleted')">
    <template #body>
      <p>Ви впевнені що хочете видалити роль <span class="font-semibold text-highlighted">{{ $props.role.name }}</span>?</p>
      <p class="mt-2 text-sm text-muted">Роль, яку має хоча б один користувач, видалити не можна.</p>
    </template>
  </ItemDeleteModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';
import type { PropType } from 'vue';

defineEmits(['deleted'])

defineProps({
  role: {
    type: {} as PropType<components["schemas"]["RoleRead"]>,
    required:true
  }
})
</script>

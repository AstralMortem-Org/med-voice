<script setup lang="ts">
const form = defineModel<{name?: string, permission_ids?: number[]}>({required: true})

const {data, error} = await useBackend('/api/v1/permissions/', {query: {size: 100}, cache: 'no-cache'})
watch(error, () => error.value && backendError(error.value))

const groups = computed(() => Object.entries(Object.groupBy(data.value?.items ?? [], p => p.resource)).map(([resource, permissions]) => ({
  resource,
  items: permissions!.map(p => ({label: actionLabel(p.action), value: p.permission_id}))
})))

const toggle = (id: number, isAllowed: boolean) => {
  const others = (form.value.permission_ids ?? []).filter(other => other !== id)
  // Sorted, so switching a permission off and on again is not a change.
  form.value.permission_ids = (isAllowed ? [...others, id] : others).sort((a, b) => a - b)
}
</script>

<template>
  <div class="space-y-4">
    <UFormField label="Назва" name="name" required>
      <UInput v-model="form.name" class="w-full"/>
    </UFormField>
    <fieldset v-for="group in groups" :key="group.resource">
      <legend class="text-sm font-medium mb-1.5">{{ resourceLabel(group.resource) }}</legend>
      <div class="flex flex-wrap gap-x-4 gap-y-2">
        <UCheckbox
          v-for="item in group.items" :key="item.value" :label="item.label"
          :model-value="form.permission_ids?.includes(item.value) ?? false"
          @update:model-value="toggle(item.value, $event === true)"
        />
      </div>
    </fieldset>
  </div>
</template>

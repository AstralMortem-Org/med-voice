<template>
  <ItemDeleteModal url="/api/v1/med-records/{record_id}" :path="{record_id:$props.record.record_id}" resource="medical_records" :title="'Видалити запис за ' + data" @deleted="$emit('deleted')">
    <template #body>
      <p>Ви впевнені що хочете видалити медичний запис за <span class="font-semibold text-highlighted">{{ data }}</span>?</p>
    </template>
  </ItemDeleteModal>
</template>

<script lang="ts" setup>
import type { components } from '#open-fetch-schemas/backend';
import type { PropType } from 'vue';

defineEmits(['deleted'])

const props = defineProps({
  record: {
    type: {} as PropType<components["schemas"]["MedRecordRead"]>,
    required: true
  }
})

const data = computed(() => formatDateTime(props.record.examination_date))

</script>

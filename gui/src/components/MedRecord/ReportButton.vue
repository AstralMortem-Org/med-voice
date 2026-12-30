<script setup lang="ts">
import { ReportRecord } from '#components';
import type { components } from '#open-fetch-schemas/backend';

const props = defineProps<{record: components["schemas"]["MedRecordDetailRead"]}>()

const {generate} = usePDF()
const isGenerating = ref(false)

const print = async () => {
    const {examination_date, patient} = props.record
    isGenerating.value = true
    try{
        await generate(ReportRecord, {record: props.record}, `${examination_date}_${patient.last_name}_${patient.first_name}_${patient.middle_name}`)
    }catch(error){
        backendError(error)
    }finally{
        isGenerating.value = false
    }
}
</script>

<template>
    <UButton icon="i-lucide-file-down" label="Звіт PDF" color="neutral" variant="outline" :loading="isGenerating" @click="print"/>
</template>

<script setup lang="ts">
import { refDebounced } from '@vueuse/core'

const props = defineProps<{resource: 'patients' | 'doctors', placeholder: string}>()
const model = defineModel<string>()

type Person = {last_name: string, first_name: string, middle_name: string, phone_number: string, patient_id?: string, doctor_id?: string}
const toItem = (person: Person) => ({
    id: (person.patient_id ?? person.doctor_id)!,
    label: `${person.last_name} ${person.first_name} ${person.middle_name}`,
    description: person.phone_number
})

const search = ref('')
const query = refDebounced(search, 300)
const {$backend} = useNuxtApp()

const {data, status, error} = await useBackend(`/api/v1/${props.resource}/`, {
    query: computed(() => ({page: 1, size: 15, search: query.value || undefined})),
    cache: 'no-cache',
    lazy: true
})
watch(error, () => error.value && backendError(error.value))

// The chosen person may be missing from the found ones, but their name must stay visible.
const isResolving = ref(false)
const selected = ref<ReturnType<typeof toItem>>()
const items = computed(() => {
    const found = ((data.value?.items ?? []) as Person[]).map(toItem)
    return selected.value && !found.some(item => item.id === selected.value!.id) ? [selected.value, ...found] : found
})
watch(model, async (id) => {
    selected.value = items.value.find(item => item.id === id)
    if(id && !selected.value){
        isResolving.value = true
        try{
            selected.value = toItem(props.resource === 'patients'
                ? await $backend('/api/v1/patients/{patient_id}', {path: {patient_id: id}, cache: 'no-cache'})
                : await $backend('/api/v1/doctors/{doctor_id}', {path: {doctor_id: id}, cache: 'no-cache'}))
        }catch(e){
            backendError(e)
        }finally{
            isResolving.value = false
        }
    }
}, {immediate: true})
</script>

<template>
    <!-- The menu shows the raw id if it is created before the name is known. -->
    <USkeleton v-if="isResolving" class="h-8 w-full"/>
    <UInputMenu v-else v-model="model" v-model:search-term="search" :items="items" value-key="id" ignore-filter :placeholder="placeholder" :loading="status === 'pending'" class="w-full"/>
</template>

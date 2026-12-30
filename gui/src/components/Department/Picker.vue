<script setup lang="ts">
// `own` preselects the user's department; when editing someone else it would silently move them.
const props = defineProps<{own?: boolean}>()
const model = defineModel<number>()

if(props.own){
    model.value ??= useAuthStore().user.department?.department_id
}


const {data, status, error} = await useBackend('/api/v1/departments/', {
    query:{
        page: 1,
        size: 50
    },
    
    cache: 'no-cache'
})

watch(error, ()=>{
    if(error.value){
        backendError(error.value)
    }
})




</script>


<template>
    <USelectMenu v-model="model" :items="data?.items as {department_id: number, name: string}[]" :loading="status === 'pending'" value-key="department_id" label-key="name" placeholder="Виберіть відділення" class="w-full"/>

</template>
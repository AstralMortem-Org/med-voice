<script setup lang="ts">
import type { TableColumn, TableRow } from '@nuxt/ui'
import type { PropType } from 'vue'
import type { paths } from '#open-fetch-schemas/backend'

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Item = any

const page = ref(1)
const pageSize = ref(10)

const props = defineProps({
    title: {
        type: String,
        required: true
    },
    url:{
        type: String as PropType<keyof paths>,
        required: true
    },
    columns:{
        type: Array as PropType<TableColumn<Item>[]>,
        required: true
    },
    pageSizes: {
        type: Array<number>,
        default: () => [10,25,50]
    },
    params: {
        type: Object,
        default: () => ({})
    },
    // The parent's @selected; rows look clickable only when it is set.
    onSelected: {
        type: Function as PropType<(item: Item) => void>,
        default: undefined
    }
})

const {data, error, status, refresh} = await useBackend(props.url as '/api/v1/patients/', {
    query: computed(() => ({
        ...props.params,
        page: page.value,
        size: pageSize.value
    })),
    lazy: true,
    cache: 'no-store'
})

const total = computed(() => data.value?.total ?? 0)

watch(pageSize, () => page.value = 1)
watch(data, () => {
    // The last row of the last page was deleted.
    if(data.value?.pages && page.value > data.value.pages) page.value = data.value.pages
})

watch(error, () => {
    if(error.value){
        backendError(error.value)
    }
})

const onSelect = computed(() => props.onSelected && ((_: Event, row: TableRow<Item>) => props.onSelected!(row.original)))
</script>

<template>
<UCard class="w-full" :ui="{body: 'p-0 sm:p-0 overflow-x-auto'}">
    <template #header>
        <slot name="header">
            <div class="flex flex-wrap justify-between items-center gap-2">
                <div class="flex items-center gap-2">
                    <h2 class="font-semibold text-highlighted">{{props.title}}</h2>
                    <UBadge :label="total" color="neutral" variant="subtle" size="sm"/>
                </div>
                <div class="flex items-center gap-2">
                    <UTooltip text="Оновити">
                        <UButton variant="ghost" color="neutral" icon="i-lucide-refresh-cw" aria-label="Оновити" @click="refresh()"/>
                    </UTooltip>
                    <slot name="headerButton" :refresh="refresh"/>
                </div>
            </div>
        </slot>
    </template>
    <slot name="body">
        <UTable :loading="status === 'pending'" :data="(data?.items as Item[]) || []" :columns="props.columns" :ui="{tr: onSelect ? 'cursor-pointer' : ''}" :on-select="onSelect">
            <template v-for="(_, name) in $slots" #[name]="slotProps">
                <slot :name="name" v-bind="slotProps || {}" :refresh="refresh"/>
            </template>
            <template #empty>
                <UEmpty variant="naked" icon="i-lucide-inbox" title="Тут поки порожньо"/>
            </template>
        </UTable>
    </slot>
    <template v-if="total > props.pageSizes[0]!" #footer>
        <slot name="footer">
            <div class="flex flex-wrap justify-between items-center gap-2">
                <USelect v-model="pageSize" :items="props.pageSizes" aria-label="Рядків на сторінці"/>
                <UPagination v-model:page="page" :items-per-page="pageSize" :total="total"/>
            </div>
        </slot>
    </template>
</UCard>
</template>

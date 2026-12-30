<script setup lang="ts">
import type { paths } from '#open-fetch-schemas/backend'
import { refDebounced, useInfiniteScroll } from '@vueuse/core'

const props = defineProps({
    url:{
        type: String as unknown as PropType<keyof paths>,
        required: true
    },
    title: {
        type: String,
        required: true
    }
})

const route = useRoute()
const {$backend} = useNuxtApp()

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const items = ref<any[]>([])
const total = ref(0)
const page = ref(0)
const pages = ref(1)
const isLoading = ref(false)
const search = ref('')
const query = refDebounced(search, 300)
let request = 0

const load = async (reset = false) => {
    const current = ++request
    isLoading.value = true
    try{
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const data: any = await $backend(props.url as never, {
            query: {page: reset ? 1 : page.value + 1, size: 20, search: query.value || undefined},
            cache: 'no-cache'
        } as never)
        // A newer search or reload has started, so this answer is outdated.
        if(current !== request) return
        items.value = reset ? data.items : [...items.value, ...data.items]
        total.value = data.total
        page.value = data.page
        pages.value = data.pages
    }catch(error){
        if(current !== request) return
        pages.value = page.value // stop the scroll from retrying forever
        backendError(error)
    }finally{
        if(current === request) isLoading.value = false
    }
}

watch(query, () => load(true), {immediate: true})
const off = useItemsChanged().on(() => load(true))
onBeforeUnmount(off)

const listRef = useTemplateRef<HTMLElement>('listRef')
useInfiniteScroll(listRef, () => load(), {
    distance: 200,
    canLoadMore: () => !isLoading.value && page.value < pages.value
})
</script>

<template>
    <!-- On narrow windows the list and the opened card take turns. -->
    <aside class="flex-col w-full lg:w-80 shrink-0 border-r border-default min-h-0" :class="route.params.id ? 'hidden lg:flex' : 'flex'">
        <div class="h-(--ui-header-height) shrink-0 flex items-center gap-2 px-4 border-b border-default">
            <UDashboardSidebarToggle/>
            <h2 class="font-semibold text-highlighted">{{ props.title }}</h2>
            <UBadge :label="total" color="neutral" variant="subtle" size="sm"/>
        </div>
        <div class="p-3 border-b border-default">
            <UInput v-model="search" icon="i-lucide-search" placeholder="Ім'я, телефон або email" aria-label="Пошук" class="w-full" :loading="isLoading"/>
        </div>
        <div ref="listRef" class="flex-1 overflow-y-auto p-2 flex flex-col gap-1">
            <slot v-for="item in items" name="item" :item="item"/>
            <UEmpty v-if="!isLoading && !items.length" variant="naked" icon="i-lucide-search-x" :title="query ? 'Нічого не знайдено' : 'Список порожній'"/>
            <template v-if="isLoading && !items.length">
                <USkeleton v-for="i in 8" :key="i" class="h-14 w-full shrink-0"/>
            </template>
        </div>
    </aside>
</template>

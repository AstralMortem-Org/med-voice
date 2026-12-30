<script setup lang="ts">
import { parseDate, parseDateTime, type DateValue } from '@internationalized/date'

const props = defineProps<{time?: boolean}>()

// "2026-12-29", or with `time` "2026-12-29T09:30:00" in local time, exactly as the server stores it.
const model = defineModel<string>()

const value = computed({
  get: () => model.value ? (props.time ? parseDateTime(model.value) : parseDate(model.value)) : undefined,
  set: (date) => { model.value = date?.toString() }
})

const pickDay = (date: DateValue | undefined) => {
  if(date){
    const {year, month, day} = date
    value.value = (value.value?.set({year, month, day}) ?? date) as typeof value.value
  }
}
</script>

<template>
  <UInputDate :model-value="value as never" :granularity="time ? 'minute' : 'day'" :hour-cycle="24" class="w-full" @update:model-value="value = $event as typeof value">
    <template #trailing>
      <UPopover>
        <UButton color="neutral" variant="link" size="sm" icon="i-lucide-calendar" aria-label="Вибрати в календарі" class="px-0"/>
        <template #content>
          <UCalendar :model-value="value as never" class="p-2" @update:model-value="pickDay($event as DateValue)"/>
        </template>
      </UPopover>
    </template>
  </UInputDate>
</template>

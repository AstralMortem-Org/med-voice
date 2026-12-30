<script setup lang="ts">
import FullCalendar from '@fullcalendar/vue3'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import ukLocale from '@fullcalendar/core/locales/uk'
import type { CalendarOptions, EventInput } from '@fullcalendar/core'

const {$backend} = useNuxtApp()
const authStore = useAuthStore()

const loadEvents = async (start: string, end: string) => {
  const events: EventInput[] = []
  let page = 1, pages = 1
  do {
    const response = await $backend('/api/v1/med-records/', {
      query: {
        doctor_id: authStore.user.doctor_id,
        // The server stores local time without a timezone.
        examination_date__gte: start.slice(0, 19),
        examination_date__lt: end.slice(0, 19),
        page,
        size: 100
      },
      cache: 'no-cache'
    })
    events.push(...response.items.map(record => ({
      title: `${record.patient.last_name} ${record.patient.first_name}`,
      start: record.examination_date,
      url: `/records/${record.record_id}`
    })))
    pages = response.pages ?? 1
  } while (page++ < pages)
  return events
}

const calendarOptions: CalendarOptions = {
  plugins: [dayGridPlugin, timeGridPlugin],
  locale: ukLocale,
  initialView: 'timeGridWeek',
  height: '100%',
  nowIndicator: true,
  allDaySlot: false,
  scrollTime: '08:00:00',
  defaultTimedEventDuration: '00:30:00',
  dayMaxEvents: true,
  headerToolbar: {
    left: 'prev,next today',
    center: 'title',
    right: 'dayGridMonth,timeGridWeek,timeGridDay'
  },
  events: ({startStr, endStr}, success, failure) => {
    loadEvents(startStr, endStr).then(success).catch((error) => {
      backendError(error)
      failure(error)
    })
  },
  eventClick(info) {
    info.jsEvent.preventDefault()
    navigateTo(info.event.url)
  }
}
</script>

<template>
  <div class="flex flex-col gap-4 h-full">
    <div class="flex justify-end">
      <MedRecordAdd/>
    </div>
    <div class="flex-1 min-h-96">
      <FullCalendar :options="calendarOptions"/>
    </div>
  </div>
</template>

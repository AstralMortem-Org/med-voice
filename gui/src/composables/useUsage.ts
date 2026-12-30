import type { components } from '#open-fetch-schemas/backend'

type Usage = components['schemas']['UsageRead']

const sum = (items: Usage[], value: (item: Usage) => number) => items.reduce((total, item) => total + value(item), 0)

/** Requests and costs of all clinics for a period, from Langfuse. */
export const useUsage = async () => {
  const days = useState('usage_days', () => 30)
  const {data, error, status, refresh} = await useBackend('/api/v1/platform/usage', {
    query: computed(() => ({days: days.value})), lazy: true, cache: 'no-store'
  })

  const total = (slug?: string) => {
    const items = (data.value?.items ?? []).filter(item => !slug || item.clinic === slug)
    return {
      requests: sum(items, item => item.requests),
      failed: sum(items, item => item.failed),
      minutes: Math.round(sum(items, item => item.name === 'transcription' ? item.input : 0) / 60),
      tokens: sum(items, item => item.name === 'transcription' ? 0 : item.input + item.output),
      cost: sum(items, item => item.cost)
    }
  }

  return {data, error, status, refresh, days, total}
}

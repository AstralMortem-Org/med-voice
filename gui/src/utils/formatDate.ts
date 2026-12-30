export const formatDate = (date: string) => new Date(date + 'T00:00').toLocaleDateString('uk-UA')

export const formatDateTime = (date: string) => new Date(date).toLocaleString('uk-UA', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
})

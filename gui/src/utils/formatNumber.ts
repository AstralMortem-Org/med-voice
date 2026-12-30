export const formatNumber = (value: number) => value.toLocaleString('uk')
export const formatCost = (value: number) => value.toLocaleString('uk', {style: 'currency', currency: 'USD', maximumFractionDigits: 4})

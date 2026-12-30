const plural = new Intl.PluralRules('uk')
const YEARS: Partial<Record<Intl.LDMLPluralRule, string>> = {one: 'рік', few: 'роки'}

export function getAge(date: string | undefined, today = new Date()) {
    if(!date) return ''
    const [year, month, day] = date.split('-').map(Number) as [number, number, number]
    const hadBirthday = today.getMonth() + 1 > month || (today.getMonth() + 1 === month && today.getDate() >= day)
    const age = today.getFullYear() - year - (hadBirthday ? 0 : 1)
    return `${age} ${YEARS[plural.select(age)] ?? 'років'}`
}

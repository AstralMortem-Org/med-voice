import { UBadge } from '#components'

const VISIT_MS = 30 * 60 * 1000

export default (date: string) => {
    const passed = Date.now() - new Date(date).getTime()
    if (passed < 0) {
        return h(UBadge, { label: "Заплановано", color: "info", variant: "subtle" })
    }
    if (passed < VISIT_MS) {
        return h(UBadge, { label: "Прямо зараз", color: "warning", variant: "subtle" })
    }
    return h(UBadge, { label: "Завершено", color: "success", variant: "subtle" })
}

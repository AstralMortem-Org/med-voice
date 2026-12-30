import { useEventBus } from '@vueuse/core'

/** Fired after any create, update or delete, so lists outside the page can reload. */
export const useItemsChanged = () => useEventBus('items-changed')

import { isTauri } from '@tauri-apps/api/core'

/** The admin panel of the whole platform has its own domain; no clinic can be called "admin". */
export const isPanel = () => !isTauri() && window.location.hostname.startsWith('admin.')

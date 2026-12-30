import { createGlobalState, useLocalStorage } from '@vueuse/core'

// One shared ref: separate useLocalStorage refs sync a tick late, so the first request after login had no token.
export const useAuthToken = createGlobalState(() => useLocalStorage('auth_token', ''))

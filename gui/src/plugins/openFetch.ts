import type { paths } from '#open-fetch-schemas/backend'

export default defineNuxtPlugin({
  enforce: 'pre', // clients will be ready to use by other plugins, Pinia stores etc.
  async setup() {
    const {url, reconnect} = useClinic()
    // The admin panel belongs to no clinic.
    if(isPanel()) url.value = window.location.origin
    else await reconnect()
    const token = useAuthToken()

    return {
      provide: {
        // Built per request: the token changes on login and the clinic may be chosen later.
        backend: createOpenFetch<paths>(options => ({
          ...options,
          baseURL: url.value,
          headers: {Authorization: `Bearer ${token.value}`}
        }))
      }
    }
  }
})

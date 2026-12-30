import type { FetchError } from 'ofetch'

/** Shows the error; after an expired login returns to the login page. */
export const usePanelError = () => {
  const token = useAuthToken()
  return async (error: unknown) => {
    backendError(error)
    if((error as FetchError).statusCode === 401){
      token.value = ''
      await navigateTo('/platform/login')
    }
  }
}

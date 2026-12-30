import { isTauri } from '@tauri-apps/api/core'
import { useLocalStorage } from '@vueuse/core'
import type { FetchError } from 'ofetch'
import type { components } from '#open-fetch-schemas/backend'

type Clinic = components['schemas']['TenantRead']

/** The server of the current clinic: the site itself in a browser, the address from the settings in the desktop app. */
export const useClinic = () => {
  const url = useState('url', () => '')
  const clinic = useState<Clinic | null>('clinic', () => null)
  const isOffline = useState('clinic_offline', () => false)
  const reason = useState('clinic_reason', () => '') // why the server refused, e.g. a suspended clinic
  const saved = useLocalStorage('server_url', '')

  const connect = async (address: string) => {
    const origin = serverUrl(address)
    clinic.value = null
    isOffline.value = false
    reason.value = ''
    if(!origin) return false
    try{
      clinic.value = await $fetch<Clinic>('/api/v1/tenants/current', {baseURL: origin, timeout: 15000})
    }catch(error){
      const {statusCode, data} = error as FetchError
      isOffline.value = statusCode !== 404 && statusCode !== 403
      if(statusCode === 403) reason.value = data?.error?.extra?.extra_msg ?? ''
      return false
    }
    if(isTauri()){
      // The login belongs to the previous clinic, another server must not receive it.
      if(saved.value !== origin) useAuthToken().value = ''
      saved.value = origin
    }
    url.value = origin
    return true
  }

  const reconnect = () => connect(isTauri() ? saved.value : window.location.origin)

  return {url, clinic, isOffline, reason, saved, connect, reconnect}
}

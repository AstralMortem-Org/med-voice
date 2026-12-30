import type { FetchError } from 'ofetch'

export default defineNuxtRouteMiddleware(async (to) => {
    if(isPanel()){
        if(!to.path.startsWith('/platform')) return navigateTo('/platform')
        if(!useAuthToken().value && to.path !== '/platform/login') return navigateTo('/platform/login')
        return
    }
    if(to.path.startsWith('/platform')) return navigateTo('/')

    const authStore = useAuthStore()
    const token = useAuthToken()
    const isLogin = to.path.startsWith('/auth/')

    if(token.value && !authStore.isAuthenticated){
        try{
            await authStore.fetchMe();
        }catch(error){
            if((error as FetchError).statusCode === 401){
                token.value = ''
            }else if(!isLogin){
                backendError(error)
            }
        }
    }

    if(!authStore.isAuthenticated && !isLogin){
        return navigateTo('/auth/login')
    }
    if(authStore.isAuthenticated && isLogin && token.value){
        return navigateTo('/')
    }
})


import type { components } from '#open-fetch-schemas/backend';
import { defineStore } from "pinia";

export const useAuthStore = defineStore('auth', {
    state: () => ({
        user: {} as components["schemas"]["DoctorDetailRead"],
        isPending: false
    }),
    actions: {
        async login(username: string, password: string){
            const form = new FormData()
            form.append("username", username)
            form.append("password", password)
            const {$backend} = useNuxtApp()
            try{
                this.isPending = true
                const response = await $backend('/api/v1/auth/login', {
                    method: 'POST',
                    body: form as never,
                    cache: 'no-cache',
                })
                useAuthToken().value = response.access_token
                await this.fetchMe()
            }finally{
                this.isPending = false
            }
        },
        async fetchMe(){
            const {$backend} = useNuxtApp()
            this.user = await $backend('/api/v1/auth/me', {cache: 'no-cache'})
        },
        async logout(){
            // The token only lives here, so logging out must work offline and with an expired token.
            useAuthToken().value = ''
            await navigateTo('/auth/login')
            this.user = {} as components["schemas"]["DoctorDetailRead"]
        },
        hasAccess(action:string, resouce?: string | undefined ){
            if(this.isAuthenticated){
                if(resouce){
                    return this.user.role.permissions?.some(p => p.resource === resouce && p.action === action) ?? false
                }
                return true
            }
            return false
            
            
        }
    },
    getters: {
        isAuthenticated: (state) => Object.keys(state.user).length > 0,
        role: (state) => state.user.role.name
    }
})

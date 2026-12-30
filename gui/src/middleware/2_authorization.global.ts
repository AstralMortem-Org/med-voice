export default defineNuxtRouteMiddleware((to) => {
    const {resource, action} = to.meta as {resource?: string, action?: string}

    if (resource && !useAuthStore().hasAccess(action ?? "retrieve", resource)){
        return abortNavigation({statusCode: 403, statusMessage: 'Недостатньо прав для перегляду цієї сторінки'})
    }
})

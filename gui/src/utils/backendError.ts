import type { FetchError } from "ofetch"

const TITLES: Record<number, string> = {
    400: 'Не вдалося виконати запит',
    401: 'Потрібно увійти знову',
    403: 'Недостатньо прав',
    404: 'Не знайдено',
    409: 'Дію неможливо виконати',
    422: 'Перевірте введені дані',
    429: 'Забагато спроб',
}

export default function (error: unknown){
    const {statusCode, data, message} = error as FetchError
    let title = 'Помилка'
    let description: string | undefined = message

    if(statusCode){
        title = TITLES[statusCode] ?? `Помилка сервера (${statusCode})`
        const reason = data?.error?.extra?.extra_msg
        if(statusCode === 409 && data?.error?.code === 'conflict'){
            description = "Такі дані вже існують або пов'язані з іншими записами"
        }else if(data?.detail instanceof Array){
            description = data.detail.map((e: {loc: string[], msg: string}) => `${e.loc.at(-1)}: ${e.msg}`).join('\n')
        }else{
            description = reason
        }
    }else if((error as FetchError).request){
        title = 'Сервер недоступний'
        description = "Перевірте з'єднання з мережею та спробуйте ще раз"
    }

    useToast().add({ title, description, color: 'error', icon: 'i-lucide-circle-alert' })
    console.error(error)
}

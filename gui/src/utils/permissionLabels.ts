const RESOURCES: Record<string, string> = {
  doctors: 'Лікарі',
  patients: 'Пацієнти',
  departments: 'Відділення',
  medical_records: 'Мед. записи',
  transcriptions: 'Транскрипції',
  files: 'Файли',
  roles: 'Ролі',
  models: 'Розпізнавання'
}
const ACTIONS: Record<string, string> = {
  create: 'Створення',
  retrieve: 'Перегляд',
  update: 'Зміна',
  delete: 'Видалення',
  upload: 'Завантаження'
}

export const resourceLabel = (resource: string) => RESOURCES[resource] ?? resource
export const actionLabel = (action: string) => ACTIONS[action] ?? action

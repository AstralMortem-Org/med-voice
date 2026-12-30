export const validateRequired = (state: object, required: string[]) => required
  .filter(name => [undefined, null, ''].includes((state as Record<string, never>)[name]))
  .map(name => ({name, message: "Обов'язкове поле"}))

/** The first administrator of a clinic, or another one. */
export const validateAdmin = (admin: {password?: string}) => [
  ...validateRequired(admin, ['last_name', 'first_name', 'birth_data', 'gender', 'phone_number', 'email', 'password']),
  ...(admin.password && admin.password.length < 8 ? [{name: 'password', message: 'Щонайменше 8 символів'}] : [])
]

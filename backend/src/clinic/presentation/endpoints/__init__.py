from clinic.presentation.endpoints import auth, records, staff

routers = [auth.router, staff.doctors, staff.departments, staff.roles, staff.permissions, *records.routers]
media_router = records.media

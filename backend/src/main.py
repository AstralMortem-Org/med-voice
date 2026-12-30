"""Composition root: the only place that knows every module."""

from clinic.presentation.endpoints import media_router, routers
from clinic.presentation.errors import ERROR_STATUS as CLINIC_ERRORS
from shared.presentation.app import create_app
from speech.presentation.endpoints import router as speech_router
from speech.presentation.errors import ERROR_STATUS as SPEECH_ERRORS
from speech.presentation.platform import router as platform_speech_router
from speech.presentation.providers import warm_up
from tenants.presentation.endpoints import router as tenants_router
from tenants.presentation.errors import ERROR_STATUS as TENANT_ERRORS
from tenants.presentation.platform import login_router
from tenants.presentation.platform import router as platform_router

app = create_app(
    api_routers=[tenants_router, *routers, speech_router, login_router, platform_router, platform_speech_router],
    root_routers=[media_router],
    error_statuses=[TENANT_ERRORS, CLINIC_ERRORS, SPEECH_ERRORS],
    on_startup=[warm_up],
)

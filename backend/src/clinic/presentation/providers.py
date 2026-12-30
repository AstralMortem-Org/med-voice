from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from clinic.application.ports import IClinicUnitOfWork, IHasher, IMediaStorage, ITokens
from clinic.infrastructure.hasher import PwdlibHasher
from clinic.infrastructure.jwt_tokens import JWTTokens
from clinic.infrastructure.media import EncryptedMediaStorage
from clinic.infrastructure.uow import SAClinicUnitOfWork
from shared.domain.pagination import PageParams
from shared.infrastructure.config import get_config
from shared.infrastructure.db import get_engine
from shared.presentation.schemas import page_params
from tenants.presentation.security import TenantDep

# Everything below belongs to the clinic of the current request.


async def get_uow(tenant: TenantDep) -> IClinicUnitOfWork:
    return SAClinicUnitOfWork(get_engine(), tenant.schema)


async def get_tokens(tenant: TenantDep) -> ITokens:
    return JWTTokens(get_config(), tenant.tenant_id)


async def get_operator_tokens() -> ITokens:
    """For the staff of the platform: no clinic accepts these."""
    return JWTTokens(get_config(), "platform")


async def get_storage(tenant: TenantDep) -> IMediaStorage:
    return EncryptedMediaStorage(get_config().MEDIA_DIR / tenant.schema, get_config().DATA_ENCRYPTION_KEY)


@lru_cache
def get_hasher() -> IHasher:
    return PwdlibHasher()


UOWDep = Annotated[IClinicUnitOfWork, Depends(get_uow)]
TokensDep = Annotated[ITokens, Depends(get_tokens)]
OperatorTokensDep = Annotated[ITokens, Depends(get_operator_tokens)]
StorageDep = Annotated[IMediaStorage, Depends(get_storage)]
HasherDep = Annotated[IHasher, Depends(get_hasher)]
PageDep = Annotated[PageParams, Depends(page_params)]

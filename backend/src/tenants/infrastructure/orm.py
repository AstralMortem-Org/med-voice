from sqlalchemy import UUID, Boolean, Column, String, Table, Text

from shared.infrastructure.db import mapper_registry, timestamps
from tenants.domain.entities import Operator, Tenant

SCHEMA = "platform"

tenants = Table(
    "tenants",
    mapper_registry.metadata,
    Column("tenant_id", UUID(as_uuid=True), primary_key=True),
    Column("slug", String(40), nullable=False, unique=True),
    Column("name", String(200), nullable=False),
    Column("asr_model", String(100)),
    Column("is_active", Boolean, nullable=False),
    *timestamps(),
    schema=SCHEMA,
)
operators = Table(
    "operators",
    mapper_registry.metadata,
    Column("operator_id", UUID(as_uuid=True), primary_key=True),
    Column("email", String(150), nullable=False, unique=True),
    Column("hashed_password", Text, nullable=False),
    *timestamps(),
    schema=SCHEMA,
)
mapper_registry.map_imperatively(Tenant, tenants)
mapper_registry.map_imperatively(Operator, operators)

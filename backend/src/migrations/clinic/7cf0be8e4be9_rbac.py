"""RBAC

Revision ID: 7cf0be8e4be9
Revises: ae8d6449574b
Create Date: 2025-05-27 17:12:56.900424

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7cf0be8e4be9'
down_revision: Union[str, None] = 'ae8d6449574b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Ids are the positions in these lists, starting from 1.
PERMISSIONS = [
    f"{resource}:{action}"
    for resource, actions in {
        "doctors": "create retrieve update delete",
        "patients": "create retrieve update delete",
        "departments": "create retrieve update delete",
        "medical_records": "create retrieve update delete",
        "transcriptions": "create retrieve delete",
        "files": "upload delete",
        "roles": "create retrieve update delete",
        "permissions": "create retrieve update delete",
    }.items()
    for action in actions.split()
]
ROLES = {
    "ADMIN": range(1, 30),
    "DEPARTMENT_HEAD": range(1, 21),
    "DOCTOR": [2, 3, 5, 6, 7, 8, 10, 13, 14, 15, 16, 17, 18, 19, 20],
    "INTERN": [2, 5, 6, 7, 8, 9, 10, 14, 17, 18, 20],
}


def upgrade() -> None:
    bind = op.get_bind()
    permission_ids = [
        bind.scalar(
            sa.text("INSERT INTO permissions (resource, action) VALUES (:resource, :action) RETURNING permission_id"),
            dict(zip(("resource", "action"), permission.split(":"))),
        )
        for permission in PERMISSIONS
    ]
    for name, positions in ROLES.items():
        role_id = bind.scalar(sa.text("INSERT INTO roles (name) VALUES (:name) RETURNING role_id"), {"name": name})
        bind.execute(
            sa.text("INSERT INTO role_permissions (role_id, permission_id) VALUES (:role_id, :permission_id)"),
            [{"role_id": role_id, "permission_id": permission_ids[i - 1]} for i in positions],
        )


def downgrade() -> None:
    op.execute("DELETE FROM permissions WHERE true")
    op.execute("DELETE FROM roles WHERE true")

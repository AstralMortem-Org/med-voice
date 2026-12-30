"""Permission to manage speech models

Revision ID: b3d5a1c7e204
Revises: 7cf0be8e4be9
Create Date: 2026-12-29 18:30:00

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'b3d5a1c7e204'
down_revision: Union[str, None] = '7cf0be8e4be9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("INSERT INTO permissions (resource, action) VALUES ('models', 'update')")
    # Everyone who manages roles is an administrator, even if the role was renamed.
    op.execute("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT rp.role_id, new.permission_id
        FROM role_permissions rp
        JOIN permissions old ON old.permission_id = rp.permission_id
        CROSS JOIN permissions new
        WHERE old.resource = 'roles' AND old.action = 'update'
          AND new.resource = 'models' AND new.action = 'update'
    """)


def downgrade() -> None:
    op.execute("DELETE FROM permissions WHERE resource = 'models' AND action = 'update'")

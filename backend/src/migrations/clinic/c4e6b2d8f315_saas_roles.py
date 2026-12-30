"""Director and head roles; permissions become a fixed list

Revision ID: c4e6b2d8f315
Revises: b3d5a1c7e204
"""

import sqlalchemy as sa
from alembic import op

revision = "c4e6b2d8f315"
down_revision = "b3d5a1c7e204"
branch_labels = None
depends_on = None

# What each new role may NOT do; everything else is allowed.
ROLES = {
    "DIRECTOR": "resource = 'models' OR (resource = 'roles' AND action <> 'retrieve')",
    "HEAD": """
        resource IN ('models', 'roles') OR (resource = 'files' AND action = 'delete')
        OR (resource = 'departments' AND action <> 'retrieve') OR (resource = 'doctors' AND action = 'delete')
    """,
}


def upgrade() -> None:
    # Clinics choose permissions for their roles, but a new permission would do nothing.
    op.execute("DELETE FROM permissions WHERE resource = 'permissions'")
    for name, denied in ROLES.items():
        insert = sa.text("INSERT INTO roles (name) VALUES (:name) ON CONFLICT DO NOTHING RETURNING role_id")
        role_id = op.get_bind().scalar(insert, {"name": name})
        if role_id is not None:  # the clinic may already have its own role with this name
            op.get_bind().execute(
                sa.text(
                    "INSERT INTO role_permissions (role_id, permission_id) "
                    f"SELECT :role_id, permission_id FROM permissions WHERE NOT ({denied})"
                ),
                {"role_id": role_id},
            )


def downgrade() -> None:
    op.execute("DELETE FROM roles WHERE name IN ('DIRECTOR', 'HEAD')")
    op.execute("""
        INSERT INTO permissions (resource, action)
        VALUES ('permissions', 'create'), ('permissions', 'retrieve'), ('permissions', 'update'), ('permissions', 'delete')
    """)
    op.execute("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT 1, permission_id FROM permissions WHERE resource = 'permissions'
    """)

"""Create enterprise security tables."""

from alembic import op

revision = "b14a20261215"
down_revision = "05961ee54773"
branch_labels = None
depends_on = None


def upgrade():

    op.execute("""
        CREATE TABLE users (
            id UUID PRIMARY KEY,
            username VARCHAR(80) NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role VARCHAR(20) NOT NULL
                CHECK (role IN ('ADMIN','ANALYST','VIEWER')),
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("""
        CREATE TABLE auth_sessions (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id),
            refresh_hash VARCHAR(64) NOT NULL UNIQUE,
            expires_at TIMESTAMPTZ NOT NULL,
            revoked_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("""
        CREATE INDEX idx_auth_sessions_user
        ON auth_sessions(user_id)
    """)

    op.execute("""
        CREATE TABLE audit_logs (
            id UUID PRIMARY KEY,
            user_id UUID REFERENCES users(id),
            action VARCHAR(100) NOT NULL,
            resource TEXT NOT NULL,
            status_code INTEGER NOT NULL,
            created_at TIMESTAMPTZ NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("""
        CREATE INDEX idx_audit_created_at
        ON audit_logs(created_at)
    """)


def downgrade():

    op.execute("DROP TABLE audit_logs")
    op.execute("DROP TABLE auth_sessions")
    op.execute("DROP TABLE users")

"""create risk alerts and reconciliation tables

Revision ID: 05961ee54773
Revises: d2009f70bf85
"""

from alembic import op


revision = "05961ee54773"
down_revision = "d2009f70bf85"
branch_labels = None
depends_on = None


def upgrade():

    op.execute("""
        CREATE TABLE risk_assessments (
            id UUID PRIMARY KEY,
            transaction_id UUID NOT NULL
                REFERENCES transactions(id),
            model_score DOUBLE PRECISION NOT NULL
                CHECK (model_score BETWEEN 0 AND 1),
            risk_score DOUBLE PRECISION NOT NULL
                CHECK (risk_score BETWEEN 0 AND 100),
            risk_level VARCHAR(20) NOT NULL
                CHECK (risk_level IN ('LOW', 'HIGH')),
            fraud_flag BOOLEAN NOT NULL,
            decision_threshold DOUBLE PRECISION NOT NULL
                CHECK (decision_threshold BETWEEN 0 AND 1),
            model_name VARCHAR(100) NOT NULL,
            model_version VARCHAR(30) NOT NULL,
            input_snapshot JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("""
        CREATE INDEX idx_risk_transaction
        ON risk_assessments(transaction_id)
    """)

    op.execute("""
        CREATE INDEX idx_risk_level
        ON risk_assessments(risk_level)
    """)

    op.execute("""
        CREATE TABLE fraud_alerts (
            id UUID PRIMARY KEY,
            assessment_id UUID NOT NULL UNIQUE
                REFERENCES risk_assessments(id),
            transaction_id UUID NOT NULL
                REFERENCES transactions(id),
            severity VARCHAR(20) NOT NULL
                CHECK (severity IN ('HIGH', 'CRITICAL')),
            status VARCHAR(30) NOT NULL DEFAULT 'OPEN'
                CHECK (status IN (
                    'OPEN',
                    'INVESTIGATING',
                    'RESOLVED',
                    'FALSE_POSITIVE'
                )),
            description TEXT NOT NULL,
            assigned_to VARCHAR(100),
            resolution_notes TEXT,
            created_at TIMESTAMPTZ NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("""
        CREATE INDEX idx_alert_status
        ON fraud_alerts(status)
    """)

    op.execute("""
        CREATE INDEX idx_alert_transaction
        ON fraud_alerts(transaction_id)
    """)

    op.execute("""
        CREATE TABLE reconciliation_records (
            id UUID PRIMARY KEY,
            transaction_id UUID NOT NULL
                REFERENCES transactions(id),
            external_reference VARCHAR(100)
                NOT NULL UNIQUE,
            expected_amount NUMERIC(20, 2) NOT NULL
                CHECK (expected_amount >= 0),
            settled_amount NUMERIC(20, 2) NOT NULL
                CHECK (settled_amount >= 0),
            difference NUMERIC(20, 2) NOT NULL,
            currency VARCHAR(3) NOT NULL,
            status VARCHAR(20) NOT NULL
                CHECK (status IN (
                    'MATCHED',
                    'MISMATCHED'
                )),
            notes TEXT,
            created_at TIMESTAMPTZ NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        )
    """)

    op.execute("""
        CREATE INDEX idx_reconciliation_status
        ON reconciliation_records(status)
    """)

    op.execute("""
        CREATE INDEX idx_reconciliation_transaction
        ON reconciliation_records(transaction_id)
    """)


def downgrade():

    op.execute("DROP TABLE reconciliation_records")
    op.execute("DROP TABLE fraud_alerts")
    op.execute("DROP TABLE risk_assessments")

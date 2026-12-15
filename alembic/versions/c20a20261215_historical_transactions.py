"""Create historical transactions table.

Revision ID: c20a20261215
Revises: b14a20261215
"""

from alembic import op

revision = "c20a20261215"
down_revision = "b14a20261215"
branch_labels = None
depends_on = None


def upgrade():
    statements = r'''
CREATE TABLE IF NOT EXISTS historical_transactions (
	id BIGINT GENERATED ALWAYS AS IDENTITY (INCREMENT BY 1 START WITH 1 MINVALUE 1 MAXVALUE 9223372036854775807 CACHE 1 NO CYCLE), 
	step SMALLINT NOT NULL, 
	transaction_type VARCHAR(20) NOT NULL, 
	amount NUMERIC(20, 2) NOT NULL, 
	sender_account VARCHAR(50) NOT NULL, 
	sender_old_balance NUMERIC(20, 2) NOT NULL, 
	sender_new_balance NUMERIC(20, 2) NOT NULL, 
	receiver_account VARCHAR(50) NOT NULL, 
	receiver_old_balance NUMERIC(20, 2) NOT NULL, 
	receiver_new_balance NUMERIC(20, 2) NOT NULL, 
	is_fraud SMALLINT NOT NULL, 
	is_flagged_fraud SMALLINT NOT NULL, 
	dataset_source VARCHAR(50) NOT NULL, 
	ingested_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP, 
	CONSTRAINT historical_transactions_pkey PRIMARY KEY (id), 
	CONSTRAINT historical_transactions_amount_check CHECK (amount >= 0::numeric), 
	CONSTRAINT historical_transactions_is_flagged_fraud_check CHECK (is_flagged_fraud = ANY (ARRAY[0, 1])), 
	CONSTRAINT historical_transactions_is_fraud_check CHECK (is_fraud = ANY (ARRAY[0, 1])), 
	CONSTRAINT historical_transactions_receiver_new_balance_check CHECK (receiver_new_balance >= 0::numeric), 
	CONSTRAINT historical_transactions_receiver_old_balance_check CHECK (receiver_old_balance >= 0::numeric), 
	CONSTRAINT historical_transactions_sender_new_balance_check CHECK (sender_new_balance >= 0::numeric), 
	CONSTRAINT historical_transactions_sender_old_balance_check CHECK (sender_old_balance >= 0::numeric)
);

CREATE INDEX IF NOT EXISTS idx_historical_fraud ON historical_transactions (is_fraud);

CREATE INDEX IF NOT EXISTS idx_historical_receiver ON historical_transactions (receiver_account);

CREATE INDEX IF NOT EXISTS idx_historical_sender ON historical_transactions (sender_account);

CREATE INDEX IF NOT EXISTS idx_historical_step ON historical_transactions (step);

CREATE INDEX IF NOT EXISTS idx_historical_type ON historical_transactions (transaction_type);
'''
    for statement in statements.split(";"):
        if statement.strip():
            op.execute(statement.strip())


def downgrade():
    raise RuntimeError(
        "Automatic downgrade disabled to protect historical data."
    )
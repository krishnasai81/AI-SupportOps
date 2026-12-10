-- Synthetic CloudDesk orders plus action execution audit trail.
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_number VARCHAR(80) NOT NULL UNIQUE,
    status VARCHAR(30) NOT NULL,
    items_summary TEXT NOT NULL,
    total_amount NUMERIC(10,2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'INR',
    placed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_orders_customer_id ON orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_order_number ON orders(order_number);

CREATE TABLE IF NOT EXISTS action_executions (
    id SERIAL PRIMARY KEY,
    ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    actor_user_id INTEGER NOT NULL REFERENCES users(id),
    action_type VARCHAR(60) NOT NULL,
    target_type VARCHAR(40) NOT NULL DEFAULT 'customer',
    target_id INTEGER NULL,
    status VARCHAR(30) NOT NULL,
    detail TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_action_executions_ticket_id ON action_executions(ticket_id);
CREATE INDEX IF NOT EXISTS ix_action_executions_customer_id ON action_executions(customer_id);
CREATE INDEX IF NOT EXISTS ix_action_executions_actor_user_id ON action_executions(actor_user_id);
CREATE INDEX IF NOT EXISTS ix_action_executions_action_type ON action_executions(action_type);
CREATE INDEX IF NOT EXISTS ix_action_executions_status ON action_executions(status);

-- Normalize legacy tickets so the removed workflow status is not retained.
UPDATE tickets SET status = 'in_progress' WHERE status = 'waiting_for_human';

CREATE TABLE IF NOT EXISTS workflow_runs (
    id SERIAL PRIMARY KEY,
    ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    actor_user_id INTEGER NOT NULL REFERENCES users(id),
    status VARCHAR(24) NOT NULL DEFAULT 'running',
    duration_ms INTEGER NULL,
    agent_trace JSON NOT NULL DEFAULT '[]',
    error TEXT NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP NULL
);
CREATE INDEX IF NOT EXISTS ix_workflow_runs_ticket_id ON workflow_runs(ticket_id);
CREATE INDEX IF NOT EXISTS ix_workflow_runs_actor_user_id ON workflow_runs(actor_user_id);
CREATE INDEX IF NOT EXISTS ix_workflow_runs_status ON workflow_runs(status);

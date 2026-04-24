CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    email VARCHAR(320) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tickets (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users (id),
    subject VARCHAR(500) NOT NULL,
    body TEXT NOT NULL,
    category VARCHAR(64) NOT NULL CHECK (
        category IN (
            'billing',
            'bug_report',
            'feature_request',
            'account_access',
            'technical_support',
            'other'
        )
    ),
    subcategory VARCHAR(120),
    priority VARCHAR(32) NOT NULL CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    sentiment VARCHAR(32) NOT NULL CHECK (sentiment IN ('frustrated', 'neutral', 'positive')),
    confidence DOUBLE PRECISION NOT NULL,
    status VARCHAR(32) NOT NULL CHECK (status IN ('open', 'pending_review', 'resolved')),
    summary TEXT NOT NULL,
    raw_llm_payload JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_tickets_user_id ON tickets (user_id);
CREATE INDEX IF NOT EXISTS ix_tickets_category ON tickets (category);
CREATE INDEX IF NOT EXISTS ix_tickets_status ON tickets (status);
CREATE INDEX IF NOT EXISTS ix_tickets_created_at ON tickets (created_at DESC);

CREATE TABLE IF NOT EXISTS ticket_responses (
    id UUID PRIMARY KEY,
    ticket_id UUID NOT NULL REFERENCES tickets (id),
    draft_text TEXT NOT NULL,
    source VARCHAR(16) NOT NULL CHECK (source IN ('llm', 'human')),
    status VARCHAR(16) NOT NULL CHECK (status IN ('draft', 'approved')),
    model_name VARCHAR(80),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_ticket_responses_ticket_created
    ON ticket_responses (ticket_id, created_at DESC);

CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY,
    ticket_id UUID REFERENCES tickets (id),
    action VARCHAR(64) NOT NULL,
    actor VARCHAR(32) NOT NULL CHECK (actor IN ('api', 'mcp', 'dashboard', 'system')),
    payload JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_audit_logs_ticket_id ON audit_logs (ticket_id);

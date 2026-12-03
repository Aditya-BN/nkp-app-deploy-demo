CREATE TABLE IF NOT EXISTS signatures (
    id        SERIAL PRIMARY KEY,
    name      TEXT NOT NULL,
    signed_by TEXT NOT NULL,
    signed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

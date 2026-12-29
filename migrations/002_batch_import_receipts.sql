BEGIN;

CREATE TABLE batch_import_receipts (
    store_id text NOT NULL REFERENCES stores (store_id),
    idempotency_key text NOT NULL CHECK (idempotency_key ~ '^[A-Za-z0-9_-]{1,128}$'),
    payload_sha256 bytea NOT NULL CHECK (octet_length(payload_sha256) = 32),
    batch_count integer NOT NULL CHECK (batch_count BETWEEN 1 AND 1000),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (store_id, idempotency_key)
);

COMMIT;

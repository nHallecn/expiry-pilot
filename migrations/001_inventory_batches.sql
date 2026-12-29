BEGIN;

CREATE TABLE stores (
    store_id text PRIMARY KEY CHECK (store_id ~ '^[A-Za-z0-9_-]{1,64}$')
);

CREATE TABLE inventory_batches (
    store_id text NOT NULL REFERENCES stores (store_id),
    batch_id text NOT NULL CHECK (batch_id ~ '^[A-Za-z0-9_-]{1,64}$'),
    sku text NOT NULL CHECK (sku ~ '^[A-Za-z0-9_-]{1,64}$'),
    cutoff_utc timestamptz NOT NULL CHECK (isfinite(cutoff_utc)),
    quantity integer NOT NULL CHECK (quantity BETWEEN 0 AND 999999999),
    unit_grams integer NOT NULL CHECK (unit_grams BETWEEN 1 AND 999999999),
    PRIMARY KEY (store_id, batch_id)
);

COMMIT;

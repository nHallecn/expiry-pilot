BEGIN;

INSERT INTO stores VALUES ('demo');

DO $$
DECLARE
    digest bytea := decode(repeat('ab', 32), 'hex');
    batches jsonb := '[{"batch_id":"b1","store_id":"ignored","sku":"sku-1",
        "cutoff_utc":"2026-12-31T00:00:00Z","quantity":2,"unit_grams":250}]';
BEGIN
    IF import_inventory_batches('demo', 'request-1', digest, batches) <> 1
        OR import_inventory_batches('demo', 'request-1', digest, batches) <> 1 THEN
        RAISE EXCEPTION 'Expected original batch count on first call and retry';
    END IF;

    IF (SELECT count(*) FROM inventory_batches WHERE store_id = 'demo') <> 1 THEN
        RAISE EXCEPTION 'Expected one store-scoped batch after retry';
    END IF;

    BEGIN
        PERFORM import_inventory_batches('demo', 'request-1', decode(repeat('cd', 32), 'hex'), batches);
        RAISE EXCEPTION 'Expected an error for reused key with a different digest';
    EXCEPTION WHEN invalid_parameter_value THEN NULL;
    END;

    BEGIN
        PERFORM import_inventory_batches('demo', 'request-2', digest, batches);
        RAISE EXCEPTION 'Expected an error for a duplicate batch';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    IF EXISTS (SELECT 1 FROM batch_import_receipts WHERE idempotency_key = 'request-2') THEN
        RAISE EXCEPTION 'Failed import left a successful receipt';
    END IF;
END;
$$;

ROLLBACK;

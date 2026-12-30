BEGIN;

INSERT INTO stores VALUES ('demo'), ('other');
INSERT INTO batch_import_receipts (store_id, idempotency_key, payload_sha256, batch_count)
VALUES
    ('demo', 'request-1', decode(repeat('ab', 32), 'hex'), 2),
    ('other', 'request-1', decode(repeat('cd', 32), 'hex'), 1);

DO $$
BEGIN
    BEGIN
        INSERT INTO batch_import_receipts
            (store_id, idempotency_key, payload_sha256, batch_count)
        VALUES ('demo', 'request-1', decode(repeat('cd', 32), 'hex'), 1);
        RAISE EXCEPTION 'Duplicate store and idempotency key was accepted';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO batch_import_receipts
            (store_id, idempotency_key, payload_sha256, batch_count)
        VALUES ('demo', 'request-2', decode('ab', 'hex'), 1);
        RAISE EXCEPTION 'Invalid digest length was accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
END;
$$;

ROLLBACK;

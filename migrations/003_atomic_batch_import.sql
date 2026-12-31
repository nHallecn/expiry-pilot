BEGIN;

-- The service must authorize p_store_id and compute p_digest before calling.
CREATE FUNCTION import_inventory_batches(
    p_store_id text, p_key text, p_digest bytea, p_batches jsonb
) RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    imported_count integer;
    existing_digest bytea;
BEGIN
    IF jsonb_typeof(p_batches) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'Expected a JSON batch array' USING ERRCODE = '22023';
    END IF;

    INSERT INTO batch_import_receipts (store_id, idempotency_key, payload_sha256, batch_count)
    VALUES (p_store_id, p_key, p_digest, jsonb_array_length(p_batches))
    ON CONFLICT (store_id, idempotency_key) DO NOTHING
    RETURNING batch_count INTO imported_count;

    IF NOT FOUND THEN
        SELECT payload_sha256, batch_count INTO STRICT existing_digest, imported_count
        FROM batch_import_receipts
        WHERE store_id = p_store_id AND idempotency_key = p_key;

        IF existing_digest IS DISTINCT FROM p_digest THEN
            RAISE EXCEPTION 'Import key already used with a different payload'
                USING ERRCODE = '22023';
        END IF;
        RETURN imported_count;
    END IF;

    INSERT INTO inventory_batches (store_id, batch_id, sku, cutoff_utc, quantity, unit_grams)
    SELECT p_store_id, batch_id, sku, cutoff_utc, quantity, unit_grams
    FROM jsonb_to_recordset(p_batches) AS batch(
        batch_id text, sku text, cutoff_utc timestamptz, quantity integer, unit_grams integer
    );

    RETURN imported_count;
END;
$$;

COMMIT;

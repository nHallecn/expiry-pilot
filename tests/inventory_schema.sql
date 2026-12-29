BEGIN;

INSERT INTO stores VALUES ('demo'), ('other');
INSERT INTO inventory_batches VALUES
    ('demo', 'batch-1', 'sku-1', '2026-12-28T18:00:00Z', 0, 250),
    ('other', 'batch-1', 'sku-1', '2026-12-29T18:00:00Z', 12, 250);

DO $$
BEGIN
    BEGIN
        INSERT INTO inventory_batches SELECT * FROM inventory_batches WHERE store_id = 'demo';
        RAISE EXCEPTION 'Duplicate batch was accepted';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO inventory_batches VALUES ('missing', 'batch-2', 'sku-1', now(), 1, 250);
        RAISE EXCEPTION 'Unknown store was accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO inventory_batches VALUES ('demo', 'batch-2', 'sku-1', now(), 1, 0);
        RAISE EXCEPTION 'Zero unit weight was accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
END;
$$;

ROLLBACK;

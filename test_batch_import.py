import unittest
from datetime import timezone
from pathlib import Path

from batch_import import MAX_BYTES, MAX_ROWS, parse_batches

HEADER = "store_id,batch_id,sku,cutoff_utc,quantity,unit_grams\n"
ROW = "demo,batch-1,sku-1,2026-12-28T18:00:00Z,0,250\n"


class BatchImportTests(unittest.TestCase):
    def test_imports_utc_batches_and_allows_same_batch_id_across_stores(self):
        fixture = Path(__file__).with_name("fixtures") / "synthetic_batches.csv"
        batches = parse_batches(fixture.read_bytes())
        self.assertEqual([batch.store_id for batch in batches], ["demo", "other"])
        self.assertEqual(batches[0].cutoff_utc.tzinfo, timezone.utc)
        self.assertEqual((batches[0].quantity, batches[0].unit_grams), (0, 250))

    def test_rejects_invalid_rows(self):
        for row in (ROW + ROW, ROW.replace("250", "NaN"), ROW.replace("250", "0"),
                    ROW.replace("12-28", "02-30"), ROW.replace("00Z", "00"),
                    ROW.rstrip() + ",extra\n", '"unterminated'):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_batches((HEADER + row).encode())

    def test_rejects_missing_data_and_excess_input(self):
        for payload in (b"", HEADER.encode(), b"\xff", b"x" * (MAX_BYTES + 1)):
            with self.subTest(size=len(payload)), self.assertRaises(ValueError):
                parse_batches(payload)
        rows = "".join(ROW.replace("batch-1", f"batch-{i}") for i in range(MAX_ROWS + 1))
        with self.assertRaisesRegex(ValueError, "row limit"):
            parse_batches((HEADER + rows).encode())

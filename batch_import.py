"""Validate the synthetic ExpiryPilot batch CSV before any storage writes."""

import csv
import re
from dataclasses import dataclass
from datetime import datetime
from io import StringIO

MAX_BYTES = 256 * 1024
MAX_ROWS = 1_000
COLUMNS = ("store_id", "batch_id", "sku", "cutoff_utc", "quantity", "unit_grams")


@dataclass(frozen=True)
class Batch:
    store_id: str
    batch_id: str
    sku: str
    cutoff_utc: datetime
    quantity: int
    unit_grams: int


def parse_batches(payload: bytes) -> list[Batch]:
    """Return validated batches, or raise ValueError without returning partial data."""
    if len(payload) > MAX_BYTES:
        raise ValueError("Batch CSV exceeds the size limit")

    batches = []
    seen = set()
    try:
        reader = csv.reader(StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
        if tuple(next(reader, ())) != COLUMNS:
            raise ValueError("Invalid batch CSV header")

        for row in reader:
            if len(batches) >= MAX_ROWS:
                raise ValueError("Batch CSV exceeds the row limit")
            if len(row) != len(COLUMNS):
                raise ValueError(f"Line {reader.line_num}: expected {len(COLUMNS)} columns")

            store_id, batch_id, sku, cutoff, quantity, unit_grams = row
            if not all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) for key in (store_id, batch_id, sku)):
                raise ValueError(f"Line {reader.line_num}: invalid batch identifier")
            key = (store_id, batch_id)
            if key in seen:
                raise ValueError(f"Line {reader.line_num}: duplicate store and batch ID")
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", cutoff):
                raise ValueError(f"Line {reader.line_num}: cutoff must use UTC YYYY-MM-DDTHH:MM:SSZ")
            try:
                cutoff_utc = datetime.fromisoformat(cutoff[:-1] + "+00:00")
            except ValueError:
                raise ValueError(f"Line {reader.line_num}: invalid cutoff date or time") from None
            if not all(re.fullmatch(r"[0-9]{1,9}", value) for value in (quantity, unit_grams)):
                raise ValueError(f"Line {reader.line_num}: quantity and unit grams must be integers")
            if int(unit_grams) == 0:
                raise ValueError(f"Line {reader.line_num}: unit grams must be positive")

            seen.add(key)
            batches.append(Batch(store_id, batch_id, sku, cutoff_utc, int(quantity), int(unit_grams)))
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError("Batch CSV must be valid UTF-8 CSV") from error

    if not batches:
        raise ValueError("Batch CSV contains no batches")
    return batches

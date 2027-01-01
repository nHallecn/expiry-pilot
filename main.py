"""Validate CSV uploads for the ExpiryPilot import preview."""

import hashlib
import os
import re
from dataclasses import asdict
from hmac import compare_digest

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from batch_import import MAX_BYTES, parse_batches

app = FastAPI(title="ExpiryPilot")


async def read_csv(request: Request) -> bytes:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "text/csv":
        raise HTTPException(415, "Send the batch file as text/csv")

    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Batch CSV exceeds the size limit")
        payload.extend(chunk)

    return bytes(payload)


def validated_batches(payload, store_id=None):
    try:
        batches = parse_batches(payload)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error

    if store_id is not None and any(batch.store_id != store_id for batch in batches):
        raise HTTPException(403, "All rows must belong to the authorized store")
    return batches


@app.post("/imports/validate")
async def validate_import(request: Request):
    return {"batch_count": len(validated_batches(await read_csv(request)))}


async def persist_import(dsn, store_id, key, digest, rows):
    import psycopg
    from psycopg.types.json import Jsonb

    try:
        async with await psycopg.AsyncConnection.connect(dsn, connect_timeout=5) as connection:
            result = await connection.execute(
                "SELECT import_inventory_batches(%s, %s, %s, %s)",
                (store_id, key, digest, Jsonb(rows)),
            )
            return (await result.fetchone())[0]
    except (psycopg.errors.UniqueViolation, psycopg.errors.InvalidParameterValue) as error:
        raise HTTPException(409, "Import conflicts with an existing batch or key") from error
    except psycopg.Error as error:
        raise HTTPException(503, "Import storage is unavailable") from error


@app.post("/imports")
async def import_batches(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False)),
):
    token = os.getenv("IMPORT_TOKEN", "")
    store_id = os.getenv("IMPORT_STORE_ID", "")
    dsn = os.getenv("DATABASE_URL", "")
    if len(token) < 32 or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", store_id) or not dsn:
        raise HTTPException(503, "Batch imports are unavailable")
    if credentials is None or not compare_digest(credentials.credentials.encode(), token.encode()):
        raise HTTPException(401, "Valid import credentials required", headers={"WWW-Authenticate": "Bearer"})

    key = request.headers.get("idempotency-key", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", key):
        raise HTTPException(422, "Invalid or missing Idempotency-Key")

    payload = await read_csv(request)
    rows = [
        {**asdict(batch), "cutoff_utc": batch.cutoff_utc.isoformat()}
        for batch in validated_batches(payload, store_id)
    ]
    count = await persist_import(dsn, store_id, key, hashlib.sha256(payload).digest(), rows)
    return {"batch_count": count}

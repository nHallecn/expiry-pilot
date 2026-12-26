"""Validate CSV uploads for the ExpiryPilot import preview."""

from fastapi import FastAPI, HTTPException, Request

from batch_import import MAX_BYTES, parse_batches

app = FastAPI(title="ExpiryPilot")


@app.post("/imports/validate")
async def validate_import(request: Request):
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "text/csv":
        raise HTTPException(415, "Send the batch file as text/csv")

    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Batch CSV exceeds the size limit")
        payload.extend(chunk)

    try:
        batches = parse_batches(bytes(payload))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error

    return {"batch_count": len(batches)}

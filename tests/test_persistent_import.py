import os
import unittest

from httpx import ASGITransport, AsyncClient

from main import app


class PersistentImportTests(unittest.IsolatedAsyncioTestCase):
    async def test_import_retry_conflict_and_rollback(self):
        headers = {
            "Authorization": f"Bearer {os.environ['IMPORT_TOKEN']}",
            "Idempotency-Key": "first",
            "Content-Type": "text/csv",
        }
        body = (
            b"store_id,batch_id,sku,cutoff_utc,quantity,unit_grams\n"
            b"demo,b1,sku-1,2027-01-03T18:00:00Z,2,250\n"
        )
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            created = await client.post("/imports", content=body, headers=headers)
            self.assertEqual(created.status_code, 200, created.text)
            self.assertEqual(created.json(), {"batch_count": 1})

            replay = await client.post("/imports", content=body, headers=headers)
            self.assertEqual(replay.status_code, 200, replay.text)
            self.assertEqual(replay.json(), created.json())

            changed = body.replace(b",2,250", b",3,250")
            conflict = await client.post("/imports", content=changed, headers=headers)
            self.assertEqual(conflict.status_code, 409, conflict.text)

            headers["Idempotency-Key"] = "second"
            duplicate = await client.post("/imports", content=body, headers=headers)
            self.assertEqual(duplicate.status_code, 409, duplicate.text)

            corrected = changed.replace(b",b1,", b",b2,")
            recovered = await client.post("/imports", content=corrected, headers=headers)
            self.assertEqual(recovered.status_code, 200, recovered.text)
            self.assertEqual(recovered.json(), {"batch_count": 1})

import unittest
from pathlib import Path

from httpx import ASGITransport, AsyncClient

from batch_import import MAX_BYTES
from main import app

URL = "/imports/validate"
HEADERS = {"Content-Type": "text/csv; charset=utf-8"}
FIXTURE = Path(__file__).with_name("fixtures") / "synthetic_batches.csv"


class ImportPreviewTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def test_accepts_the_synthetic_fixture(self):
        result = await self.client.post(URL, content=FIXTURE.read_bytes(), headers=HEADERS)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"batch_count": 2})

    async def test_rejects_invalid_csv(self):
        result = await self.client.post(URL, content=b"invalid", headers=HEADERS)
        self.assertEqual(result.status_code, 422)

    async def test_rejects_unsupported_media(self):
        result = await self.client.post(URL, json={})
        self.assertEqual(result.status_code, 415)

    async def test_enforces_size_limit_across_streamed_chunks(self):
        async def chunks():
            yield b"x" * MAX_BYTES
            yield b"x"

        result = await self.client.post(URL, content=chunks(), headers=HEADERS)
        self.assertEqual(result.status_code, 413)

"""Exercise the API against a real collector-format database without GPIO."""

from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

from temp_sensor.api import create_app

NOW = 1735689600  # 2025-01-01T00:00:00Z


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "room #1?.db"
        self.writer = sqlite3.connect(self.path)
        self.addCleanup(self.writer.close)
        self.writer.execute(
            "CREATE TABLE readings (timestamp INTEGER PRIMARY KEY, "
            "temperature REAL NOT NULL, humidity REAL)"
        )
        self.client = AsyncClient(
            transport=ASGITransport(app=create_app(self.path)), base_url="http://test"
        )
        self.addAsyncCleanup(self.client.aclose)

    async def test_empty(self):
        self.assertEqual((await self.client.get("/latest")).status_code, 404)
        self.assertEqual((await self.client.get("/readings")).json(), [])

    async def test_latest_during_write(self):
        self.writer.execute("INSERT INTO readings VALUES (?, 21.5, NULL)", (NOW,))
        self.writer.commit()
        self.writer.execute("INSERT INTO readings VALUES (?, 22, 43)", (NOW + 10,))
        self.assertEqual(
            (await self.client.get("/latest")).json(),
            {
                "timestamp": "2025-01-01T00:00:00Z",
                "temperature": 21.5,
                "humidity": None,
            },
        )
        self.writer.commit()
        self.assertEqual((await self.client.get("/latest")).json()["humidity"], 43)

    @patch("temp_sensor.api.time")
    async def test_history_window_and_order(self, clock):
        clock.time.return_value = NOW
        with self.writer:
            self.writer.executemany(
                "INSERT INTO readings VALUES (?, ?, 40)",
                [
                    (NOW + offset, i)
                    for i, offset in enumerate([-3601, -3600, -5, 0, 1])
                ],
            )
        for query, expected in [("?hours=1", [1, 2, 3]), ("?limit=2", [2, 3])]:
            rows = (await self.client.get("/readings" + query)).json()
            self.assertEqual([row["temperature"] for row in rows], expected)

    async def test_invalid_queries(self):
        for query in ("hours=0", "hours=169", "hours=x", "limit=-1", "limit=10001"):
            with self.subTest(query=query):
                self.assertEqual(
                    (await self.client.get("/readings?" + query)).status_code, 422
                )

    async def test_missing_database_is_never_created(self):
        path = self.path.with_name("missing.db")
        async with AsyncClient(
            transport=ASGITransport(app=create_app(path)), base_url="http://test"
        ) as client:
            for endpoint in ("/latest", "/readings"):
                response = await client.get(endpoint)
                self.assertEqual(response.status_code, 503)
                self.assertNotIn(str(path), response.text)
        self.assertFalse(path.exists())

    async def test_post_rejected(self):
        self.assertEqual((await self.client.post("/readings")).status_code, 405)
        self.assertEqual((await self.client.get("/readings")).json(), [])

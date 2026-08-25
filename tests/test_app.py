from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.analytics import dashboard, list_cameras, list_locations
from app.database import connect, initialize


class AnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "test.db"
        initialize(self.db_path)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_seed_creates_locations_and_cameras(self) -> None:
        with connect(self.db_path) as db:
            self.assertEqual(len(list_locations(db)), 3)
            self.assertGreaterEqual(len(list_cameras(db)), 7)

    def test_dashboard_returns_expected_kpis(self) -> None:
        with connect(self.db_path) as db:
            result = dashboard(db, 1, 7)
        self.assertGreater(result["kpis"]["visitors"], 0)
        self.assertGreater(result["kpis"]["avg_dwell"], 0)
        self.assertTrue(result["hourly"])
        self.assertTrue(result["daily"])

    def test_schema_contains_privacy_safe_events(self) -> None:
        with connect(self.db_path) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(analytics_events)")}
        self.assertNotIn("face", columns)
        self.assertNotIn("person_identity", columns)


if __name__ == "__main__":
    unittest.main()


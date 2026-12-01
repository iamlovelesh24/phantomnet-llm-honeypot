"""Tests for the persistent Member 3 telemetry service."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from telemetry import service


class TestTelemetryService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "telemetry.db"
        self.path_patcher = patch.object(service, "DATABASE_PATH", self.database)
        self.path_patcher.start()
        service.initialize_telemetry_db()

    def tearDown(self):
        self.path_patcher.stop()
        self.temp_dir.cleanup()

    def test_record_and_retrieve_event(self):
        event = service.record_event(
            session_id="session-a",
            event_type="filesystem",
            action="ls /",
            response={"entries": ["readme.txt"]},
            behavior={"category": "file_discovery"},
            risk_level="low",
            risk_score=20,
        )
        self.assertTrue(event["event_id"])
        rows = service.get_events(session_id="session-a")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["action"], "ls /")
        self.assertEqual(rows[0]["metadata"]["response"]["entries"], ["readme.txt"])

    def test_session_filter_does_not_leak_events(self):
        service.record_event("session-a", "command", "ls /")
        service.record_event("session-b", "command", "cat notes.txt")
        self.assertEqual(len(service.get_events("session-a")), 1)
        self.assertEqual(service.get_events("session-a")[0]["action"], "ls /")

    def test_limit_is_applied(self):
        for index in range(3):
            service.record_event("session-a", "command", f"command-{index}")
        self.assertEqual(len(service.get_events(limit=2)), 2)

    def test_health_reports_persisted_count(self):
        service.record_event("session-a", "command", "pwd")
        status = service.health()
        self.assertEqual(status["status"], "ready")
        self.assertEqual(status["event_count"], 1)

    def test_required_fields_are_validated(self):
        with self.assertRaises(ValueError):
            service.record_event("", "command", "ls /")
        with self.assertRaises(ValueError):
            service.record_event("session-a", "command", "")

    def test_invalid_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            service.get_events(limit=0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Tests for the safe synthetic activity telemetry adapter."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from network import interceptor
from telemetry import service


class TestNetworkInterceptor(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(service, "DATABASE_PATH", Path(self.temp.name) / "events.db")
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_capture_classifies_and_persists(self):
        event = interceptor.capture_activity("secret_key_discovery", "demo-1", "Synthetic key search")
        self.assertEqual(event["risk_level"], "high")
        self.assertEqual(event["risk_score"], 75)
        self.assertEqual(service.get_events("demo-1")[0]["event_id"], event["event_id"])

    def test_unknown_activity_is_rejected(self):
        with self.assertRaises(ValueError):
            interceptor.capture_activity("arbitrary-command", "demo-1")

    def test_oversized_action_is_rejected(self):
        with self.assertRaises(ValueError):
            interceptor.capture_activity("port_scan", "demo-1", "x" * 161)

    def test_request_normalization(self):
        self.assertEqual(interceptor.normalize_request_activity("GET", "/secret_keys"), "secret_key_discovery")
        self.assertEqual(interceptor.normalize_request_activity("GET", "/files"), "file_discovery")


if __name__ == "__main__":
    unittest.main()

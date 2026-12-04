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

    def test_action_containing_secret_value_is_rejected(self):
        with self.assertRaises(ValueError):
            interceptor.capture_activity("credential_probing", "demo-1", "password=real-value")

    def test_session_identifier_is_restricted(self):
        with self.assertRaises(ValueError):
            interceptor.capture_activity("port_scan", "demo-1\\r\\nforged")

    def test_metadata_rejects_unknown_or_sensitive_fields(self):
        with self.assertRaises(ValueError):
            interceptor.capture_activity("port_scan", "demo-1", metadata={"password": "value"})

    def test_metadata_rejects_invalid_types(self):
        with self.assertRaises(ValueError):
            interceptor.capture_activity("port_scan", "demo-1", metadata={"destination_port": True})

    def test_metadata_accepts_bounded_safe_fields(self):
        event = interceptor.capture_activity(
            "port_scan",
            "demo-1",
            metadata={"source": "local-dashboard", "destination_port": 443, "synthetic": True},
        )
        self.assertEqual(event["metadata"]["response"]["metadata"]["destination_port"], 443)

    def test_request_normalization(self):
        self.assertEqual(interceptor.normalize_request_activity("GET", "/secret_keys"), "secret_key_discovery")
        self.assertEqual(interceptor.normalize_request_activity("GET", "/files"), "file_discovery")

    def test_request_normalization_ignores_query_values(self):
        self.assertEqual(
            interceptor.normalize_request_activity("GET", "/files?token=not-logged"),
            "file_discovery",
        )

    def test_request_normalization_rejects_unbounded_input(self):
        with self.assertRaises(ValueError):
            interceptor.normalize_request_activity("GET", "/" + "x" * 300)


if __name__ == "__main__":
    unittest.main()

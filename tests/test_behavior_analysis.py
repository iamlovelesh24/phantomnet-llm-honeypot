"""Tests for the synthetic behavior assessment layer."""
import unittest

from analysis.behavior import analyze_behavior, list_behaviors


class TestBehaviorAnalysis(unittest.TestCase):
    def test_secret_discovery_has_risk_and_intent_assessment(self):
        result = analyze_behavior("secret_key_discovery")
        self.assertEqual(result["risk_level"], "high")
        self.assertEqual(result["skill_level"], "high")
        self.assertIn("sensitive-looking", result["likely_objective"])
        self.assertEqual(result["assessment_type"], "heuristic")
        self.assertEqual(result["attribution"], "not assessed")

    def test_unknown_activity_is_not_attributed(self):
        result = analyze_behavior("unknown")
        self.assertEqual(result["skill_level"], "unknown")
        self.assertEqual(result["likely_objective"], "unknown")
        self.assertEqual(result["attribution"], "not assessed")

    def test_supported_behaviors_match_allowlisted_demo_labels(self):
        self.assertIn("port_scan", list_behaviors())
        self.assertIn("ransomware_activity", list_behaviors())


if __name__ == "__main__":
    unittest.main()

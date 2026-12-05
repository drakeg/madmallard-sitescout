import copy
import json
import unittest
from pathlib import Path
from scripts.check_builder_candidates import validate_registry

class WhiteLabelGateTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads(Path("docs/builder-candidates.json").read_text())

    def test_all_candidates_are_screened_not_approved(self):
        self.assertTrue(validate_registry(self.registry))

    def test_missing_gate_rejected(self):
        del self.registry["candidates"][0]["white_label"]
        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_unverified_approval_rejected(self):
        self.registry["candidates"][0]["white_label"]["status"] = "approved"
        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_missing_asset_review_rejected(self):
        self.registry["candidates"][0]["white_label"]["required_reviews"].remove("asset-and-trademark-rights")
        with self.assertRaises(ValueError):
            validate_registry(self.registry)

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.merger import RulesMerger
from core.processors import RuleProcessor


class RuleTypeFilteringTests(unittest.TestCase):
    def setUp(self):
        self.merger = RulesMerger.__new__(RulesMerger)
        self.merger.processor = RuleProcessor()
        self.merger._write_rules = Mock()
        self.rules = self.merger.processor.process_rules(
            ["DOMAIN,example.com", "DOMAIN-KEYWORD,example",
             "PROCESS-NAME,aria2c", "PROCESS-NAME,aria2c.exe"],
            "classical", "classical")

    def test_direct_keeps_keywords(self):
        self.merger._write_config_rules(
            {"path": "direct.yaml", "behavior": "classical",
             "include_rule_types": ["DOMAIN", "DOMAIN-KEYWORD"]}, self.rules)
        self.merger._write_rules.assert_called_once_with(
            "direct.yaml", ["DOMAIN,example.com", "DOMAIN-KEYWORD,example"], "yaml")

    def test_applications_preserves_windows_variant_and_deduplicates(self):
        self.merger._write_config_rules(
            {"path": "applications.yaml", "behavior": "classical",
             "include_rule_types": ["PROCESS-NAME"]}, self.rules)
        self.merger._write_rules.assert_called_once_with(
            "applications.yaml", ["PROCESS-NAME,aria2c", "PROCESS-NAME,aria2c.exe"], "yaml")

    def test_empty_partition_fails(self):
        with self.assertRaises(ValueError):
            self.merger._write_config_rules(
                {"path": "applications.yaml", "behavior": "classical",
                 "include_rule_types": ["PROCESS-PATH"]}, self.rules)

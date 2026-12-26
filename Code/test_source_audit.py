import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import requests
import yaml

from core.merger import RulesMerger
from core.provenance import fingerprint
from reference_snapshot import candidates, scan
from source_audit import DomainIndex, HostPolicy, audit, compare, load_catalog


def template():
    return {
        "rule-providers": {"youtube": {"behavior": "domain"}, "google": {"behavior": "domain"}},
        "rules": ["RULE-SET,youtube,YouTube", "RULE-SET,google,Proxy", "MATCH,Final"],
        "dns": {
            "nameserver": ["default"],
            "nameserver-policy": {"rule-set:youtube": ["yt-dns"], "rule-set:google": ["proxy-dns"]},
            "fake-ip-filter": ["RULE-SET,youtube,fake-ip", "RULE-SET,google,real-ip", "MATCH,fake-ip"],
        },
    }


class SourceAuditTests(unittest.TestCase):
    def test_catalog_covers_local_sources(self):
        c = load_catalog()
        self.assertIn("anthropic_network", c["local"]["local/ai.yaml"]["sources"])
        self.assertEqual(c["local"]["local/youtube.yaml"]["review"], "baseline")

    def test_domain_scope_exact_suffix_and_redundancy(self):
        report, _ = compare(["example.com"], ["+.example.com"], "domain")
        self.assertEqual(report["domain_scope_added"]["examples"], ["+.example.com"])
        self.assertEqual(report["domain_scope_removed"]["count"], 0)
        report, _ = compare(["+.example.com", "api.example.com"], ["+.example.com"], "domain")
        self.assertEqual(report["entries_removed"]["count"], 1)
        self.assertEqual(report["domain_scope_removed"]["count"], 0)
        report, _ = compare(["+.example.com"], ["example.com"], "domain")
        self.assertEqual(report["domain_scope_removed"]["examples"], ["+.example.com"])
        idx = DomainIndex(["DOMAIN-SUFFIX,example.com", "DOMAIN-KEYWORD,example",
                           "PROCESS-NAME,example"], "classical")
        self.assertTrue(idx.matches("api.example.com"))
        self.assertFalse(idx.matches("notexample.com"))
        self.assertEqual(len(idx.unsupported), 2)
        self.assertFalse(DomainIndex(["*.example.com"]).matches("api.example.com"))

    def test_cross_policy_diff_witness_and_dns(self):
        old = HostPolicy(template(), {"youtube": ["yt3.ggpht.com"], "google": ["+.ggpht.com"]})
        new = HostPolicy(template(), {"youtube": ["+.ggpht.com"], "google": ["+.ggpht.com"]})
        self.assertEqual(old.evaluate("geo0.ggpht.com"),
                         {"route": "Proxy", "dns": ["proxy-dns"], "fake_ip": "real-ip"})
        self.assertEqual(new.evaluate("geo0.ggpht.com"),
                         {"route": "YouTube", "dns": ["yt-dns"], "fake_ip": "fake-ip"})
        self.assertEqual(old.evaluate("yt3.ggpht.com"), new.evaluate("yt3.ggpht.com"))

    def test_git_baseline_audit_reports_scope_without_mutation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            files = {
                "Code/config.yaml": yaml.safe_dump([
                    {"path": "output/youtube.yaml", "upstream": {"yt": {"type": "file", "path": "local/youtube.yaml"}}},
                    {"path": "output/google.yaml", "upstream": {"g": {"type": "file", "path": "local/google.yaml"}}},
                ]),
                "Code/source_evidence.yaml": yaml.safe_dump({
                    "schema": 1, "sources": {},
                    "local": {f"local/{name}.yaml": {"sources": [], "policy": name, "review": "baseline"}
                              for name in ("youtube", "google")}
                }),
                "Code/local/youtube.yaml": "payload: [yt3.ggpht.com]",
                "Code/local/google.yaml": "payload: [geo0.ggpht.com, +.ggpht.com]",
                "Mihomo/Full_Config/mihomo.yaml": yaml.safe_dump(template(), sort_keys=False),
                "Mihomo/Provider/youtube.yaml": "payload: [yt3.ggpht.com]",
                "Mihomo/Provider/google.yaml": "payload: [geo0.ggpht.com, +.ggpht.com]",
            }
            for path, data in files.items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(data)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                            "commit", "-qm", "baseline"], cwd=root, check=True)
            target = root / "Mihomo/Provider/youtube.yaml"
            target.write_text("payload: [+.ggpht.com]")
            current = target.read_bytes()
            result = audit(root)
            self.assertEqual(current, target.read_bytes())
            self.assertEqual(result["providers"]["youtube"]["domain_scope_added"]["examples"],
                             ["+.ggpht.com"])
            self.assertIn("geo0.ggpht.com", {entry["host"] for entry in result["host_policy_examples"]})

    def test_merger_records_input_output_and_exclusion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            local = root / "input.yaml"
            local.write_text("payload: [example.com, excluded.com]")
            config = root / "config.yaml"
            config.write_text(yaml.safe_dump([{
                "path": str(root / "out.yaml"), "behavior": "domain",
                "exclude_rules": ["excluded.com"],
                "upstream": {"local": {"type": "file", "path": str(local), "behavior": "domain"}},
            }]))
            merger = RulesMerger(str(config))
            merger.get_target_provider_dir = lambda: str(root / "publish")
            report = root / "audit.json"
            merger.merge_rules(audit_path=report)
            record = json.loads(report.read_text())["targets"]["out"]
            self.assertEqual(record["upstream"]["local"]["projected"],
                             fingerprint(["example.com", "excluded.com"]))
            self.assertEqual(record["generated"], fingerprint(["example.com"]))
            self.assertEqual(yaml.safe_load((root / "publish/out.yaml").read_text())["payload"],
                             ["example.com"])
            report.unlink()
            local.write_text("payload: []")
            with self.assertRaises(ValueError):
                merger.merge_rules(audit_path=report)
            self.assertFalse(report.exists())
            self.assertEqual(yaml.safe_load((root / "publish/out.yaml").read_text())["payload"],
                             ["example.com"])

    def test_reference_candidate_change_and_failure_not_empty(self):
        self.assertEqual(candidates("<html><script>hidden.invalid</script><code>*.example.com</code> foo.json</html>",
                                    "text/html"), ["*.example.com"])
        catalog = {"sources": {
            "official": {"kind": "official", "url": "https://example.invalid/doc", "scope": "test"},
            "community": {"kind": "community", "url": "https://example.invalid/community", "scope": "test"},
        }}
        response = Mock()
        response.text = "api.example.com"
        response.content = response.text.encode()
        response.headers = {"Content-Type": "text/plain"}
        get = Mock(return_value=response)
        first = scan(catalog, get=get)
        self.assertFalse(first["sources"]["official"]["baseline_available"])
        self.assertNotIn("community", first["sources"])
        response.text = "new.example.com"
        response.content = response.text.encode()
        second = scan(catalog, first, get)
        self.assertEqual(second["sources"]["official"]["added"], ["new.example.com"])
        self.assertEqual(second["sources"]["official"]["removed"], ["api.example.com"])
        get.side_effect = requests.RequestException("timeout")
        failed = scan(catalog, second, get)["sources"]["official"]
        self.assertEqual(failed["status"], "unavailable")
        self.assertEqual(failed["last_success"], second["sources"]["official"]["last_success"])
        self.assertNotIn("removed", failed)


if __name__ == "__main__":
    unittest.main()

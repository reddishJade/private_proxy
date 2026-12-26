#!/usr/bin/env python3
"""Audit rule inputs and changes without altering any Provider.

This is a host-only model of the supported exact/suffix rules in the default
Mihomo template. It is not a simulation of IP, ports, protocols, process rules,
external providers or name resolution.
"""
import argparse
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from core.provenance import write_json

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "Code/source_evidence.yaml"
TEMPLATE = "Mihomo/Full_Config/mihomo.yaml"
SAMPLE_LIMIT = 100
WITNESS_LIMIT = 10_000


def load_catalog(root=ROOT):
    catalog = yaml.safe_load((root / "Code/source_evidence.yaml").read_text(encoding="utf-8"))
    if catalog.get("schema") != 1:
        raise ValueError("Unsupported evidence catalog schema")
    sources = catalog["sources"]
    for name, entry in sources.items():
        url = urlsplit(entry["url"])
        if entry["kind"] not in ("official", "community") or url.scheme != "https" or not url.netloc:
            raise ValueError(f"Invalid evidence source: {name}")
        if not entry.get("scope"):
            raise ValueError(f"Missing evidence scope: {name}")
    config = yaml.safe_load((root / "Code/config.yaml").read_text(encoding="utf-8"))
    local = set()
    for target in config:
        groups = [target["upstream"], target.get("supplement", {}).get("upstream", {})]
        for group in groups:
            local.update(source["path"] for source in group.values() if source["type"] == "file")
    if local != set(catalog["local"]):
        raise ValueError(f"Local evidence coverage mismatch: {local ^ set(catalog['local'])}")
    for name, entry in catalog["local"].items():
        if not (root / "Code" / name).is_file() or not entry.get("policy"):
            raise ValueError(f"Missing local source or policy: {name}")
        if entry.get("review") not in ("baseline", "reviewed"):
            raise ValueError(f"Unknown evidence review status: {name}")
        if not set(entry["sources"]) <= set(sources):
            raise ValueError(f"Unknown reference in {name}")
    return catalog


def payload(content):
    if content is None:
        return []
    data = yaml.load(content, Loader=getattr(yaml, 'CBaseLoader', yaml.BaseLoader))
    if not isinstance(data, dict) or not isinstance(data.get("payload"), list):
        raise ValueError("Expected generated YAML payload")
    if not all(isinstance(rule, str) for rule in data["payload"]):
        raise ValueError("Non-string generated rule")
    return data["payload"]


def ancestors(name):
    labels = name.split(".")
    return (".".join(labels[i:]) for i in range(len(labels)))


def parse_domain(rule, behavior):
    if behavior not in ("domain", "classical"):
        return None
    if behavior == "classical":
        parts = rule.split(",")
        if len(parts) < 2 or parts[0] not in ("DOMAIN", "DOMAIN-SUFFIX"):
            return None
        kind, name = parts[0], parts[1]
        suffix = kind == "DOMAIN-SUFFIX"
    else:
        suffix = rule.startswith("+.")
        name = rule[2:] if suffix else rule
    name = name.lower().rstrip(".")
    # Reject non-literal wildcard/regex/keyword patterns rather than modeling
    # them as a broad suffix. Generated internationalized names use IDNA.
    if not re.fullmatch(r"[a-z0-9_\u0080-\uffff-]+(?:\.[a-z0-9_\u0080-\uffff-]+)*", name):
        return None
    return ("suffix" if suffix else "exact", name)


class DomainIndex:
    def __init__(self, rules, behavior="domain"):
        self.exact, self.suffix, self.unsupported = set(), set(), set()
        for raw in rules:
            normalized = parse_domain(raw, behavior)
            if normalized is None:
                self.unsupported.add(raw)
            elif normalized[0] == "suffix":
                self.suffix.add(normalized[1])
            else:
                self.exact.add(normalized[1])

    @property
    def rules(self):
        return {("exact", n) for n in self.exact} | {("suffix", n) for n in self.suffix}

    def covers(self, rule):
        kind, host = rule
        return (kind == "exact" and host in self.exact) or any(
            parent in self.suffix for parent in ancestors(host)
        )

    def matches(self, host):
        return self.covers(("exact", host.lower().rstrip(".")))


def summarize(values):
    ordered = sorted(values)
    return {"count": len(ordered), "examples": ordered[:SAMPLE_LIMIT]}


def format_rule(rule):
    return "+." + rule[1] if rule[0] == "suffix" else rule[1]


def compare(before, after, behavior, old_behavior=None):
    old = DomainIndex(before, old_behavior or behavior)
    new = DomainIndex(after, behavior)
    added = {rule for rule in new.rules if not old.covers(rule)}
    removed = {rule for rule in old.rules if not new.covers(rule)}
    return {
        "before_count": len(set(before)), "after_count": len(set(after)),
        "entries_added": summarize(set(after) - set(before)),
        "entries_removed": summarize(set(before) - set(after)),
        "domain_scope_added": summarize(format_rule(r) for r in added),
        "domain_scope_removed": summarize(format_rule(r) for r in removed),
        "unsupported_added": summarize(new.unsupported - old.unsupported),
        "unsupported_removed": summarize(old.unsupported - new.unsupported),
    }, added | removed


class HostPolicy:
    """Exact/suffix first-match projection for HTTPS hosts (TCP 443)."""
    def __init__(self, template, provider_data):
        self.template = template
        self.providers = {}
        for name, item in template["rule-providers"].items():
            if name in provider_data:
                self.providers[name] = DomainIndex(provider_data[name], item["behavior"])

    def matches(self, name, host):
        return name in self.providers and self.providers[name].matches(host)

    def match_rules(self, rules, host):
        for rule in rules:
            parts = rule.split(",")
            if parts[0] in ("DOMAIN", "DOMAIN-SUFFIX") and len(parts) >= 3:
                candidate = parse_domain(",".join(parts[:2]), "classical")
                if candidate and (host == candidate[1] or
                                  (candidate[0] == "suffix" and host.endswith("." + candidate[1]))):
                    return parts[2]
            if parts[0] == "RULE-SET" and len(parts) >= 3 and self.matches(parts[1], host):
                return parts[2]
            if parts[0] == "MATCH":
                return parts[1]
        return None

    def evaluate(self, host):
        host = host.lower().rstrip(".")
        dns = self.template["dns"]
        resolver = dns.get("nameserver", [])
        for rule, value in dns.get("nameserver-policy", {}).items():
            if rule.startswith("rule-set:"):
                matched = any(self.matches(name, host) for name in rule[9:].split(","))
            else:
                matched = DomainIndex([rule]).matches(host)
            if matched:
                resolver = value
                break
        return {"route": self.match_rules(self.template["rules"], host),
                "dns": resolver, "fake_ip": self.match_rules(dns.get("fake-ip-filter", []), host)}


def git_text(root, path, tracked, base):
    if path not in tracked:
        return None
    return subprocess.check_output(["git", "show", f"{base}:{path}"], cwd=root, text=True)


def provider_path(name):
    return f"Mihomo/Provider/{'skk-reject-drop' if name == 'reject-drop' else name}.yaml"


def audit(root=ROOT, base_ref="HEAD"):
    catalog = load_catalog(root)
    base = subprocess.check_output(["git", "rev-parse", "--verify", base_ref + "^{commit}"],
                                   cwd=root, text=True).strip()
    tracked = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", base],
                                          cwd=root, text=True).splitlines())
    before_template = yaml.safe_load(git_text(root, TEMPLATE, tracked, base))
    after_template = yaml.safe_load((root / TEMPLATE).read_text(encoding="utf-8"))
    before, after = {}, {}
    reports = {}
    delta = set()
    # External connectivity-check is not in this repository; never infer that
    # its missing payload means no matching domains.
    external = {"connectivity-check"}
    for name in sorted((before_template["rule-providers"].keys() |
                        after_template["rule-providers"].keys()) - external):
        path = provider_path(name)
        if name in before_template["rule-providers"]:
            old_content = git_text(root, path, tracked, base)
            if old_content is None:
                raise ValueError(f"Baseline provider missing: {path}")
            before[name] = payload(old_content)
        if name in after_template["rule-providers"]:
            after[name] = payload((root / path).read_text(encoding="utf-8"))
        behavior = after_template["rule-providers"].get(
            name, before_template["rule-providers"].get(name))["behavior"]
        old_behavior = before_template["rule-providers"].get(name, {}).get("behavior", behavior)
        report, rules = compare(before.get(name, []), after.get(name, []), behavior, old_behavior)
        report.update(before_behavior=old_behavior, after_behavior=behavior)
        if report["entries_added"]["count"] or report["entries_removed"]["count"] or old_behavior != behavior:
            reports[name] = report
        delta.update(rules)

    old_policy, new_policy = HostPolicy(before_template, before), HostPolicy(after_template, after)
    # Include each changed root, a synthetic child of each changed suffix,
    # and known subdomains across other providers. This is a finite witness
    # sample, not proof of equivalence for unrestricted suffix sets.
    changed_roots = {name for _, name in delta}
    widened = {name for kind, name in delta if kind == "suffix"}
    changed_roots.update("audit-witness." + name for name in widened)
    witnesses = set(changed_roots)
    for policy in (old_policy, new_policy):
        for index in policy.providers.values():
            for host in index.exact | index.suffix:
                if any(parent in widened for parent in ancestors(host)):
                    witnesses.add(host)
    # Template-only changes still deserve checks against curated reference hosts.
    curated = set()
    for relative in catalog["local"]:
        if relative.endswith("applications.yaml"):
            continue
        for rule in payload((root / "Code" / relative).read_text(encoding="utf-8")):
            candidate = parse_domain(rule, "domain")
            if candidate:
                curated.add(candidate[1])
    # Curated service hosts and the changed roots have priority over broader
    # cross-provider witness enumeration when the report reaches its cap.
    all_witnesses = sorted(curated) + sorted(changed_roots - curated) + sorted(witnesses - curated - changed_roots)
    changes = []
    total_changes = 0
    for host in all_witnesses[:WITNESS_LIMIT]:
        was, now = old_policy.evaluate(host), new_policy.evaluate(host)
        if was != now:
            total_changes += 1
            if len(changes) < SAMPLE_LIMIT:
                changes.append({"host": host, "before": was, "after": now})
    return {
        "schema": 1,
        "base_commit": base,
        "scope": "Local template providers; TCP/443 exact/suffix host witnesses; no actual DNS, IP, process, external provider or network observations.",
        "external_providers_not_evaluated": sorted(external),
        "providers": reports,
        "host_witnesses_total": len(all_witnesses),
        "host_witnesses_checked": min(len(all_witnesses), WITNESS_LIMIT),
        "host_witnesses_truncated": len(all_witnesses) > WITNESS_LIMIT,
        "host_policy_changes": total_changes,
        "host_policy_examples": changes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-catalog", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--base-ref", default="HEAD")
    args = parser.parse_args()
    load_catalog()
    if args.output:
        result = audit(base_ref=args.base_ref)
        write_json(args.output, result)
        print(f"Changed providers: {len(result['providers'])}; "
              f"changed host witnesses: {result['host_policy_changes']}; "
              f"checked: {result['host_witnesses_checked']}")
    elif not args.validate_catalog:
        parser.error("Provide --validate-catalog or --output")


if __name__ == "__main__":
    main()

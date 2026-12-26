"""Convert Mihomo providers into sing-box source and binary rule sets."""
import argparse
import json
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    "domain": "domain", "domain-suffix": "domain_suffix",
    "domain-keyword": "domain_keyword", "domain-regex": "domain_regex",
    "ip-cidr": "ip_cidr", "ip-cidr6": "ip_cidr",
}


def convert(source, target, behavior=None, version=3):
    behavior = behavior or ("ipcidr" if "@ip" in source.stem else "domain")
    payload = yaml.safe_load(source.read_bytes())["payload"]
    if not isinstance(payload, list):
        raise ValueError(f"{source} does not contain a payload list")
    rule = {}
    for item in payload:
        if not isinstance(item, str) or not item.strip():
            continue
        item = item.strip()
        if "," in item:
            kind, value = [part.strip() for part in item.split(",")[:2]]
            field = FIELDS.get(kind.lower())
        elif behavior == "ipcidr":
            field, value = "ip_cidr", item
        elif item.startswith("+."):
            field, value = "domain_suffix", item[2:]
        elif item.startswith("*."):
            field, value = "domain_regex", rf"^[^.]+\.{re.escape(item[2:].strip('.'))}$"
        elif item.startswith("."):
            field, value = "domain_suffix", item[1:]
        else:
            field, value = "domain", item
        if field and value.strip():
            rule.setdefault(field, []).append(value.strip())
    rule = {field: list(dict.fromkeys(values)) for field, values in rule.items()}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"version": version, "rules": [rule] if rule else []},
                                 ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_all():
    for entry in yaml.safe_load((ROOT / "Code/config.yaml").read_bytes()):
        name = Path(entry["path"]).stem
        if name == "applications":
            continue
        source = ROOT / "Mihomo/Provider" / f"{name}.yaml"
        target = ROOT / "SingBox/Source" / f"{name}.json"
        binary = ROOT / "SingBox/RuleSet" / f"{name}.srs"
        convert(source, target, entry["behavior"])
        binary.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([ROOT / ".github/bin/sing-box", "rule-set", "compile",
                        "--output", binary, target], check=True)
        if not binary.stat().st_size:
            raise ValueError(f"Empty sing-box output: {binary}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("target", type=Path, nargs="?")
    parser.add_argument("--behavior", choices=["domain", "ipcidr", "classical"])
    parser.add_argument("--version", type=int, default=3)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    if args.all:
        build_all()
    elif args.source and args.target:
        convert(args.source, args.target, args.behavior, args.version)
    else:
        parser.error("specify source and target or --all")

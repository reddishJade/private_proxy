#!/usr/bin/env python3
"""Compile domain/IP providers and keep Mihomo templates on MRS."""
from pathlib import Path
import re
import subprocess

import yaml


ROOT = Path(__file__).resolve().parent.parent
PROVIDERS = ROOT / "Mihomo/Provider"
TEMPLATES = (ROOT / "Mihomo/Rule.yaml", ROOT / "Mihomo/Full_Config/mihomo.yaml")


def provider_behaviors():
    entries = yaml.safe_load((ROOT / "Code/config.yaml").read_text(encoding="utf-8"))
    return {Path(entry["path"]).stem: entry["behavior"] for entry in entries
            if entry.get("format") == "yaml" and entry.get("upstream")}


def compile_providers():
    behaviors = provider_behaviors()
    mihomo = ROOT / ".github/bin/mihomo"
    for source in sorted(PROVIDERS.glob("*.yaml")):
        name = source.stem
        behavior = behaviors.get(name)
        # The SKK and Dler generators explicitly split their targets by behavior.
        if behavior is None and name.startswith(("skk-", "dler-")):
            behavior = "ipcidr" if name.endswith("@ip") else "domain"
        target = source.with_suffix(".mrs")
        if behavior == "classical":
            target.unlink(missing_ok=True)
            print(f"Skipping classical provider: {name}")
            continue
        if behavior not in ("domain", "ipcidr"):
            raise ValueError(f"Unknown MRS behavior for {source}")
        temporary = target.with_suffix(".mrs.tmp")
        temporary.unlink(missing_ok=True)
        try:
            subprocess.run([str(mihomo), "convert-ruleset", behavior, "yaml",
                            str(source), str(temporary)], check=True)
            if not temporary.is_file() or not temporary.stat().st_size:
                raise RuntimeError(f"Empty MRS output: {target}")
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def promote_templates():
    # Remove the temporary YAML anchors only after all binary files exist.
    # This is idempotent: later builds simply validate the MRS references.
    pending = []
    for path in TEMPLATES:
        original = path.read_text(encoding="utf-8")
        converted = re.sub(r"(?m)^yaml_(?:domain|ip): &y[di]\n(?:  [^\n]*\n)+\n?", "", original)
        def replace_provider(match):
            block = match.group(0).replace("*yd", "*md").replace("*yi", "*mi")
            return re.sub(r"(?m)(^    (?:url|path): [^\n]+)\.yaml$", r"\1.mrs", block)
        converted = re.sub(r"(?m)^  [^\s:]+:\n    <<: \*y[di]\n(?:    [^\n]*\n)+",
                           replace_provider, converted)
        before, after = yaml.safe_load(original), yaml.safe_load(converted)
        if before["rules"] != after["rules"]:
            raise RuntimeError(f"Routing changed while converting {path}")
        if before["rule-providers"].keys() != after["rule-providers"].keys():
            raise RuntimeError(f"Provider set changed in {path}")
        for name, provider in after["rule-providers"].items():
            behavior = provider["behavior"]
            expected = "yaml" if behavior == "classical" else "mrs"
            if provider["format"] != expected:
                raise RuntimeError(f"Wrong format: {path}:{name}")
            if not provider["url"].endswith("." + expected) or not provider["path"].endswith("." + expected):
                raise RuntimeError(f"Wrong extension: {path}:{name}")
            if "/reddishJade/private_proxy/" in provider["url"]:
                target = PROVIDERS / provider["url"].rsplit("/", 1)[-1]
                if not target.is_file() or not target.stat().st_size:
                    raise RuntimeError(f"Missing provider: {target}")
        if converted != original:
            pending.append((path, converted))
    for path, converted in pending:
        path.write_text(converted, encoding="utf-8")


if __name__ == "__main__":
    compile_providers()
    promote_templates()

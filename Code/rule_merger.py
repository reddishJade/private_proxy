"""Fetch, project and publish providers declared in config.yaml."""
import argparse
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import requests
import yaml

from rules import clean_rule, exclude_domain_overlaps, process_rules

CODE_DIR = Path(__file__).resolve().parent
PROVIDER_DIR = CODE_DIR.parent / "Mihomo" / "Provider"


@lru_cache(maxsize=None)
def download(url):
    for attempt in range(4):
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.text, response.headers.get("content-type", "")
        except requests.RequestException as exc:
            if attempt == 3:
                raise RuntimeError(f"Required source failed: {url}") from exc
            logging.warning("Retrying %s: %s", url, exc)
            time.sleep(2 ** attempt)


def read_rules(source):
    if source["type"] == "http":
        location = source["url"]
        body, content_type = download(location)
        is_yaml = "yaml" in content_type or body.strip().startswith("payload:")
    elif source["type"] == "file":
        location = source["path"]
        body = Path(location).read_text(encoding="utf-8")
        is_yaml = False
    else:
        raise ValueError(f"Unsupported source: {source}")
    if is_yaml or source.get("format", "yaml") == "yaml" or location.endswith((".yaml", ".yml")):
        data = yaml.safe_load(body)
        rules = data.get("payload") if isinstance(data, dict) else data
    else:
        rules = body.splitlines()
    if not isinstance(rules, list) or not any(isinstance(r, str) and r.strip() for r in rules):
        raise ValueError(f"Missing or empty rule list: {location}")
    return rules


def dlc_domains(lines, excluded, location):
    result = []
    for line in lines:
        parts = line.split("#", 1)[0].split()
        if not parts or set(excluded).intersection(parts[1:]):
            continue
        rule = parts[0]
        if rule.startswith("include:"):
            raise ValueError(f"Use DLC leaf files rather than {rule}: {location}")
        if rule.startswith(("regexp:", "keyword:")):
            logging.warning("Unsupported domain rule in %s: %s", location, rule)
        elif rule.startswith("full:"):
            result.append(rule[5:])
        elif rule.startswith("domain:"):
            result.append("+." + rule[7:])
        elif ":" not in rule:
            result.append("+." + rule)
        else:
            raise ValueError(f"Unknown DLC directive in {location}: {rule}")
    return result


def project(source, target):
    location = source.get("path") or source.get("url")
    rules = read_rules(source)
    if source.get("format") == "dlc":
        rules = dlc_domains(rules, source.get("exclude_attributes", []), location)
    clean = [c for r in rules if isinstance(r, str) if (c := clean_rule(r))]
    allowed_empty = source.get("allow_empty_projection")
    if not clean and not (allowed_empty and all(isinstance(r, str) and
            (not r.strip() or r.strip().startswith("#")) for r in rules)):
        raise ValueError(f"Empty rule source: {location}")
    result = process_rules(clean, source.get("behavior", "classical"), target)
    if not result and not allowed_empty:
        raise ValueError(f"No usable {target} rules: {location}")
    logging.info("%s -> %s: %d/%d", location, target, len(result), len(clean))
    return result


def fetch_sources(upstream, behavior, executor):
    if not upstream:
        raise ValueError("Missing upstream")
    futures = [executor.submit(project, source, behavior) for source in upstream.values()]
    return [rule for future in futures for rule in future.result()]


def write_rules(config, rules):
    path = Path(config["path"])
    behavior = config.get("behavior", "classical")
    if "include_rule_types" in config:
        if behavior != "classical":
            raise ValueError("include_rule_types requires classical behavior")
        allowed = {kind.upper() for kind in config["include_rule_types"]}
        rules = [r for r in rules if r.split(",", 1)[0].strip().upper() in allowed]
    lower = behavior == "domain"
    excluded = {r.lower() if lower else r for r in config.get("exclude_rules", [])}
    before = len(set(rules))
    rules = sorted({r for r in rules if (r.lower() if lower else r) not in excluded})
    if against := config.get("exclude_against"):
        if not lower:
            raise ValueError("exclude_against requires domain behavior")
        retained = set()
        if source := config.get("exclude_against_except"):
            if source["type"] != "file":
                raise ValueError("exclude_against_except requires a local file")
            retained = set(project(source, behavior))
            if any(rule.startswith("+.") for rule in retained):
                raise ValueError("exclude_against_except requires exact domains")
        rules = sorted(set(exclude_domain_overlaps(
            rules, yaml.safe_load(Path(against).read_bytes())["payload"]
        )) | (set(rules) & retained))
    if not rules and not all(s.get("allow_empty_projection") for s in config["upstream"].values()):
        raise ValueError(f"No matching rules for {path}")
    if config.get("format", "yaml").lower() in {"txt", "text", "list"}:
        body = "".join(r.rstrip() + "\n" for r in rules)
    else:
        body = yaml.safe_dump({"payload": rules}, allow_unicode=True, sort_keys=False)
        body = re.sub(r"\n- ", "\n  - ", body)
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# 更新时间: {now}（北京时间）\n# 规则数量: {len(rules)}\n{body}", encoding="utf-8")
    logging.info("%s: %d rules (%d excluded)", path, len(rules), before - len(rules))
    return bool(rules)


def merge_rules(configs, destination=PROVIDER_DIR, *, omit_empty=False):
    if not isinstance(configs, list) or not configs:
        raise ValueError("Empty or invalid target list")
    pending, outputs = {}, {}
    with ThreadPoolExecutor() as executor:
        for config in configs:
            behavior = config.get("behavior", "classical")
            rules = fetch_sources(config["upstream"], behavior, executor)
            if supplement := config.get("supplement"):
                if behavior != "domain":
                    raise ValueError("supplement requires domain behavior")
                extra = fetch_sources(supplement["upstream"], behavior, executor)
                pending[config["path"]] = config, rules, extra
            else:
                outputs[config["path"]] = write_rules(config, rules)
    for config, rules, extra in pending.values():
        _, opposing, opposing_extra = pending[config["supplement"]["against"]]
        outputs[config["path"]] = write_rules(config, rules + exclude_domain_overlaps(extra, opposing + opposing_extra))

    # Do not replace providers until all required targets have been generated.
    destination.mkdir(parents=True, exist_ok=True)
    published = set()
    for name, nonempty in outputs.items():
        path = Path(name)
        if omit_empty and not nonempty:
            path.unlink()
            continue
        path.replace(destination / path.name)
        published.add(path.name)
    return published


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", nargs="?", type=Path, default=CODE_DIR / "config.yaml")
    args = parser.parse_args()
    config = args.config.resolve()
    os.chdir(config.parent)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    merge_rules(yaml.safe_load(config.read_bytes()))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Monitor official reference pages for candidate hostname changes.

A candidate is a visible domain-like token, not an approved routing rule.
Documents can describe examples, third-party dependencies, or negative
requirements. This command never edits the rule catalog or Provider files.
"""
import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import requests

from core.provenance import write_json
from source_audit import load_catalog

HOST = re.compile(r"(?<![\w.-])(?:\*\.)?(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z][a-zA-Z0-9-]{1,62}(?![\w.-])")
NON_DOMAIN_SUFFIXES = {"html", "htm", "md", "jpg", "png", "svg", "json", "js", "css", "zip", "exe", "txt", "log", "yaml", "xml", "pdf"}


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.hidden.append(tag)

    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1]:
            self.hidden.pop()

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def candidates(text, content_type=""):
    if "html" in content_type.lower() or "<html" in text[:300].lower():
        parser = VisibleText()
        parser.feed(text)
        text = "\n".join(parser.parts)
    result = set()
    for match in HOST.finditer(text):
        value = match.group().lower()
        if value.rsplit(".", 1)[-1] not in NON_DOMAIN_SUFFIXES:
            result.add(value)
    return sorted(result)


def scan(catalog, previous=None, get=requests.get):
    previous = previous or {}
    result = {"schema": 1, "scope": "Candidate tokens from official references; review only.", "sources": {}}
    for name, entry in catalog["sources"].items():
        if entry["kind"] != "official":
            continue
        old = previous.get("sources", {}).get(name, {})
        # Keep an older successful baseline when a page cannot be retrieved.
        last = old.get("last_success") if old.get("url") == entry["url"] else None
        row = {"url": entry["url"], "scope": entry["scope"]}
        try:
            response = get(entry["url"], timeout=45)
            response.raise_for_status()
            found = candidates(response.text, response.headers.get("Content-Type", ""))
            if not found:
                raise ValueError("No domain-like candidates; document may have moved or changed format")
            current = {"url": entry["url"], "content_sha256": hashlib.sha256(response.content).hexdigest(),
                       "candidates": found}
            comparable = last is not None and last.get("url") == entry["url"]
            prior = set(last["candidates"]) if comparable else set()
            row.update(status="ok", last_success=current, baseline_available=comparable,
                       added=sorted(set(found) - prior) if comparable else [],
                       removed=sorted(prior - set(found)) if comparable else [])
        except (requests.RequestException, ValueError) as error:
            row.update(status="unavailable", error=str(error), baseline_available=last is not None,
                       last_success=last)
        result["sources"][name] = row
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    previous = None
    if args.previous and args.previous.exists():
        previous = json.loads(args.previous.read_text(encoding="utf-8"))
    report = scan(load_catalog(), previous)
    write_json(args.output, report)
    for name, entry in report["sources"].items():
        if entry["status"] == "unavailable":
            print(f"{name}: unavailable; no change inferred ({entry['error']})")
        elif not entry["baseline_available"]:
            print(f"{name}: baseline, {len(entry['last_success']['candidates'])} candidates")
        else:
            print(f"{name}: +{len(entry['added'])} -{len(entry['removed'])} candidates")


if __name__ == "__main__":
    main()

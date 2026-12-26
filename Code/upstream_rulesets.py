"""Discover and export SKK and Dler catalogs using the shared rule merger."""
import argparse
import logging
import re
from collections import defaultdict
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urljoin, urlparse
from zipfile import ZipFile

import requests

from rule_merger import PROVIDER_DIR, download, merge_rules

SKK_INDEX = "https://ruleset.skk.moe/"
DLER_ARCHIVE = "https://codeload.github.com/dler-io/Rules/zip/refs/heads/main"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.hrefs.extend(value for key, value in attrs if key.lower() == "href" and value)


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name.strip()).strip("._") or "unnamed"


def skk_sources(url):
    parser = Links()
    parser.feed(download(url)[0])
    entries = {}
    for href in parser.hrefs:
        absolute = urljoin(url, href)
        parts = urlparse(absolute).path.strip("/").split("/")
        if len(parts) != 3 or parts[0] != "Clash" or parts[1] not in {"domainset", "non_ip", "ip"}:
            continue
        category, filename = parts[1:]
        suffix = Path(filename).suffix.lower()
        if suffix not in {".txt", ".text", ".yaml", ".yml"}:
            continue
        name = safe_name(unquote(Path(filename).stem))
        if name.startswith("my_") or (category == "ip" and name == "telegram_asn"):
            continue
        entries[category, name] = (absolute, "yaml" if suffix in {".yaml", ".yml"} else "txt")

    # Upstream obsolete URLs are notices, not actual rule lists.
    for old, replacement in {
        ("non_ip", "apple_cdn"): ("domainset", "apple_cdn"),
        ("domainset", "reject_sukka"): ("domainset", "reject"),
        ("non_ip", "global_plus"): ("non_ip", "global"),
    }.items():
        if old in entries:
            if replacement not in entries:
                raise ValueError(f"Missing SKK replacement for {old}: {replacement}")
            del entries[old]

    for (category, name), (url, fmt) in sorted(entries.items()):
        behavior = {"domainset": "domain", "non_ip": "classical", "ip": "ipcidr"}[category]
        yield name, {"type": "http", "url": url}, fmt, behavior, behavior == "classical" or (
            category == "ip" and name.startswith("stream_")
        )


def dler_sources(api_url, directory):
    entries = {}
    if api_url:
        response = requests.get(api_url, headers={
            "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
        }, timeout=30)
        response.raise_for_status()
        items = response.json()
        if not isinstance(items, list):
            raise ValueError(f"Unexpected Dler index: {api_url}")
        for item in items:
            if not isinstance(item, dict) or item.get("type") != "file":
                continue
            filename = str(item.get("name", ""))
            if Path(filename).suffix.lower() not in {".yaml", ".yml"}:
                continue
            url = item.get("download_url")
            if not isinstance(url, str) or not url:
                raise ValueError(f"Missing Dler URL for {filename}")
            entries[safe_name(Path(filename).stem.lower())] = {"type": "http", "url": url}
    else:
        response = requests.get(DLER_ARCHIVE, timeout=30)
        response.raise_for_status()
        with ZipFile(BytesIO(response.content)) as archive:
            for member in archive.infolist():
                path = PurePosixPath(member.filename)
                if (not member.is_dir() and path.parts[1:-1] == ("Clash", "Provider")
                        and path.suffix.lower() in {".yaml", ".yml"}):
                    name = safe_name(path.stem.lower())
                    source = directory / f"source-{name}.yaml"
                    source.write_bytes(archive.read(member))
                    entries[name] = {"type": "file", "path": str(source)}
    for name, source in sorted(entries.items()):
        yield name, source, "yaml", "classical", True


def catalog_configs(entries, prefix, output):
    grouped = defaultdict(list)
    for name, source, fmt, behavior, allow_empty in entries:
        for target in ("domain", "ipcidr") if behavior == "classical" else (behavior,):
            suffix = "@ip" if target == "ipcidr" else ""
            grouped[prefix + name + suffix, target].append({
                **source, "format": fmt, "behavior": behavior,
                "allow_empty_projection": allow_empty,
            })
    return [
        {"path": str(output / f"{name}.yaml"), "behavior": target,
         "upstream": dict(enumerate(sources))}
        for (name, target), sources in sorted(grouped.items())
    ]


def main(catalog):
    parser = argparse.ArgumentParser(description=f"Export {catalog} rule providers")
    if catalog == "skk":
        parser.add_argument("--index-url", default=SKK_INDEX)
    else:
        parser.add_argument("--api-url")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    prefix = catalog + "-"
    with TemporaryDirectory(dir=PROVIDER_DIR.parent) as temporary:
        output = Path(temporary)
        entries = list(skk_sources(args.index_url) if catalog == "skk" else dler_sources(args.api_url, output))
        configs = catalog_configs(entries, prefix, output)
        if not configs:
            raise ValueError(f"No supported {catalog} providers found")
        logging.info("Discovered %d sources and %d targets", len(entries), len(configs))
        if args.dry_run:
            return
        published = merge_rules(configs, omit_empty=True)
    # Keep existing outputs intact if any upstream failed.
    for path in PROVIDER_DIR.glob(prefix + "*"):
        if path.suffix in {".yaml", ".mrs"} and path.with_suffix(".yaml").name not in published:
            path.unlink()

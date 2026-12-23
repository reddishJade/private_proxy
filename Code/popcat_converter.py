"""Generate ordered PopCat modules from Mihomo providers."""

from pathlib import Path
import ipaddress
import sys
from urllib.request import urlopen
import yaml

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = ROOT / "Mihomo" / "Provider"
OUTPUT = ROOT / "PopCat" / "generated"
LIMIT = 4 * 1024 * 1024
SPLIT_TARGET = 3_500_000
URL = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/connectivity-check.yaml"


def load(data, label):
    value = yaml.safe_load(data)
    if (
        not isinstance(value, dict)
        or not isinstance(value.get("payload"), list)
        or not value["payload"]
    ):
        raise ValueError(f"Invalid or empty payload: {label}")
    return value["payload"]


def read(name):
    return load((PROVIDERS / (name + ".yaml")).read_bytes(), name)


def atom(item, behavior):
    if not isinstance(item, str) or not item.strip():
        raise ValueError(f"Invalid rule: {item!r}")
    item = item.strip()
    if behavior == "ipcidr":
        net = ipaddress.ip_network(item, strict=False)
        return ("IP-CIDR" if net.version == 4 else "IP-CIDR6", str(net))
    if behavior == "domain":
        if "*" in item:
            print(f"Skipped wildcard: {item}")
            return None
        if "," in item:
            raise ValueError(f"Invalid domain: {item}")
        if item.startswith("+."):
            return ("DOMAIN-SUFFIX", item[2:])
        if item.startswith("."):
            return ("DOMAIN-SUFFIX", item[1:])
        return ("DOMAIN", item)
    if behavior != "classical":
        raise ValueError(f"Unknown behavior: {behavior}")
    parts = [part.strip() for part in item.split(",")]
    if (
        len(parts) == 3
        and parts[2] == "no-resolve"
        and parts[0] in ("IP-CIDR", "IP-CIDR6")
    ):
        parts.pop()
    if len(parts) != 2 or not parts[1]:
        raise ValueError(f"Invalid classical rule: {item}")
    kind = parts[0].upper()
    if kind not in (
        "DOMAIN",
        "DOMAIN-SUFFIX",
        "DOMAIN-KEYWORD",
        "IP-CIDR",
        "IP-CIDR6",
        "PROCESS-NAME",
    ):
        print(f"Skipped unsupported rule: {item}")
        return None
    return (kind, parts[1])


def convert(items, behavior, policy):
    atoms = (atom(item, behavior) for item in items)
    result = [f"{a[0]},{a[1]},{policy}" for a in atoms if a is not None]
    if not result:
        raise ValueError("No supported rules in payload")
    return result


def rules(name, behavior, policy):
    return convert(read(name), behavior, policy)


def header_lines(name, groups=""):
    head = [f"#!name=meta {name}"]
    if groups:
        head.append(groups)
    head.append("[Rule]")
    return head


def module(name, lines, groups=""):
    if not lines:
        raise ValueError(f"Empty module: {name}")
    data = "\n".join([*header_lines(name, groups), *lines, ""]).encode("utf-8")
    if len(data) >= LIMIT:
        raise ValueError(f"Module exceeds 4 MiB ({len(data)} bytes): {name}")
    return data


def suffix_for(index):
    # a..z, then aa, ab, ... if a rule set ever exceeds 26 chunks
    chars = []
    n = index
    while True:
        chars.append(chr(ord("a") + (n % 26)))
        n = n // 26 - 1
        if n < 0:
            break
    return "".join(reversed(chars))


def split_by_bytes(lines, name_prefix, groups="", target=SPLIT_TARGET):
    if not lines:
        raise ValueError(f"Empty module: {name_prefix}")
    if target >= LIMIT:
        raise ValueError(f"Split target must be below 4 MiB: {target}")
    chunks = []
    current = []
    # Reserve header size using a worst-case multi-letter suffix label.
    overhead = len(
        ("\n".join(header_lines(f"{name_prefix}zz", groups)) + "\n").encode("utf-8")
    )
    used = overhead
    for line in lines:
        size = len(line.encode("utf-8")) + 1
        if overhead + size >= LIMIT:
            raise ValueError(f"Single rule exceeds 4 MiB in {name_prefix}: {line}")
        if current and used + size > target:
            chunks.append(current)
            current = [line]
            used = overhead + size
        else:
            current.append(line)
            used += size
    if current:
        chunks.append(current)
    return chunks


def combine(names, behavior, policy):
    return [rule for name in names for rule in rules(name, behavior, policy)]


GROUPS = "\n".join(
    [
        "[Proxy Group]",
        "Proxy = select, include-all-proxies=true",
        "AI = select, Proxy, policy-regex-filter=家宽",
        "CDN = select, Proxy, exclude-regex=家宽",
        "Final = select, Proxy, CDN, DIRECT",
        "",
    ]
)


def build(connectivity):
    output = {}

    def add(name, lines, groups="", always_suffix=False):
        chunks = split_by_bytes(lines, name, groups=groups)
        if len(chunks) == 1 and not always_suffix:
            output[f"meta-{name}.sgmodule"] = module(name, chunks[0], groups)
            return
        for idx, part in enumerate(chunks):
            label = f"{name}{suffix_for(idx)}"
            output[f"meta-{label}.sgmodule"] = module(
                label, part, groups if idx == 0 else ""
            )

    # PopCat does not support UDP port range 3478:19302, so it is omitted here.
    first = ["AND,((PROTOCOL,UDP),(DST-PORT,443)),REJECT-DROP", "DST-PORT,853,REJECT"]
    first += ["IP-CIDR,127.0.0.0/8,REJECT", "IP-CIDR,0.0.0.0/32,REJECT"]
    first += ["IP-CIDR6,::1/128,REJECT", "IP-CIDR6,::/128,REJECT"]
    first += rules("reject@ip", "ipcidr", "REJECT")
    checks = convert(load(connectivity, "connectivity-check"), "domain", "DIRECT")
    first += [
        f"AND,(({line.rsplit(',', 1)[0]}),(DST-PORT,80)),DIRECT" for line in checks
    ]
    first += rules("private", "domain", "DIRECT")
    first += rules("skk-reject-drop", "domain", "REJECT-DROP")
    add("01", first, GROUPS)
    add("02", rules("reject", "domain", "REJECT"), always_suffix=True)
    add("03", rules("direct", "classical", "DIRECT"))
    installers = ["DOMAIN,downloads.claude.ai,CDN", "DOMAIN,downloads.cursor.com,CDN"]
    add("04", installers + rules("ai", "domain", "AI"))
    add("05", combine(["apple", "google@cn", "microsoft@cn"], "domain", "DIRECT"))
    add("06", combine(["download", "cdn"], "domain", "CDN"))
    add("07", combine(["google", "microsoft", "proxy"], "domain", "Proxy"))
    add("08", rules("domestic", "domain", "DIRECT"), always_suffix=True)
    # A second reject@ip rule after domestic (used in mihomo.yaml for resolved IPs)
    # is omitted because PopCat IP rules only match literal IPs and meta-01 already matches them.
    add(
        "09",
        rules("private@ip", "ipcidr", "DIRECT")
        + rules("applications", "classical", "DIRECT"),
    )
    add("10", combine(["telegram@ip", "download@ip", "cdn@ip"], "ipcidr", "CDN"))
    add("11", rules("domestic@ip", "ipcidr", "DIRECT") + ["FINAL,Final"])
    return output


def main():
    if len(sys.argv) > 2:
        raise ValueError("Usage: popcat_converter.py [connectivity-check.yaml]")
    if len(sys.argv) == 2:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    outputs = build(data)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for existing in OUTPUT.glob("meta-*.sgmodule"):
        if existing.name not in outputs:
            existing.unlink()
            print(f"Removed stale module: {existing.name}")
    for name, content in outputs.items():
        (OUTPUT / name).write_bytes(content)
        print(f"Wrote {name} ({len(content)} bytes)")


if __name__ == "__main__":
    main()

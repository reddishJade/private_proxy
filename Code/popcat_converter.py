"""Generate PopCat modules and shared PopCat/Shadowrocket rule lists."""

from pathlib import Path
import ipaddress
import sys
from urllib.request import urlopen
import yaml

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = ROOT / "Mihomo" / "Provider"
OUTPUT = ROOT / "PopCat" / "generated"
RULESET_URL = "https://raw.githubusercontent.com/reddishJade/private_proxy/main/PopCat/generated/ruleset/"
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


def convert(items, behavior):
    result = [",".join(a) for item in items if (a := atom(item, behavior)) is not None]
    if not result:
        raise ValueError("No supported rules in payload")
    return result


def module(name, description, lines, groups=""):
    header = [f"#!name={name}", f"#!desc={description}"]
    if groups:
        header.append(groups)
    return "\n".join([*header, "[Rule]", *lines, ""]).encode("utf-8")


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


# Keep list ordering consistent with the Mihomo template. PopCat retains its
# existing four groups (no dedicated YouTube group) and literal-IP matching.
ROUTING_DOMAIN = [
    ("private", "domain", "DIRECT"),
    ("skk-reject-drop", "domain", "REJECT-DROP"),
    ("reject", "domain", "REJECT"),
    ("direct", "classical", "DIRECT"),
    ("apple", "domain", "DIRECT"),
    ("google@cn", "domain", "DIRECT"),
    ("microsoft@cn", "domain", "DIRECT"),
    ("download", "domain", "CDN"),
    ("ai", "domain", "AI"),
    ("cdn", "domain", "CDN"),
    ("google", "domain", "Proxy"),
    ("microsoft", "domain", "Proxy"),
    ("proxy", "domain", "Proxy"),
    ("domestic", "domain", "DIRECT"),
]

ROUTING_IP = [
    ("private@ip", "ipcidr", "DIRECT"),
    ("applications", "classical", "DIRECT"),
    ("telegram@ip", "ipcidr", "CDN"),
    ("download@ip", "ipcidr", "CDN"),
    ("cdn@ip", "ipcidr", "CDN"),
    ("domestic@ip", "ipcidr", "DIRECT"),
]

ROUTING = ROUTING_DOMAIN + ROUTING_IP


def build(connectivity):
    # Remote lists expand before inline rules WITHIN a module. Keep protocol,
    # invalid/blocked IPs and port-qualified connectivity checks in the first
    # module; routing modules contain only remote lists in matching order.
    base = [
        "AND,((PROTOCOL,UDP),(DST-PORT,443)),REJECT-DROP",
        "DST-PORT,853,REJECT",
        "IP-CIDR,127.0.0.0/8,REJECT",
        "IP-CIDR,0.0.0.0/32,REJECT",
        "IP-CIDR6,::1/128,REJECT",
        "IP-CIDR6,::/128,REJECT",
    ]
    # PopCat cannot express the UDP port range or resolve domains for IP rules.
    rejected_ips = convert(read("reject@ip"), "ipcidr")
    base += [f"{line},REJECT" for line in rejected_ips]
    checks = convert(load(connectivity, "connectivity-check"), "domain")
    base += [f"AND,(({line}),(DST-PORT,80)),DIRECT" for line in checks]
    base.append("FINAL,Final")
    output = {
        "base.sgmodule": module(
            "Private Proxy · Base",
            "Policy groups and base rules",
            base, GROUPS,
        ),
    }
    # Shared lists referenced by Shadowrocket, but not by PopCat Routing.
    output["ruleset/reject@ip.list"] = ("\n".join(rejected_ips) + "\n").encode("utf-8")
    output["ruleset/youtube.list"] = ("\n".join(convert(read("youtube"), "domain")) + "\n").encode("utf-8")
    remote = []
    for name, behavior, policy in ROUTING:
        filename = f"{name}.list"
        lines = convert(read(name), behavior)
        output[f"ruleset/{filename}"] = ("\n".join(lines) + "\n").encode("utf-8")
        remote.append(f"RULE-SET,{RULESET_URL}{filename},{policy}")
    output["routing.sgmodule"] = module(
        "Private Proxy · Routing", "Remote rule sets", remote
    )
    split = len(ROUTING_DOMAIN)
    output["routing-domain.sgmodule"] = module(
        "Private Proxy · Routing Domain", "Remote domain rule sets", remote[:split]
    )
    output["routing-ip.sgmodule"] = module(
        "Private Proxy · Routing IP", "Remote IP and process rule sets", remote[split:]
    )
    return output


def validate_shadowrocket(outputs):
    config = (ROOT / "Shadowrocket/config.conf").read_text(encoding="utf-8")
    for line in config.splitlines():
        if not line.startswith(("RULE-SET,", "DOMAIN-SET,")):
            continue
        kind, url, *_ = line.split(",")
        if kind != "RULE-SET" or not url.startswith(RULESET_URL) or (
            "ruleset/" + url.removeprefix(RULESET_URL) not in outputs
        ):
            raise ValueError(f"Invalid Shadowrocket rule set: {line}")


def main():
    if len(sys.argv) > 2:
        raise SystemExit(f"Usage: {sys.argv[0]} [connectivity-check.yaml]")
    if len(sys.argv) == 2:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    outputs = build(data)
    validate_shadowrocket(outputs)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for existing in [*OUTPUT.glob("*.sgmodule"), *OUTPUT.glob("ruleset/*.list")]:
        if existing.relative_to(OUTPUT).as_posix() not in outputs:
            existing.unlink()
            print(f"Removed stale artifact: {existing.name}")
    for name, content in outputs.items():
        target = OUTPUT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        print(f"Wrote {name} ({len(content)} bytes)")


if __name__ == "__main__":
    main()

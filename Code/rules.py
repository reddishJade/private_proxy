"""Normalize upstream rules without changing their matching scope."""
import re

DOMAIN = re.compile(r"^[a-zA-Z0-9_]([a-zA-Z0-9_-]*[a-zA-Z0-9_])?(\.[a-zA-Z0-9_]([a-zA-Z0-9_-]*[a-zA-Z0-9_])?)*$")
IPV4 = re.compile(r"^(\d{1,3}\.){3}\d{1,3}/\d{1,2}$")
IPV6 = re.compile(r"^([0-9a-fA-F:]+)/\d{1,3}$")
DIRTY_CONTENT = re.compile(r"update.*time|更新时间|规则数量|[0-9]{4}-[0-9]{2}-[0-9]{2}|payload|---", re.I)
DIRTY_DOMAIN = re.compile(r"_rul[e3]s[e3]t|_made_by_|^[0-9][a-z0-9_]*_|sukkaw|5ukk4w|update.*time|[0-9]{4}-[0-9]{2}-[0-9]{2}", re.I)
CLASSICAL = set("""
DOMAIN DOMAIN-SUFFIX DOMAIN-KEYWORD DOMAIN-WILDCARD DOMAIN-REGEX
IP-CIDR IP-CIDR6 IP-SUFFIX IP-ASN GEOIP DST-PORT SRC-PORT IN-PORT
PROCESS-PATH PROCESS-NAME PROCESS-PATH-REGEX PROCESS-NAME-REGEX
IN-TYPE IN-USER IN-NAME UID NETWORK DSCP
""".split())


def clean_rule(rule):
    rule = rule.strip()
    if not rule or rule.startswith("#"):
        return ""
    index = rule.find(" #")
    if index == -1:
        index = rule.find("\t#")
    if index != -1:
        rule = rule[:index].strip()
    return "" if DIRTY_CONTENT.search(rule) else rule


def valid_domain(value):
    return bool(DOMAIN.fullmatch(value) and not DIRTY_DOMAIN.search(value))


def valid_ip(value):
    return bool(IPV4.fullmatch(value) or IPV6.fullmatch(value))


def transform(rule, source, target):
    parts = rule.split(",")
    complete = len(parts) > 1
    kind = parts[0].strip()
    value = parts[1].strip() if complete else rule
    if target == "domain":
        if source not in ("classical", "domain"):
            return
        if complete:
            if source == "classical" and parts[0] != kind:
                return
            if kind in ("DOMAIN", "DOMAIN-SUFFIX") and valid_domain(value):
                return "+." + value if kind == "DOMAIN-SUFFIX" else value
        elif source == "domain" and valid_domain(rule[2:] if rule.startswith("+.") else rule):
            return rule
    elif target == "ipcidr":
        if source not in ("classical", "ipcidr"):
            return
        if complete:
            if source == "classical" and parts[0] != kind:
                return
            if kind in ("IP-CIDR", "IP-CIDR6"):
                return value
        elif source == "ipcidr" and valid_ip(rule):
            return rule
    elif target == "classical":
        if source == "ipcidr":
            return rule if complete else f"IP-CIDR{'6' if ':' in rule else ''},{rule}"
        if source == "domain":
            if complete:
                return rule
            for prefix in ("+.", "*.", "."):
                if rule.startswith(prefix):
                    return f"DOMAIN-SUFFIX,{rule[len(prefix):]}" if valid_domain(rule[len(prefix):]) else None
            return f"DOMAIN,{rule}" if valid_domain(rule) else None
        if source != "classical":
            return
        if not complete:
            if valid_domain(rule):
                return f"DOMAIN,{rule}"
            if rule.startswith("+.") and valid_domain(rule[2:]):
                return f"DOMAIN-SUFFIX,{rule[2:]}"
            if valid_ip(rule):
                return f"IP-CIDR{'6' if ':' in rule else ''},{rule}"
        elif kind in CLASSICAL:
            if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
                valid = valid_domain(value)
            elif kind == "IP-CIDR":
                valid = IPV4.fullmatch(value)
            elif kind == "IP-CIDR6":
                valid = IPV6.fullmatch(value)
            elif kind in ("DST-PORT", "SRC-PORT"):
                valid = re.fullmatch(r"\d+(-\d+)?", value)
            else:
                valid = value
            if valid:
                return rule


def process_rules(rules, source, target):
    result = []
    for rule in rules:
        if converted := transform(rule, source, target):
            result.append(converted)
            parts = converted.split(",")
            if len(parts) > 1 and parts[0].strip().upper() == "PROCESS-NAME":
                name = parts[1].strip()
                if name and not name.lower().endswith(".exe"):
                    parts[1] = name + ".exe"
                    result.append(",".join(parts))
    return result


def exclude_domain_overlaps(rules, opposing):
    """Filter exact and suffix conflicts between supplemental domain sets."""
    suffix_prefixes = ("+.", ".", "*.")
    opposing_domains = set()
    opposing_suffixes = set()
    opposing_ancestors = set()

    for rule in opposing:
        domain = rule.lower().lstrip("+*.")
        opposing_domains.add(domain)
        if rule.startswith(suffix_prefixes):
            # Treat narrower wildcard forms as full suffixes when checking conflicts.
            opposing_suffixes.add(domain)
        while "." in domain:
            domain = domain.split(".", 1)[1]
            opposing_ancestors.add(domain)

    accepted = []
    for rule in rules:
        domain = rule.lower().lstrip("+*.")
        if domain in opposing_domains:
            continue
        if rule.startswith(suffix_prefixes) and domain in opposing_ancestors:
            continue
        while "." in domain:
            domain = domain.split(".", 1)[1]
            if domain in opposing_suffixes:
                break
        else:
            accepted.append(rule)

    return accepted

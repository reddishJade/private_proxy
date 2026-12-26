"""Build Anywhere subscriptions from Sukka providers and selected local supplements."""

import argparse
import hashlib
import ipaddress
import json
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO = 'reddishJade/private_proxy'
RAW = f'https://raw.githubusercontent.com/{REPO}/anywhere-published/Rules/'
LIMIT = 100_000


def discover(directory, config):
    sources = defaultdict(list)
    for path in sorted(directory.glob('skk-*.yaml')):
        stem = path.stem[4:].removesuffix('@ip')
        if stem in config['exclude'] or stem.startswith(tuple(config['excludePrefixes'])):
            continue
        sources[config['merge'].get(stem, stem)].append(path)
    for stem, paths in config.get('supplement', {}).items():
        if stem not in sources:
            raise ValueError(f'Missing Sukka category for local supplement: {stem}')
        sources[stem].extend(ROOT / path for path in paths)
    return sources


def parse(data, allow_single=False):
    # Keep YAML scalars such as 'on' and 'no' as strings.
    payload = yaml.load(data, Loader=yaml.BaseLoader)['payload']
    if not isinstance(payload, list):
        raise ValueError('Expected a YAML payload list')
    rows = set()
    stats = dict(exactWidened=0, exactSkipped=0, unsupported=0, markers=0)
    for raw in payload:
        value = raw.strip().lower().removesuffix('.')
        if value.endswith(('sukk4w.skk.moe', '5ukk4w.skk.moe')):
            stats['markers'] += 1
        elif '/' in value:
            try:
                network = ipaddress.ip_network(value, strict=False)
            except ValueError:
                stats['unsupported'] += 1
                continue
            rows.add(f'{0 if network.version == 4 else 1}, {network}')
        else:
            domain = value.removeprefix('+.')
            if (not re.fullmatch(r'[a-z0-9_](?:[a-z0-9_.-]*[a-z0-9_])?', domain)
                    or '..' in domain or ('.' not in domain and not allow_single)):
                stats['unsupported'] += 1
                continue
            if domain == value:
                stats['exactWidened'] += 1
            rows.add(f'2, {domain}')
    return rows, stats


def audit(sets):
    index = defaultdict(list)
    for name, rules in sets.items():
        for rule in rules:
            index[rule].append(name)
    duplicates, overlaps = [], []
    duplicate_count = overlap_count = 0
    pairs = Counter()
    for rule, names in index.items():
        if len(names) > 1:
            duplicate_count += 1
            if len(duplicates) < 2000:
                duplicates.append(dict(row=rule, ids=names))
            for a, b in combinations(sorted(names), 2):
                pairs[f'duplicate: {a} / {b}'] += 1
        if not rule.startswith('2, '):
            continue
        domain = suffix = rule[3:]
        while '.' in suffix:
            suffix = suffix.split('.', 1)[1]
            for broad in index.get('2, ' + suffix, []):
                for narrow in names:
                    if narrow == broad:
                        continue
                    overlap_count += 1
                    pairs[f'suffix: {narrow} / {broad}'] += 1
                    if len(overlaps) < 2000:
                        overlaps.append(dict(narrow=narrow, domain=domain, broad=broad, suffix=suffix))
    return dict(duplicateCount=duplicate_count, conflictCount=overlap_count, byPair=pairs,
                duplicates=duplicates, conflicts=overlaps, samplesLimitedTo=2000,
                scope='Exact-pattern duplicates and domain-suffix overlaps across sets.')


def parts(item, rules):
    count = (len(rules) + LIMIT - 1) // LIMIT
    for number, start in enumerate(range(0, len(rules), LIMIT), 1):
        part = item.copy()
        if count > 1:
            part.update(parent=item['id'], part=number, parts=count)
            if number > 1:
                part['id'] += f'-{number}'
            part['description'] += f'（分片 {number}/{count}，完整集合须导入所有分片）'
        yield part, rules[start:start + LIMIT]


def render(item, rules):
    name = item['id']
    lines = [f'# NAME: {name}', f"# DESCRIPTION: {item['description']}", f'# RULES: {len(rules)}']
    for report in item['reports']:
        lines.append(('# SOURCE: {source}; accepted={accepted}; widened={exactWidened}; '
                      'exact skipped={exactSkipped}; unsupported={unsupported}; marker={markers}').format(**report))
    return '\n'.join([*lines, f'name = {name}', '', *rules, '']).encode()


def markdown(rows, groups):
    lines = ['# Anywhere · 规则目录', '',
             '在 Anywhere 的 Routing 中添加订阅，或在 Safari 中打开导入地址。', '',
             '规则文件不预设分流策略。订阅更新保留本地设置。若规则集有多个分片，请导入全部分片。', '',
             '请显式设置 download、ai、cdn、global 的策略；同一优先级内更具体的后缀优先，相同后缀建议按 download → ai → cdn → global 排序。', '']
    for group in [*groups, '其他']:
        items = [row for row in rows if row['group'] == group]
        if not items:
            continue
        lines.extend([f'## {group}', '', '| 规则 | 条数 | 订阅 | 导入地址 |', '| --- | ---: | --- | --- |'])
        for item in items:
            label = item['id']
            url = RAW + label + '.arrs'
            if 'parts' in item:
                label += f"（{item['part']}/{item['parts']}）"
            lines.append(f"| {label} | {item['count']:,} | [订阅]({url}) | `anywhere://add-rule-set?link={url}` |")
        lines.append('')
    lines.append(f'[配置说明](https://github.com/{REPO}/blob/main/Anywhere/README.md) · '
                 '[规则来源](catalog.json) · [规则审计](audit.json)')
    return '\n'.join(lines) + '\n'


def build(target):
    config = yaml.safe_load((ROOT / 'Anywhere/catalog.yaml').read_bytes())
    sources = discover(ROOT / 'Mihomo/Provider', config)
    groups = {stem: group for group, stems in config['groups'].items() for stem in stems}
    sets, rows, unavailable = {}, [], []
    directory = target / 'Rules'
    directory.mkdir(parents=True, exist_ok=True)
    for stem, paths in sources.items():
        name = config['names'].get(stem, stem)
        rules, inputs, reports = set(), [], []
        for path in paths:
            data = path.read_bytes()
            accepted, stats = parse(data, allow_single=stem == 'lan')
            relative = path.relative_to(ROOT).as_posix()
            if not path.name.startswith('skk-'):
                if not accepted or stats['unsupported']:
                    raise ValueError(f'Invalid local Anywhere supplement: {relative}')
                origin = f'https://github.com/{REPO}/blob/main/{relative}'
            else:
                origin = f'https://ruleset.skk.moe/ (Code/skk_ruleset.py → {path.name})'
            rules.update(accepted)
            inputs.append(dict(path=relative, format='yaml', origin=origin))
            reports.append(dict(**stats, accepted=len(accepted), source=origin, path=relative,
                                sha256=hashlib.sha256(data).hexdigest()))
        if not rules:
            unavailable.append(dict(id=name, reason='兼容路由条目：0'))
            continue
        sets[name] = sorted(rules)
        family = 'Sukka + private_proxy' if stem in config.get('supplement', {}) else 'Sukka'
        item = dict(id=name, group=groups.get(stem, '其他'), description=f'{family} {stem}',
                    sources=inputs, widen=True, allowSingle=stem == 'lan', family=family,
                    upstreamName=stem, reports=reports)
        for part, chunk in parts(item, sets[name]):
            body = render(part, chunk)
            (directory / (part['id'] + '.arrs')).write_bytes(body)
            rows.append(dict(**part, count=len(chunk), sha256=hashlib.sha256(body).hexdigest()))
    for required in ('AppleCDN', 'MicrosoftCDN', 'ChinaDomain', 'Telegram', 'ai'):
        if required not in sets:
            raise ValueError(f'Missing Sukka rules: {required}')
    status = dict(excluded=config['exclude'], excludedPrefixes=config['excludePrefixes'], unavailable=unavailable)
    for filename, content in [('catalog', rows), ('audit', audit(sets)), ('unavailable', status)]:
        (target / f'{filename}.json').write_text(json.dumps(content, ensure_ascii=False, indent=2) + '\n',
                                               encoding='utf8', newline='\n')
    (target / 'README.md').write_text(markdown(rows, config['groups']), encoding='utf8', newline='\n')
    print(f'Built {len(rows)} Anywhere files in {target}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, nargs='?', default=ROOT / 'Anywhere/dist')
    build(parser.parse_args().target)

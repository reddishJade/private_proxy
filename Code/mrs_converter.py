#!/usr/bin/env python3
"""Compile domain/IP providers and validate both templates without rewriting them."""
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = ROOT / 'Mihomo/Provider'
TEMPLATES = (ROOT / 'Mihomo/Rule.yaml', ROOT / 'Mihomo/Full_Config/mihomo.yaml')
BASE = 'https://raw.githubusercontent.com/reddishJade/private_proxy/refs/heads/main/Mihomo/Provider/'
CHECK_URL = 'https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/connectivity-check.mrs'


def provider_behaviors():
    entries = yaml.safe_load((ROOT / 'Code/config.yaml').read_text(encoding='utf-8'))
    behaviors = {Path(e['path']).stem: e['behavior'] for e in entries if e['format'] == 'yaml'}
    for source in PROVIDERS.glob('*.yaml'):
        name = source.stem
        if name.startswith(('skk-', 'dler-')):
            behaviors[name] = 'ipcidr' if name.endswith('@ip') else 'domain'
        if name not in behaviors:
            raise ValueError(f'Unmanaged provider: {source}')
    return behaviors


def compile_providers(behaviors):
    with TemporaryDirectory(dir=PROVIDERS) as tmp:
        for name, behavior in behaviors.items():
            source = PROVIDERS / f'{name}.yaml'
            if not source.is_file() or not source.stat().st_size:
                raise ValueError(f'Missing provider: {source}')
            if behavior == 'classical':
                if not yaml.safe_load(source.read_bytes()).get('payload'):
                    raise ValueError(f'Empty provider: {source}')
                continue
            if behavior not in ('domain', 'ipcidr'):
                raise ValueError(f'Unknown behavior for {source}')
            target = Path(tmp) / f'{name}.mrs'
            subprocess.run([ROOT / '.github/bin/mihomo', 'convert-ruleset', behavior,
                            'yaml', source, target], check=True)
            if not target.stat().st_size:
                raise ValueError(f'Empty MRS: {target}')
        for target in Path(tmp).glob('*.mrs'):
            target.replace(PROVIDERS / target.name)
        for name, behavior in behaviors.items():
            if behavior == 'classical':
                (PROVIDERS / f'{name}.mrs').unlink(missing_ok=True)


def validate_templates(behaviors):
    fragment, full = [yaml.safe_load(path.read_bytes()) for path in TEMPLATES]
    for key in ('rules', 'rule-providers'):
        if fragment[key] != full[key]:
            raise ValueError(f'Template mismatch: {key}')
    providers = full['rule-providers']
    dns = full['dns']
    used = set(re.findall(r'RULE-SET,([^,)\n]+)', '\n'.join(full['rules'] + dns['fake-ip-filter'])))
    for key in dns['nameserver-policy']:
        if key.startswith('rule-set:'):
            used.update(key.split(':', 1)[1].split(','))
    if used != providers.keys():
        raise ValueError(f'Unknown or unused providers: {used ^ providers.keys()}')
    for name, provider in providers.items():
        stem = 'skk-reject-drop' if name == 'reject-drop' else name
        external = name == 'connectivity-check'
        behavior = 'domain' if external else behaviors[stem]
        fmt = 'yaml' if behavior == 'classical' else 'mrs'
        filename = f'{stem}.{fmt}'
        expected = dict(type='http', behavior=behavior, format=fmt,
                        url=CHECK_URL if external else BASE + filename, path=f'./rules/{name}.{fmt}')
        for field, value in expected.items():
            if provider.get(field) != value:
                raise ValueError(f'Invalid {name}.{field}, expected {value}')
        if not external and not (PROVIDERS / filename).stat().st_size:
            raise ValueError(f'Empty provider: {filename}')


if __name__ == '__main__':
    behaviors = provider_behaviors()
    compile_providers(behaviors)
    validate_templates(behaviors)

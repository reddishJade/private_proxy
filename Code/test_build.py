import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from core.merger import RulesMerger
import mrs_converter as mrs


class BuildTests(unittest.TestCase):
    def test_required_source_cannot_disappear_inside_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good, bad = root / 'good.yaml', root / 'bad.yaml'
            good.write_text('payload: [example.org]')
            config = root / 'config.yaml'
            config.write_text(yaml.safe_dump([{
                'path': str(root / 'out.yaml'), 'behavior': 'domain',
                'upstream': {f.name: dict(type='file', path=str(f), behavior='domain')
                             for f in (good, bad)},
            }]))
            merger = RulesMerger(str(config))
            merger.get_target_provider_dir = lambda: str(root / 'publish')
            for content in [None, b'', b'payload: []', b'payload: [', b'wrong: [example.org]',
                            b'payload: ["# comment"]', b'\xff']:
                with self.subTest(content=content):
                    if content is not None:
                        bad.write_bytes(content)
                    with self.assertRaises((RuntimeError, ValueError)):
                        merger.merge_rules()
                    self.assertFalse((root / 'publish').exists())
            bad.write_text('payload: [example.com]')
            merger.merge_rules()
            self.assertEqual(yaml.safe_load((root / 'publish/out.yaml').read_bytes())['payload'],
                             ['example.com', 'example.org'])

    def test_comment_only_sukka_projection_is_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'config.yaml'
            config.write_text('- path: unused.yaml')
            merger = RulesMerger(str(config))
            source = dict(type='http', url='https://example.invalid/cloudmounter.txt',
                          format='txt', behavior='classical')
            with patch('core.fetchers.requests.get') as get:
                response = get.return_value
                response.headers = {'content-type': 'text/plain'}
                response.text = '# Size: 0\n# Publisher marker\n'
                for behavior in ('domain', 'ipcidr'):
                    with self.subTest(behavior=behavior):
                        self.assertEqual(merger._process_source(
                            {**source, 'allow_empty_projection': True}, behavior), [])
                        with self.assertRaisesRegex(ValueError, 'Empty rule source'):
                            merger._process_source(source, behavior)
                response.text = ''
                with self.assertRaisesRegex(RuntimeError, '解析结果为空'):
                    merger._process_source({**source, 'allow_empty_projection': True}, 'domain')
                response.text = 'Updated time: invalid'
                with self.assertRaisesRegex(ValueError, 'Empty rule source'):
                    merger._process_source({**source, 'allow_empty_projection': True}, 'domain')

    def test_only_skip_deprecated_sukka_sources_with_replacements(self):
        from skk_ruleset import discover_clash_entries
        old = '<a href="/Clash/non_ip/apple_cdn.txt">old</a>'
        new = '<a href="/Clash/domainset/apple_cdn.txt">new</a>'
        with self.assertRaisesRegex(ValueError, 'Missing replacement'):
            discover_clash_entries(old)
        self.assertEqual(discover_clash_entries(old + new), discover_clash_entries(new))

    def test_blocking_boundaries(self):
        config = yaml.safe_load(mrs.TEMPLATES[1].read_bytes())
        rules = config['rules']
        early = rules.index('RULE-SET,reject@ip,REJECT,no-resolve')
        late = rules.index('RULE-SET,reject@ip,REJECT')
        self.assertTrue(all('REJECT' in rule for rule in rules[:early]))
        self.assertLess(rules.index('RULE-SET,domestic,DIRECT'), late)
        self.assertLess(late, rules.index('RULE-SET,private@ip,DIRECT,no-resolve'))
        self.assertLess(late, rules.index('RULE-SET,applications,DIRECT'))
        self.assertIn('rule-set:reject@ip', config['sniffer']['skip-dst-address'])
        hosts = ['safebrowsing.googleapis.com', 'safebrowsing.googleapis-cn.com',
                 'token.safebrowsing.apple', 'safebrowsing.urlsec.qq.com']
        for name in ('reject', 'skk-reject-drop'):
            blocked = set(yaml.safe_load((mrs.PROVIDERS / f'{name}.yaml').read_bytes())['payload'])
            for host in hosts:
                self.assertNotIn(host, blocked)
                labels = host.split('.')
                for i in range(len(labels)):
                    self.assertNotIn('+.' + '.'.join(labels[i:]), blocked)

    def test_business_routes(self):
        config = yaml.safe_load(mrs.TEMPLATES[1].read_bytes())
        rules = config['rules']
        for host in ('downloads.claude.ai', 'downloads.cursor.com'):
            self.assertLess(rules.index(f'DOMAIN,{host},CDN'), rules.index('RULE-SET,ai,AI'))
        self.assertLess(rules.index('RULE-SET,download,CDN'), rules.index('RULE-SET,cdn,CDN'))
        self.assertLess(rules.index('RULE-SET,cdn,CDN'), rules.index('RULE-SET,proxy,Proxy'))
        self.assertNotIn('github', config['rule-providers'])
        self.assertNotIn('GitHub', {group['name'] for group in config['proxy-groups']})
        self.assertNotIn('rule-set:github', config['dns']['nameserver-policy'])
        policy = config['dns']['nameserver-policy']
        self.assertTrue(all(url.endswith('#AI') for url in policy['rule-set:ai']))
        for host in ('downloads.claude.ai', 'downloads.cursor.com'):
            self.assertLess(list(policy).index(host), list(policy).index('rule-set:ai'))

        def payload(name):
            return set(yaml.safe_load((mrs.PROVIDERS / f'{name}.yaml').read_bytes())['payload'])

        downloads = payload('download')
        self.assertTrue({'release-assets.githubusercontent.com', 'codeload.github.com',
                         'objects.githubusercontent.com', 'downloads.claude.ai'} <= downloads)
        self.assertFalse({'uploads.github.com', '+.uploads.github.com', '+.github.com'} & downloads)
        self.assertTrue({'businessaicode.googleapis.com', '+.cursor.com'} <= payload('ai'))
        self.assertTrue({'downloads.cursor.com', 'marketplace.cursorapi.com',
                         'antigravity-hub-auto-updater-974169037036.us-central1.run.app',
                         'antigravity-cli-auto-updater-974169037036.us-central1.run.app'} <= downloads)
        self.assertTrue({'setup.workos.com', 'forwarder.workos.com'} <= payload('proxy'))
        self.assertTrue({'+.apzones.com', '+.apple-livephotoskit.com'} <= payload('apple'))
        self.assertTrue(all(r.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,')) for r in payload('direct')))
        self.assertEqual(payload('applications'), {'PROCESS-NAME,LocalSend', 'PROCESS-NAME,LocalSend.exe'})

    def test_service_domain_first_matches(self):
        # HTTPS host routing only; port/IP-dependent rules are deliberately not simulated.
        config = yaml.safe_load(mrs.TEMPLATES[1].read_bytes())
        cache = {}

        def domains(name):
            if name not in cache:
                exact, suffix = set(), set()
                provider = 'skk-reject-drop' if name == 'reject-drop' else name
                entries = yaml.safe_load((mrs.PROVIDERS / f'{provider}.yaml').read_bytes())['payload']
                for rule in entries:
                    if rule.startswith('DOMAIN,'):
                        exact.add(rule.split(',')[1])
                    elif rule.startswith('DOMAIN-SUFFIX,'):
                        suffix.add(rule.split(',')[1])
                    elif rule.startswith('+.'):
                        suffix.add(rule[2:])
                    else:
                        exact.add(rule)
                cache[name] = exact, suffix
            return cache[name]

        def route(host):
            labels = host.split('.')
            candidates = {'.'.join(labels[i:]) for i in range(len(labels))}
            for rule in config['rules']:
                parts = rule.split(',')
                if parts[0] == 'DOMAIN' and parts[1] == host:
                    return parts[2]
                if (parts[0] == 'RULE-SET'
                        and config['rule-providers'][parts[1]]['behavior'] != 'ipcidr'):
                    exact, suffix = domains(parts[1])
                    if host in exact or candidates & suffix:
                        return parts[2]
            return 'Final'

        for hostname, expected in {
            'api.openai.com': 'AI',
            'files.oaiusercontent.com': 'AI',
            'cursor.com': 'AI',
            'api.cursor.com': 'AI',
            'downloads.claude.ai': 'CDN',
            'downloads.cursor.com': 'CDN',
            'marketplace.cursorapi.com': 'CDN',
            'antigravity-hub-auto-updater-974169037036.us-central1.run.app': 'CDN',
            'antigravity-cli-auto-updater-974169037036.us-central1.run.app': 'CDN',
            'setup.workos.com': 'Proxy',
            'forwarder.workos.com': 'Proxy',
            'github.com': 'Proxy',
            'api.github.com': 'Proxy',
            'uploads.github.com': 'Proxy',
            'raw.githubusercontent.com': 'CDN',
            'avatars.githubusercontent.com': 'CDN',
            'github.githubassets.com': 'CDN',
            'release-assets.githubusercontent.com': 'CDN',
            'objects.githubusercontent.com': 'CDN',
            'codeload.github.com': 'CDN',
            'ghcr.io': 'CDN',
        }.items():
            with self.subTest(hostname=hostname):
                self.assertEqual(route(hostname), expected)

    def test_anywhere_local_supplements(self):
        from anywhere_converter import ROOT, build, parse
        config = yaml.safe_load((ROOT / 'Anywhere/catalog.yaml').read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            build(target)
            catalog = {item['id']: item for item in json.loads((target / 'catalog.json').read_text())}
            for name, paths in config['supplement'].items():
                ids = [key for key, item in catalog.items() if item.get('parent', key) == name]
                published = {row for key in ids
                             for row in (target / f'Rules/{key}.arrs').read_text().splitlines()}
                item = catalog[name]
                self.assertEqual(item['family'], 'Sukka + local')
                for path in paths:
                    expected, _ = parse((ROOT / path).read_bytes())
                    self.assertTrue(expected <= published, expected - published)
                    self.assertIn(path, {source['path'] for source in item['sources']})
            ai = set((target / 'Rules/ai.arrs').read_text().splitlines())
            self.assertTrue({'2, openai.com', '2, oaiusercontent.com',
                             '2, businessaicode.googleapis.com',
                             '2, cursor.com'} <= ai)
            for path in (ROOT / 'Mihomo/Provider').glob('skk-ai*.yaml'):
                if path.stem not in ('skk-ai', 'skk-ai@ip'):
                    continue
                upstream, _ = parse(path.read_bytes())
                self.assertTrue(upstream <= ai, 'Sukka AI source entries lost')

            # Anywhere: same explicit-action tier, deepest suffix wins;
            # identical suffixes use Routing list order.
            order = ['download', 'ai', 'cdn', 'global']
            domains = {name: {line[3:] for key, item in catalog.items()
                              if item.get('parent', key) == name
                              for line in (target / f'Rules/{key}.arrs').read_text().splitlines()
                              if line.startswith('2, ')} for name in order}
            for hostname, expected in {
                'api.openai.com': 'ai',
                'files.oaiusercontent.com': 'ai',
                'businessaicode.googleapis.com': 'ai',
                'api.cursor.com': 'ai',
                'downloads.cursor.com': 'download',
                'downloads.claude.ai': 'download',
                'marketplace.cursorapi.com': 'download',
                'antigravity-cli-auto-updater-974169037036.us-central1.run.app': 'download',
                'setup.workos.com': 'global',
                'forwarder.workos.com': 'global',
            }.items():
                labels = hostname.split('.')
                matches = [(i, rank, name) for i in range(len(labels))
                           for rank, name in enumerate(order)
                           if '.'.join(labels[i:]) in domains[name]]
                self.assertEqual(min(matches)[2], expected, hostname)

    def test_templates_are_read_only_and_check_behavior(self):
        behaviors = mrs.provider_behaviors()
        before = [path.read_bytes() for path in mrs.TEMPLATES]
        mrs.validate_templates(behaviors)
        self.assertEqual(before, [path.read_bytes() for path in mrs.TEMPLATES])
        with self.assertRaisesRegex(ValueError, 'ai.behavior'):
            mrs.validate_templates({**behaviors, 'ai': 'ipcidr'})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'fragment.yaml'
            path.write_bytes(before[0].replace(b'MATCH,Final', b'MATCH,DIRECT'))
            with patch.object(mrs, 'TEMPLATES', (path, mrs.TEMPLATES[1])):
                with self.assertRaisesRegex(ValueError, 'Template mismatch'):
                    mrs.validate_templates(behaviors)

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
        self.assertLess(rules.index('DOMAIN,downloads.claude.ai,CDN'), rules.index('RULE-SET,ai,AI'))
        self.assertLess(rules.index('RULE-SET,download,CDN'), rules.index('RULE-SET,github,GitHub'))
        policy = config['dns']['nameserver-policy']
        self.assertTrue(all(url.endswith('#AI') for url in policy['rule-set:ai']))
        self.assertLess(list(policy).index('downloads.claude.ai'), list(policy).index('rule-set:ai'))

        def payload(name):
            return set(yaml.safe_load((mrs.PROVIDERS / f'{name}.yaml').read_bytes())['payload'])

        downloads = payload('download')
        self.assertTrue({'release-assets.githubusercontent.com', 'codeload.github.com',
                         'objects.githubusercontent.com', 'downloads.claude.ai'} <= downloads)
        self.assertFalse({'uploads.github.com', '+.uploads.github.com', '+.github.com'} & downloads)
        self.assertIn('businessaicode.googleapis.com', payload('ai'))
        self.assertTrue({'+.apzones.com', '+.apple-livephotoskit.com'} <= payload('apple'))
        self.assertTrue(all(r.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,')) for r in payload('direct')))
        self.assertEqual(payload('applications'), {'PROCESS-NAME,LocalSend', 'PROCESS-NAME,LocalSend.exe'})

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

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

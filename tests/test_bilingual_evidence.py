"""Public evidence mirrors must retain the numeric and status tokens."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
HISTORY = 'validation-wsl2-2026-11-04'


def read(name):
    return (DOCS / name).read_text(encoding='utf-8')


def rows_by_prefix(text, prefixes):
    rows = {}
    for line in text.splitlines():
        if not line.startswith('| '):
            continue
        fields = [x.strip() for x in line.strip('|').split('|')]
        key = fields[0]
        if key in prefixes:
            if key in rows:
                raise ValueError(f'Duplicate evidence row: {key}')
            rows[key] = fields[1:]
    return rows


class BilingualEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.en = read(HISTORY + '.md')
        self.es = read(HISTORY + '.es.md')

    def test_historical_observation_rows_exact(self):
        ids = {'WSL2-OBS-01', 'WSL2-OBS-02'}
        en, es = (rows_by_prefix(text, ids) for text in (self.en, self.es))
        self.assertEqual(set(en), ids)
        self.assertEqual(en, es)
        for date, counts in en.values():
            self.assertRegex(date, r'^2026-11-04 \d{2}:\d{2}:\d{2}$')
            self.assertEqual(counts, '56 PASS / 1 FAIL / 4 NOT_VERIFIED / 18 REVIEW_REQUIRED')

    def test_historical_resource_rows_exact(self):
        names = {'Uptime Kuma', 'Prometheus', 'Node Exporter', 'Grafana'}
        en, es = (rows_by_prefix(text, names) for text in (self.en, self.es))
        self.assertEqual(set(en), names)
        self.assertEqual(en, es)

    def test_historical_finding_ids_and_status_tokens_match(self):
        ids = {'FS-001', 'GRAF-001', 'KUMA-001', 'STORAGE-001', 'GRAF-LOG-001', 'BOUNDARY-001'}
        en, es = (rows_by_prefix(text, ids) for text in (self.en, self.es))
        self.assertEqual(set(en), ids)
        self.assertEqual(set(es), ids)
        for key in ids:
            # Status codes, not translated descriptions, are the invariant.
            self.assertEqual(re.match(r'\*\*(FAIL|NOT_VERIFIED|REVIEW_REQUIRED|NOT TESTED)', en[key][0])[1],
                             re.match(r'\*\*(FAIL|NOT_VERIFIED|REVIEW_REQUIRED|NOT TESTED)', es[key][0])[1])

    def test_historical_language_switch_and_nonclosure(self):
        self.assertIn('[Español](validation-wsl2-2026-11-04.es.md)', self.en)
        self.assertIn('[English](validation-wsl2-2026-11-04.md)', self.es)
        self.assertIn('DEGRADED', self.en)
        self.assertIn('DEGRADED', self.es)
        self.assertIn('NOT VERIFIED', self.en)
        self.assertIn('NOT VERIFIED', self.es)
        self.assertIn('29/29', self.en)
        self.assertIn('29/29', self.es)
        completion = r'(?m)^\*\*(?:Status|Estado):\s*(?:COMPLETED|COMPLETADO)\b'
        self.assertRegex('# Fictional example\n\n**Status: COMPLETED**\n', completion)
        self.assertRegex('# Ejemplo ficticio\n\n**Estado: COMPLETADO**\n', completion)
        self.assertNotRegex(self.en, completion)
        self.assertNotRegex(self.es, completion)


if __name__ == '__main__':
    unittest.main()

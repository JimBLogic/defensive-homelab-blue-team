"""Read-only parity: one synthetic model, matching English/Spanish tables and SVGs.

The model produces expectations, not live observations. Promtool verification
remains a separate execution; this guard only prevents documentation drift.
"""
from itertools import groupby
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

import run_freshness_sensitivity as study


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'exercises/005-detection-rule-tuning/synthetic-capacity'
MEDIA = ROOT / 'media'
POLICIES = ('original', '0s', '60s', '120s', '180s')
METRICS = (
    ('omitted-firing', 'firing_evaluations_during_omissions'),
    ('return-delay', 'minutes_from_fresh_return_to_firing'),
)
SVG = '{http://www.w3.org/2000/svg}'
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'


def markdown_tables(text):
    blocks = [
        list(lines)
        for is_table, lines in groupby(text.splitlines(), lambda line: line.strip().startswith('|'))
        if is_table
    ]
    return [
        [[cell.strip() for cell in row.strip().strip('|').split('|')] for row in block]
        for block in blocks
    ]


def expected_rows(matrix, metric_field):
    return [
        [row['policies'][policy][metric_field] for policy in POLICIES]
        for row in matrix
    ]


class SensitivityVisualParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.matrix = study.build_study()

    def test_expected_model_keys_are_complete_and_unique(self):
        self.assertEqual([row['omitted_minutes'] for row in self.matrix], list(range(5)))
        self.assertEqual(tuple(study.age_key(age) for age in study.AGES), POLICIES)
        for row in self.matrix:
            self.assertEqual(set(row['policies']), set(POLICIES))
            for cell in row['policies'].values():
                self.assertEqual(set(cell), {field for _, field in METRICS})
                self.assertTrue(all(type(value) is int and value >= 0 for value in cell.values()))

    def test_both_markdown_tables_match_every_model_cell(self):
        choices = {
            'en': ('freshness-sensitivity.md', 'Omitted minutes', 'Original, no age gate'),
            'es': ('freshness-sensitivity.es.md', 'Minutos omitidos', 'Original, sin límite de antigüedad'),
        }
        for lang, (name, first, second) in choices.items():
            text = (DOCS / name).read_text(encoding='utf-8')
            tables = markdown_tables(text)
            self.assertEqual(len(tables), 2, lang)
            for index, (_, field) in enumerate(METRICS):
                with self.subTest(locale=lang, metric=field):
                    table = tables[index]
                    self.assertEqual(len(table), 7)
                    self.assertEqual(table[0], [first, second, '0 s', '60 s', '120 s', '180 s'])
                    self.assertEqual(len(table[1]), 6)
                    self.assertTrue(all(re.fullmatch(r':?-{3,}:?', cell) for cell in table[1]))
                    actual = table[2:]
                    self.assertEqual([row[0] for row in actual], [str(k) for k in range(5)])
                    expected = [[str(k), *map(str, values)]
                                for k, values in enumerate(expected_rows(self.matrix, field))]
                    self.assertEqual(actual, expected)

    def test_both_svg_cells_match_every_model_cell(self):
        keys = ('data-metric', 'data-omissions', 'data-policy')
        exact = {
            (metric, str(k), policy): str(row['policies'][policy][field])
            for metric, field in METRICS
            for k, row in enumerate(self.matrix)
            for policy in POLICIES
        }
        self.assertEqual(len(exact), 50)
        for lang in ('en', 'es'):
            with self.subTest(locale=lang):
                root = ET.parse(MEDIA / f'synthetic-capacity-sensitivity.{lang}.svg').getroot()
                actual = {}
                untagged_numbers = []
                document_order = []
                for item in root.iter():
                    attrs = item.attrib
                    value = ''.join(item.itertext()).strip()
                    if any(key in attrs for key in keys):
                        self.assertEqual(item.tag, SVG + 'text')
                        self.assertTrue(all(key in attrs for key in keys))
                        key = tuple(attrs[attr] for attr in keys)
                        self.assertNotIn(key, actual, 'Duplicate SVG data cell')
                        self.assertRegex(value, r'^\d+$')
                        actual[key] = value
                        document_order.append(key)
                    elif item.tag == SVG + 'text' and re.fullmatch(r'\d+', value):
                        untagged_numbers.append(value)
                self.assertEqual(actual, exact)
                self.assertEqual(document_order, list(exact))
                # Numeric row labels remain visible, but are not extra data cells.
                self.assertEqual(untagged_numbers, [str(k) for k in range(5)] * 2)

    def test_svg_accessible_description_repeats_same_matrix_in_both_languages(self):
        words = {
            'en': ('row', ('zero', 'one', 'two', 'three', 'four')),
            'es': ('fila', ('cero', 'uno', 'dos', 'tres', 'cuatro')),
        }
        for lang, (row_word, numbers) in words.items():
            with self.subTest(locale=lang):
                root = ET.parse(MEDIA / f'synthetic-capacity-sensitivity.{lang}.svg').getroot()
                self.assertEqual(root.get(XML_LANG), lang)
                self.assertEqual(root.get('role'), 'img')
                title = root.find(SVG + 'title')
                desc = root.find(SVG + 'desc')
                self.assertIsNotNone(title)
                self.assertIsNotNone(desc)
                self.assertTrue(title.text and title.text.strip())
                self.assertTrue(desc.text and desc.text.strip())
                self.assertEqual(root.get('aria-labelledby', '').split(),
                                 [title.get('id'), desc.get('id')])
                matches = re.findall(r'\b' + row_word + r' (\w+) (\d+,\d+,\d+,\d+,\d+)', desc.text)
                expected = [
                    (numbers[k], ','.join(map(str, values)))
                    for _, field in METRICS
                    for k, values in enumerate(expected_rows(self.matrix, field))
                ]
                self.assertEqual(matches, expected)

    def test_language_matched_images_and_reciprocal_document_links(self):
        for lang, own, other in (
            ('en', 'freshness-sensitivity.md', 'freshness-sensitivity.es.md'),
            ('es', 'freshness-sensitivity.es.md', 'freshness-sensitivity.md'),
        ):
            with self.subTest(locale=lang):
                text = (DOCS / own).read_text(encoding='utf-8')
                images = re.findall(r'!\[[^\]]+\]\(([^)]+)\)', text)
                relative = f'../../../media/synthetic-capacity-sensitivity.{lang}.svg'
                self.assertEqual(images, [relative])
                self.assertEqual((DOCS / relative).resolve(), MEDIA / f'synthetic-capacity-sensitivity.{lang}.svg')
                self.assertRegex(text, r'\[[^\]]+\]\(' + re.escape(other) + r'\)')
                comparison = 'freshness-comparison.md' if lang == 'en' else 'freshness-comparison.es.md'
                self.assertRegex(text, r'\[[^\]]+\]\(' + re.escape(comparison) + r'\)')
                self.assertIn('tests/run_freshness_sensitivity.py', text)

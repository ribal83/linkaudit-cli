import csv
import json
import os
import tempfile
import unittest
from pathlib import Path

import linkaudit


class TreeTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def make_link(self, name, target):
        path = self.root / name
        os.symlink(target, path)
        return path


class ScanTests(TreeTestCase):
    def test_relative_resolving_link_ignored(self):
        (self.root / 'target').write_text('data', encoding='utf-8')
        self.make_link('ok', 'target')
        self.assertEqual(linkaudit.scan(self.root), [])

    def test_broken_link_reported(self):
        path = self.make_link('bad', 'missing')
        records = linkaudit.scan(self.root)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['path'], str(path))
        self.assertTrue(records[0]['broken'])
        self.assertFalse(records[0]['absolute'])

    def test_absolute_link_reported(self):
        target = self.root / 'target'
        target.write_text('data', encoding='utf-8')
        path = self.make_link('abs', str(target))
        records = linkaudit.scan(self.root)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['path'], str(path))
        self.assertFalse(records[0]['broken'])
        self.assertTrue(records[0]['absolute'])

    def test_broken_absolute_link_has_both_flags(self):
        self.make_link('badabs', str(self.root / 'missing'))
        records = linkaudit.scan(self.root)
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0]['broken'])
        self.assertTrue(records[0]['absolute'])

    def test_directory_symlink_reported_without_descent(self):
        self.make_link('dirlink', 'missing-dir')
        records = linkaudit.scan(self.root)
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0]['broken'])

    def test_json_payload_shape(self):
        self.make_link('bad', 'missing')
        records = linkaudit.scan(self.root)
        payload = json.loads(linkaudit.as_json(self.root, records))
        self.assertEqual(payload['root'], str(self.root))
        self.assertEqual(payload['count'], 1)
        self.assertEqual(payload['links'][0]['target'], 'missing')

    def test_csv_export_writes_header_and_row(self):
        self.make_link('bad', 'missing')
        records = linkaudit.scan(self.root)
        output = self.root / 'report.csv'
        linkaudit.write_csv(output, records)
        with output.open(newline='', encoding='utf-8') as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(rows[0]['path'], str(self.root / 'bad'))
        self.assertEqual(rows[0]['target'], 'missing')

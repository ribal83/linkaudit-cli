import contextlib
import csv
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

import linkaudit


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = linkaudit.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_json_output_and_finding_exit(self):
        os.symlink('missing', self.root / 'bad')
        code, stdout, stderr = self.run_cli([str(self.root), '--json'])
        self.assertEqual(code, 1)
        self.assertEqual(stderr, '')
        payload = json.loads(stdout)
        self.assertEqual(payload['count'], 1)

    def test_clean_tree_exits_zero(self):
        (self.root / 'plain.txt').write_text('ok', encoding='utf-8')
        code, stdout, stderr = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertEqual(stdout, '')
        self.assertEqual(stderr, '')

    def test_missing_root_exits_two(self):
        missing = self.root / 'nope'
        code, stdout, stderr = self.run_cli([str(missing)])
        self.assertEqual(code, 2)
        self.assertEqual(stdout, '')
        self.assertIn('does not exist', stderr)

    def test_csv_output_written(self):
        target = self.root / 'target'
        target.write_text('data', encoding='utf-8')
        os.symlink(str(target), self.root / 'abs')
        report = self.root / 'report.csv'
        code, stdout, stderr = self.run_cli([str(self.root), '--csv', str(report)])
        self.assertEqual(code, 1)
        self.assertEqual(stdout, '')
        self.assertEqual(stderr, '')
        with report.open(newline='', encoding='utf-8') as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['absolute'], 'True')

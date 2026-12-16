import csv
import tempfile
import unittest
from pathlib import Path

import linkaudit


class CsvQuotingTest(unittest.TestCase):
    def test_comma_in_target_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / 'a,b'
            target.write_text('x', encoding='utf-8')
            link = root / 'link'
            link.symlink_to(str(target))
            records = linkaudit.scan(root)
            self.assertEqual(len(records), 1)
            output = root / 'report.csv'
            linkaudit.write_csv(output, records)
            with output.open(newline='', encoding='utf-8') as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows[0]['target'], str(target))

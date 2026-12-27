import json
import tempfile
import unittest
from pathlib import Path

import record_ledger


def result(directory, name, *cases):
    path = Path(directory) / name
    path.write_text(json.dumps({'cases': [dict(classname=c, name=m, status=s) for c, m, s in cases]}), encoding='utf-8')
    return path


class RecordLedgerTest(unittest.TestCase):
    def test_the_ledger_is_sorted_and_has_one_line_per_invocation(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = record_ledger.load_ledger(result(directory, 'r.json', ('b.B', 'two', 'skipped'), ('a.A', 'one', 'passed')))
            self.assertEqual('a.A#one\tpassed\nb.B#two\tskipped\n', record_ledger.ledger_text(ledger))

    def test_a_class_level_record_keeps_its_empty_method_name(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = record_ledger.load_ledger(result(directory, 'r.json', ('a.A', '', 'failed')))
            self.assertEqual({'a.A#': 'failed'}, ledger)

    def test_an_invocation_recorded_twice_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                record_ledger.load_ledger(result(directory, 'r.json', ('a.A', 'one', 'passed'), ('a.A', 'one', 'passed')))

    def test_counts_are_kept_per_class_and_status(self):
        counts = record_ledger.per_class({'a.A#x': 'passed', 'a.A#y': 'passed', 'a.A#z': 'skipped', 'b.B#x': 'passed'})
        self.assertEqual({'a.A': {'passed': 2, 'skipped': 1}, 'b.B': {'passed': 1}}, counts)

    def test_two_runs_differ_by_a_missing_method_or_a_status(self):
        first = {'a.A#x': 'passed', 'a.A#y': 'passed', 'a.A#extra': 'passed'}
        second = {'a.A#x': 'passed', 'a.A#y': 'failed', 'a.A#': 'failed'}
        self.assertEqual({'onlyInFirst': ['a.A#extra'], 'onlyInSecond': ['a.A#'], 'different': ['a.A#y']},
                         record_ledger.compare(first, second))


if __name__ == '__main__':
    unittest.main()

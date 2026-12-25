import json
import tempfile
import unittest
from pathlib import Path

from maven import ROOT
from run_classes import aggregate, not_applicable_classes, selection_candidates
from run_tcks import write_run_summary


class JwtApplicabilityTests(unittest.TestCase):
    def suite(self):
        return next(s for s in json.loads((ROOT / 'matrix.json').read_text())['suites'] if s['id'] == 'jwt-2.1')

    def inventory(self):
        return next(r for r in json.loads((ROOT / 'reports/inventory.json').read_text()) if r['id'] == 'jwt-2.1')

    def test_every_disposition_is_explicit_and_complete(self):
        suite = self.suite()
        known = {c['name']: c for c in self.inventory()['candidateClasses']}
        self.assertEqual(4, len(suite['applicability']))
        for entry in suite['applicability']:
            self.assertEqual(len(known[entry['class']]['methods']), entry['methods'])
            self.assertTrue(entry['disposition'] and entry['group'] and entry['reason'])

    def test_dispositioned_classes_are_not_executed_but_everything_else_is(self):
        suite, inventory = self.suite(), self.inventory()
        selected = set(selection_candidates(suite, inventory))
        every = {c['name'] for c in inventory['candidateClasses']}
        self.assertEqual(every - not_applicable_classes(suite), selected)
        self.assertEqual(45, len(selected))

    def test_dispositions_travel_with_the_aggregate_and_the_summary(self):
        suite = self.suite()
        row = dict(selectedClass='A', status='PASSED_DIAGNOSTIC', exitCode=0, elapsedSeconds=1,
                   counts=dict(passed=1, failed=0, skipped=0),
                   cases=[dict(classname='A', name='t', status='passed', report='TEST-A.xml')], issues=[], command=['mvn'])
        result = aggregate(suite, [row], 1)
        self.assertEqual(suite['applicability'], result['applicability'])
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            write_run_summary(run, [suite], [result])
            text = (run / 'SUMMARY.md').read_text(encoding='utf-8')
        self.assertIn('NOT_APPLICABLE_OPTIONAL_CONTAINER', text)
        self.assertIn('EXCLUDED_BY_OFFICIAL_SUITE', text)


if __name__ == '__main__':
    unittest.main()

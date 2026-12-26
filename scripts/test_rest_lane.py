import json
import unittest
from pathlib import Path

import run_tcks
from maven import ROOT


class RestLaneTest(unittest.TestCase):
    def suite(self):
        return next(row for row in json.loads((ROOT / 'matrix.json').read_text())['suites'] if row['id'] == 'jakarta-rest')

    def test_a_class_recorded_as_not_applicable_is_excluded_from_the_suite_run_and_the_discovery(self):
        suite = self.suite()
        self.assertEqual('-Dtck.rest.excluded=ee.jakarta.tck.ws.rs.sebootstrap.SeBootstrapIT', run_tcks.rest_exclusion(suite))
        self.assertIn(run_tcks.rest_exclusion(suite), run_tcks.suite_maven_options(suite, Path('jvm.args')))

    def test_several_classes_are_separated_by_a_character_that_cmd_exe_keeps_in_one_argument(self):
        option = run_tcks.rest_exclusion(dict(applicability=[dict(**{'class': 'a.A'}), dict(**{'class': 'b.B'})]))
        self.assertEqual('-Dtck.rest.excluded=a.A:b.B', option)

    def test_a_suite_without_dispositions_excludes_nothing(self):
        self.assertEqual('-Dtck.rest.excluded=', run_tcks.rest_exclusion(dict(id='x')))


if __name__ == '__main__':
    unittest.main()

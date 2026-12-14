"""Regression tests for the Surefire evidence consumed by the TCK gate."""
import tempfile
import unittest
from pathlib import Path

from run_tcks import parse_reports


class SurefireReportsTest(unittest.TestCase):
    def parse(self, report):
        with tempfile.TemporaryDirectory() as directory:
            reports = Path(directory)
            (reports / 'TEST-Smoke.xml').write_text(report, encoding='utf-8')
            return parse_reports(reports)

    def test_consistent_smoke_pass(self):
        cases, issues = self.parse(
            '<testsuite tests="1" failures="0" errors="0" skipped="0">'
            '<testcase classname="Smoke" name="deploy"/>'
            '</testsuite>'
        )
        self.assertEqual([case['status'] for case in cases], ['passed'])
        self.assertEqual(issues, [])

    def test_deployment_error_is_a_failed_case(self):
        cases, issues = self.parse(
            '<testsuite tests="1" failures="0" errors="1" skipped="0">'
            '<testcase classname="Smoke" name="deploy">'
            '<error type="org.jboss.arquillian.container.spi.client.container.DeploymentException"'
            ' message="induced deployment failure"/>'
            '</testcase></testsuite>'
        )
        self.assertEqual([case['status'] for case in cases], ['failed'])
        self.assertEqual([issue['kind'] for issue in issues], ['TEST_OR_DEPLOYMENT_FAILURE'])
        self.assertEqual(issues[0]['test'], 'Smoke#deploy')
        self.assertEqual(issues[0]['message'], 'induced deployment failure')

    def test_missing_nonpassing_records_are_gate_issues(self):
        for attribute in ('tests', 'failures', 'errors', 'skipped'):
            with self.subTest(attribute=attribute):
                declared = 2 if attribute == 'tests' else 1
                cases, issues = self.parse(
                    f'<testsuite {attribute}="{declared}">'
                    '<testcase classname="Smoke" name="deploy"/>'
                    '</testsuite>'
                )
                self.assertEqual([case['status'] for case in cases], ['passed'])
                self.assertEqual([issue['kind'] for issue in issues], ['REPORT_COUNT_MISMATCH'])
                self.assertIn(f'{attribute}={declared}', issues[0]['message'])
                self.assertEqual(issues[0]['report'], 'TEST-Smoke.xml')

    def test_unrecognized_root_cannot_supply_passing_cases(self):
        cases, issues = self.parse('<report><testcase classname="Smoke" name="deploy"/></report>')
        self.assertEqual(cases, [])
        self.assertEqual([issue['kind'] for issue in issues], ['REPORT_STRUCTURE'])


if __name__ == '__main__':
    unittest.main()

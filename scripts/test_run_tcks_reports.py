"""Regression tests for the Surefire evidence consumed by the TCK gate."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from run_tcks import metrics_api_evidence, parse_reports, record_suite_error, write_run_summary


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


class MetricsApiEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.suite = dict(group='org.eclipse.microprofile.metrics',
                          artifact='microprofile-metrics-api-tck', version='5.1.2')
        checksum = hashlib.sha256(b'fixture').hexdigest()
        self.inventory = dict(
            coordinate='org.eclipse.microprofile.metrics:microprofile-metrics-api-tck:5.1.2',
            sha256=checksum,
            candidateClasses=[dict(name='tck.Outer$Nested', methods=[]), dict(name='tck.Parameterized')],
        )
        self.artifact = dict(path='microprofile-metrics-api-tck-5.1.2.jar', sha256=checksum)
        self.cases = [dict(classname='tck.Outer$Nested', name='inheritedMethod'),
                      dict(classname='tck.Parameterized', name='verify[0]'),
                      dict(classname='tck.Parameterized', name='verify[1]')]

    def test_nested_and_parameterized_reports_cover_the_inventory(self):
        evidence, issues = metrics_api_evidence(self.suite, self.inventory, [self.artifact], self.cases)
        self.assertEqual(issues, [])
        self.assertEqual(evidence['selection'], dict(expectedClasses=2, reportedClasses=2,
                                                     reportedInvocations=3, missing=[], unexpected=[]))
        self.assertEqual(evidence['metricsApiInput']['artifacts'], [self.artifact])

    def test_equal_class_totals_can_hide_missing_and_unexpected_classes(self):
        cases = self.cases[1:] + [dict(classname='local.Smoke', name='deploy')]
        evidence, issues = metrics_api_evidence(self.suite, self.inventory, [self.artifact], cases)
        self.assertEqual(evidence['selection']['missing'], ['tck.Outer$Nested'])
        self.assertEqual(evidence['selection']['unexpected'], ['local.Smoke'])
        self.assertEqual([issue['kind'] for issue in issues], ['TEST_SELECTION_MISMATCH'])

    def test_empty_inventory_selection_is_an_issue(self):
        inventory = dict(self.inventory, candidateClasses=[])
        _, issues = metrics_api_evidence(self.suite, inventory, [self.artifact], [])
        self.assertEqual([issue['kind'] for issue in issues], ['TEST_SELECTION_MISMATCH'])

    def test_missing_wrong_or_ambiguous_artifact_is_an_issue(self):
        wrong_version = dict(self.artifact, path='microprofile-metrics-api-tck-5.1.1.jar')
        for inventory, artifacts in (
            (dict(self.inventory, coordinate='different:artifact:5.1.2'), [self.artifact]),
            (dict(self.inventory, sha256=None), [self.artifact]),
            (self.inventory, []),
            (self.inventory, [wrong_version]),
            (self.inventory, [self.artifact, wrong_version]),
            (self.inventory, [dict(self.artifact, sha256='0' * 64)]),
        ):
            with self.subTest(inventory=inventory, artifacts=artifacts):
                _, issues = metrics_api_evidence(self.suite, inventory, artifacts, self.cases)
                self.assertEqual([issue['kind'] for issue in issues], ['ARTIFACT_MISMATCH'])


class RunSummaryTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.run_dir = Path(directory) / 'run'
        self.run_dir.mkdir()
        self.step_summary = Path(directory) / 'step-summary.md'
        self.step_summary.write_text('Previous step\n', encoding='utf-8')
        self.enterContext(patch.dict('os.environ', GITHUB_STEP_SUMMARY=str(self.step_summary)))
        self.suite = dict(id='smoke')
        self.reports = self.run_dir / 'smoke' / 'surefire'
        self.reports.mkdir(parents=True)
        self.xml = self.reports / 'TEST-Smoke.xml'

    def result(self, report):
        self.xml.write_text(report, encoding='utf-8')
        cases, issues = parse_reports(self.reports)
        counts = {status: sum(case['status'] == status for case in cases)
                  for status in ('passed', 'failed', 'skipped')}
        # Model a Maven success and verify that the gate still checks the evidence.
        return dict(id='smoke', status='PASSED_DIAGNOSTIC', exitCode=0,
                    counts=counts, cases=cases, issues=issues)

    def test_pass_publishes_summary(self):
        row = self.result('<testsuite tests="1"><testcase classname="Smoke" name="deploy"/></testsuite>')
        self.assertEqual(write_run_summary(self.run_dir, [self.suite], [row]), 0)
        local = (self.run_dir / 'SUMMARY.md').read_text(encoding='utf-8')
        self.assertIn('Selected suite gate: PASS', local)
        self.assertIn('| smoke | PASSED_DIAGNOSTIC | — | 1 | 1 | 0 | 0 |', local)
        self.assertEqual(self.step_summary.read_text(encoding='utf-8'), 'Previous step\n\n' + local)

    def test_failed_and_empty_reports_block_and_retain_xml(self):
        reports = (
            '<testsuite tests="1" errors="1"><testcase classname="Smoke" name="deploy">'
            '<error message="induced deployment failure"/></testcase></testsuite>',
            '<testsuite tests="0"/>',
        )
        for report in reports:
            with self.subTest(report=report):
                row = self.result(report)
                self.assertEqual(write_run_summary(self.run_dir, [self.suite], [row]), 1)
                self.assertEqual(self.xml.read_text(encoding='utf-8'), report)
                evidence = json.loads((self.run_dir / 'summary.json').read_text(encoding='utf-8'))
                self.assertEqual(evidence, [row])
        self.assertIn('Selected suite gate: BLOCKED', self.step_summary.read_text(encoding='utf-8'))

    def test_empty_missing_and_duplicate_suite_results_block(self):
        row = self.result('<testsuite><testcase classname="Smoke" name="deploy"/></testsuite>')
        for required, results, summary_line in (
            ([], [], 'No suites were selected.'),
            ([self.suite], [], 'Missing suite results: smoke'),
            ([self.suite], [row, row], 'Unexpected or duplicate suite results: smoke'),
        ):
            with self.subTest(summary_line=summary_line):
                self.assertEqual(write_run_summary(self.run_dir, required, results), 1)
                self.assertIn(summary_line, (self.run_dir / 'SUMMARY.md').read_text(encoding='utf-8'))

    def test_runner_error_keeps_parsed_cases_and_traceback(self):
        row = self.result('<testsuite><testcase classname="Smoke" name="deploy"/></testsuite>')
        try:
            raise ValueError('fixture reconciliation failed')
        except ValueError as error:
            result = record_suite_error(self.run_dir, self.suite, row, error)
        self.assertEqual(write_run_summary(self.run_dir, [self.suite], [result]), 1)
        self.assertEqual(result['status'], 'FAILED')
        self.assertEqual(result['cases'][0]['name'], 'deploy')
        log = self.run_dir / 'smoke' / 'runner-error.log'
        self.assertIn('ValueError: fixture reconciliation failed', log.read_text(encoding='utf-8'))
        self.assertEqual(result['rawFiles'][0]['sha256'], hashlib.sha256(log.read_bytes()).hexdigest())
        self.assertTrue(self.xml.is_file())


if __name__ == '__main__':
    unittest.main()

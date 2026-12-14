"""Regression checks for evidence classification, independent of any runtime implementation."""
import contextlib
import hashlib
import io
import json
import tempfile
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import record_baseline
import run_tcks


class ReportingTests(unittest.TestCase):
    def test_timeout_remains_explicit_and_stops_its_process_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            process=Mock(pid=12345,wait=Mock(side_effect=[subprocess.TimeoutExpired('mvn',1),0,0]))
            with patch.object(run_tcks,'ROOT',Path(directory)), \
                    patch.object(run_tcks.subprocess,'Popen',return_value=process), \
                    patch.object(run_tcks.subprocess,'run') as stop, \
                    patch.object(run_tcks.os,'killpg',create=True) as kill, contextlib.redirect_stdout(io.StringIO()):
                result=run_tcks.execute({'id':'timeout'},Path(directory),1,18080)
            self.assertEqual('TIMED_OUT',result['status'])
            self.assertEqual(124,result['exitCode'])
            self.assertIsNone(result['mavenExitCode'])
            self.assertEqual('maven.log', result['rawFiles'][0]['path'])
            if run_tcks.os.name=='nt': self.assertEqual(['taskkill','/PID','12345','/T','/F'],stop.call_args.args[0])
            else: self.assertEqual(2,kill.call_count)

    def classify(self, xml, code=0, *, suite=None, inventory=None, jars=()):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            suite = suite or {'id': 'example'}
            folder = run / suite['id']

            def start(*args, **kwargs):
                reports = folder / 'surefire'
                reports.mkdir()
                for name, contents in xml.items():
                    (reports/name).parent.mkdir(parents=True, exist_ok=True)
                    (reports/name).write_text(contents)
                if jars:
                    classpath = []
                    for filename, contents in jars:
                        jar = run / filename
                        jar.write_bytes(contents)
                        classpath.append(str(jar))
                    (folder / 'classpath.txt').write_text(run_tcks.os.pathsep.join(classpath))
                return Mock(wait=Mock(return_value=code))

            with patch.object(run_tcks, 'ROOT', run), \
                    patch.object(run_tcks.subprocess, 'Popen', side_effect=start), contextlib.redirect_stdout(io.StringIO()):
                result = run_tcks.execute(suite, run, 10, 18080, inventory=inventory)
            self.assertEqual(result, json.loads((folder/'result.json').read_text()))
            expected_files = {'maven.log', *(f'surefire/{name}' for name in xml)}
            self.assertEqual(expected_files, {entry['path'] for entry in result['rawFiles']})
            for entry in result['rawFiles']:
                self.assertEqual(hashlib.sha256((folder/entry['path']).read_bytes()).hexdigest(), entry['sha256'])
            return result

    def test_fault_tolerance_requires_the_pinned_upstream_jar(self):
        suite = dict(id='fault-tolerance', group='org.eclipse.microprofile.fault-tolerance',
                     artifact='microprofile-fault-tolerance-tck', version='4.1.2')
        filename = 'microprofile-fault-tolerance-tck-4.1.2.jar'
        other_version = 'microprofile-fault-tolerance-tck-4.1.1.jar'
        contents = b'synthetic TCK artifact'
        digest = hashlib.sha256(contents).hexdigest()
        inventory = dict(coordinate='org.eclipse.microprofile.fault-tolerance:microprofile-fault-tolerance-tck:4.1.2',
                         sha256=digest)
        reports = {'TEST-example.xml': '<testsuite><testcase classname="A" name="test"/></testsuite>'}
        valid = ((filename, contents),)
        result = self.classify(reports, suite=suite, inventory=inventory, jars=valid)
        self.assertEqual('PASSED_DIAGNOSTIC', result['status'])
        self.assertEqual(inventory['coordinate'], result['faultToleranceInput']['coordinate'])
        self.assertEqual(digest, result['faultToleranceInput']['artifacts'][0]['sha256'])

        failures = [
            ('missing classpath', inventory, ()),
            ('wrong version', inventory, ((other_version, contents),)),
            ('wrong bytes', inventory, ((filename, b'different bytes'),)),
            ('multiple versions', inventory, valid + ((other_version, contents),)),
            ('missing inventory', None, valid),
            ('wrong inventory coordinate', dict(inventory, coordinate=inventory['coordinate'] + ':tests'), valid),
        ]
        for label, upstream, jars in failures:
            with self.subTest(label=label):
                result = self.classify(reports, suite=suite, inventory=upstream, jars=jars)
                self.assertEqual('FAILED', result['status'])
                self.assertEqual(1, result['exitCode'])
                self.assertEqual(0, result['mavenExitCode'])
                self.assertEqual('ARTIFACT_MISMATCH', result['issues'][0]['kind'])
                self.assertEqual('passed', result['cases'][0]['status'])

    def test_missing_reports_are_blocked_even_with_zero_exit(self):
        result = self.classify({})
        self.assertEqual('BLOCKED_NO_RESULTS', result['status'])
        self.assertEqual(1, result['exitCode'])
        self.assertEqual(0, result['mavenExitCode'])

    def test_zero_tests_are_blocked_even_with_a_report(self):
        result = self.classify({'TEST-empty.xml': '<testsuite tests="0"/>'})
        self.assertEqual('BLOCKED_NO_RESULTS', result['status'])
        self.assertEqual(1, result['exitCode'])
        self.assertEqual([], result['cases'])

    def test_parse_failure_cannot_be_hidden_by_a_passing_report(self):
        result = self.classify({'TEST-good.xml': '<testsuite><testcase name="ok"/></testsuite>', 'TEST-bad.xml': '<broken'})
        self.assertEqual('FAILED', result['status'])
        self.assertEqual('REPORT_PARSE', result['issues'][0]['kind'])

    def test_inconsistent_report_totals_preserve_records_and_flag_the_report(self):
        result = self.classify({'TEST-a.xml': '<testsuite tests="1"><testcase/><testcase/></testsuite>'})
        self.assertEqual('FAILED', result['status'])
        self.assertEqual(2, len(result['cases']))
        self.assertEqual('REPORT_COUNT_MISMATCH', result['issues'][0]['kind'])

    def test_skipped_tests_are_incomplete(self):
        xml = '<testsuite><testcase classname="A" name="test"><skipped message="setup skipped"/></testcase></testsuite>'
        result = self.classify({'TEST-a.xml': xml})
        self.assertEqual('INCOMPLETE_SKIPS', result['status'])
        self.assertEqual(1, result['exitCode'])
        self.assertEqual('skipped', result['cases'][0]['status'])
        self.assertEqual({'kind': 'TEST_SKIPPED', 'message': 'setup skipped', 'test': 'A#test',
                          'report': 'TEST-a.xml'}, result['issues'][0])

    def test_failure_keeps_cause_and_signature_even_with_zero_exit(self):
        result = self.classify({'TEST-a.xml': '<testsuite><testcase classname="A" name="test"><failure type="Error">wrapper\nCaused by: Missing provider</failure></testcase></testsuite>'})
        self.assertEqual('FAILED', result['status'])
        self.assertEqual(1, result['exitCode'])
        self.assertEqual(0, result['mavenExitCode'])
        self.assertEqual('Caused by: Missing provider', result['cases'][0]['message'])
        self.assertTrue(result['cases'][0]['issue'].startswith('TCK-'))

    def test_nonzero_exit_overrides_passing_cases(self):
        self.assertEqual('FAILED', self.classify({'TEST-a.xml': '<testsuite><testcase/></testsuite>'}, code=1)['status'])

    def test_pass_is_explicitly_diagnostic(self):
        self.assertEqual('PASSED_DIAGNOSTIC', self.classify({'TEST-a.xml': '<testsuite><testcase/></testsuite>'})['status'])

    def test_testng_duplicate_reports_are_not_counted_twice(self):
        xml = '<testsuite><testcase classname="A" name="test"/></testsuite>'
        result = self.classify({'TEST-a.xml': xml, 'junitreports/TEST-a.xml': xml})
        self.assertEqual(1, result['counts']['passed'])
        self.assertEqual('PASSED_DIAGNOSTIC', result['status'])
        self.assertEqual(0, result['exitCode'])

    def test_duplicate_top_level_reports_fail_without_inflating_counts(self):
        xml = '<testsuite tests="1"><testcase classname="A" name="test"/></testsuite>'
        result = self.classify({'TEST-a.xml': xml, 'TEST-copy.xml': xml})
        self.assertEqual('FAILED', result['status'])
        self.assertEqual(1, result['exitCode'])
        self.assertEqual(1, result['counts']['passed'])
        self.assertEqual('DUPLICATE_REPORT', result['issues'][0]['kind'])
        self.assertEqual('TEST-copy.xml', result['issues'][0]['report'])
        self.assertIn('TEST-a.xml', result['issues'][0]['message'])

    def test_repeated_invocations_within_one_report_are_retained(self):
        case = '<testcase classname="A" name="test"/>'
        result = self.classify({'TEST-a.xml': '<testsuite tests="2">' + case * 2 + '</testsuite>'})
        self.assertEqual('PASSED_DIAGNOSTIC', result['status'])
        self.assertEqual(2, result['counts']['passed'])


class BaselineTests(unittest.TestCase):
    def test_refresh_keeps_suite_scoped_findings_and_prior_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = root / 'reports'
            previous = reports / 'october'
            previous.mkdir(parents=True)
            (previous / 'README.md').write_text('# October baseline\n')
            prior_occurrence = dict(suite='core-profile', run='october-run', test='A#test', report='old.xml')
            prior_findings = json.dumps([dict(id='TCK-example', occurrences=[prior_occurrence])])
            (previous / 'findings.json').write_text(prior_findings)
            suites = [{'id': 'core-profile'}, {'id': 'cdi-lite'}]
            (root / 'matrix.json').write_text(json.dumps(dict(suites=suites)))
            (reports / 'inventory.json').write_text(json.dumps([dict(suite, candidateClasses=[]) for suite in suites]))
            selection = dict(expected=2, reported=1, missing=['A#missing'], unexpected=[])
            case = dict(classname='A', name='test', status='failed', report='TEST-A.xml', issue='TCK-example')
            failure = dict(id='TCK-example', kind='TEST_OR_DEPLOYMENT_FAILURE', message='fixture error',
                           test='A#test', report='TEST-A.xml')
            exclusion = dict(selectedMethods=['A#test'], excludedMethods=['B#excluded'], exclusionSource='challenge #485')
            run = root / 'target/runs/candidate'
            for suite in suites:
                name = suite['id']
                folder = run / name
                folder.mkdir(parents=True)
                row = dict(id=name, status='FAILED', exitCode=1, elapsedSeconds=1,
                           counts=dict(passed=0, failed=1, skipped=0), command=[], cases=[case], issues=[failure])
                if name == 'core-profile':
                    row['selection'] = selection
                    row['issues'] = [failure, dict(kind='TEST_SELECTION_MISMATCH', message='missing invocation'),
                                     dict(kind='ARTIFACT_MISMATCH', message='unexpected artifact')]
                else:
                    (folder / 'selection.json').write_text(json.dumps(exclusion))
                (folder / 'result.json').write_text(json.dumps(row))
            environment = dict(gitHead='candidate-commit', java='fixture JDK', maven='fixture Maven')
            (run / 'environment.json').write_text(json.dumps(environment))

            with patch.object(record_baseline, 'ROOT', root), contextlib.redirect_stdout(io.StringIO()):
                record_baseline.main(['--run', 'candidate', '--previous', 'reports/october', '--output', 'reports/refresh'])

            output = reports / 'refresh'
            summaries = json.loads((output / 'summary.json').read_text())
            self.assertEqual(selection, summaries[0]['selectionEvidence'])
            self.assertEqual(['B#excluded'], summaries[1]['cdiSelection']['excludedMethods'])
            findings = json.loads((output / 'findings.json').read_text())
            self.assertEqual(4, len(findings))
            by_suite = {f['suite']: f for f in findings if f['id'] == 'TCK-example'}
            self.assertEqual([prior_occurrence], by_suite['core-profile']['previousOccurrences'])
            self.assertEqual([], by_suite['cdi-lite']['previousOccurrences'])
            self.assertEqual('candidate', by_suite['core-profile']['occurrences'][0]['run'])
            for finding in findings:
                if finding['id'] != 'TCK-example':
                    self.assertEqual('result.json', finding['occurrences'][0]['report'])
            provenance = json.loads((output / 'provenance.json').read_text())
            manifest = run / 'cdi-lite/selection.json'
            self.assertIn(dict(path=manifest.relative_to(root).as_posix(),
                               sha256=hashlib.sha256(manifest.read_bytes()).hexdigest()), provenance[1]['rawFiles'])
            self.assertEqual({'candidate': environment}, json.loads((output / 'environments.json').read_text()))
            self.assertIn('../october/README.md', (output / 'README.md').read_text())
            self.assertEqual(prior_findings, (previous / 'findings.json').read_text())


if __name__ == '__main__':
    unittest.main()

"""Regressions for explicit bridge selection, independent of local Maven caches."""
import json
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from maven import CDI_SUITES, ROOT
from prepare_jpms import output_folder, runtime_inputs, verify_bridge
from run_tcks import check_launch_graph, select_suites, suite_maven_options


class BridgeBoundary(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((ROOT / 'matrix.json').read_text())['suites']

    def test_plain_and_full_selection(self):
        plain = select_suites(self.rows, None, False)
        full = select_suites(self.rows, None, True)
        self.assertEqual([s['id'] for s in self.rows], [s['id'] for s in full])
        self.assertEqual({s['id'] for s in full} - {s['id'] for s in plain},
                         {'cdi-lite', 'cdi-lang-model', 'core-profile', 'jakarta-inject'})
        for row in plain:
            self.assertNotIn('-Dtck.withCdi=true', suite_maven_options(row, None))
        for row in full:
            if row['id'] not in CDI_SUITES:
                self.assertIn('-Dtck.withCdi=true', suite_maven_options(row, None))

    def test_bridge_is_direct_only_for_addon_wrappers(self):
        found = set()
        for name in ['harness'] + [s['id'] for s in self.rows]:
            tree = ET.parse(ROOT / name / 'pom.xml')
            for dep in tree.findall('{*}dependencies/{*}dependency'):
                if (dep.findtext('{*}groupId'), dep.findtext('{*}artifactId')) == ('com.guicedee', 'cdi'):
                    found.add(name)
        self.assertEqual(found, CDI_SUITES)
        self.assertEqual(len(select_suites(self.rows, ['cdi-lite'], False)), 1)

    def test_component_runs_do_not_overwrite_plain_graphs(self):
        for suite in ('config', 'health', 'jakarta-rest'):
            self.assertNotEqual(output_folder(suite, True), output_folder(suite, False))

    @patch('prepare_jpms.subprocess.check_output')
    def test_service_binding_cannot_silently_enable_cdi(self, listing):
        listing.return_value = 'com.guicedee.cdi@2.8.0-SNAPSHOT file:///test.jar'
        with self.assertRaises(ValueError):
            verify_bridge('provided', 'config', False)
        verify_bridge('provided', 'config', True)
        listing.return_value = 'java.base@25'
        with self.assertRaises(ValueError):
            verify_bridge('provided', 'cdi-lite', False)

    @patch('prepare_jpms.subprocess.check_output')
    def test_consumption_checks_both_modes(self, listing):
        from unittest.mock import Mock
        args = Mock()
        args.read_text.return_value = '--module-path\n"jars"\n--add-modules\nexample'
        listing.return_value = 'com.guicedee.cdi@2.7 file:///bridge.jar'
        with self.assertRaises(ValueError):
            check_launch_graph(args, select_suites(self.rows, ['health'], False))
        listing.return_value = 'java.base@25'
        for name, flag in [('config', True), ('jakarta-inject', False)]:
            with self.assertRaises(ValueError):
                check_launch_graph(args, select_suites(self.rows, [name], flag))

    @patch('prepare_jpms.subprocess.check_output')
    def test_unresolved_bridge_is_rejected(self, command):
        from unittest.mock import Mock
        args = Mock()
        args.read_text.return_value = '--module-path\n"jars"\n--add-modules\ncom.guicedee.cdi'
        command.side_effect = ['com.guicedee.cdi@2.7 file:///bridge.jar', 'root example file:///other.jar']
        with self.assertRaisesRegex(ValueError, 'resolution'):
            check_launch_graph(args, select_suites(self.rows, ['config'], True))

    def test_runtime_roots(self):
        for suite in ('config', 'health', 'jakarta-rest', *CDI_SUITES):
            for opt_in in (False, True):
                artifacts, roots = runtime_inputs(suite, opt_in)
                self.assertIn('com.guicedee.guicedinjection', roots)
                self.assertEqual('cdi' in artifacts, opt_in or suite in CDI_SUITES)
                self.assertEqual('com.guicedee.cdi' in roots, 'cdi' in artifacts)

import json
import re
import unittest
from pathlib import Path

import prepare_jpms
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



class RestClientLaneTest(unittest.TestCase):
    def test_the_deployment_reads_the_fixture_settings_and_resolves_resources_with_a_leading_slash(self):
        arguments = prepare_jpms.deployment_arguments('rest-client', 'com.guicedee.rest.client')
        forwarded = next(argument for argument in arguments if argument.startswith('-Dtck.deployment.properties='))
        for name in (*prepare_jpms.REST_CLIENT_PROPERTIES, 'tck.deployment.leading.slash'):
            self.assertIn(name, forwarded.split('=', 1)[1].split(','))
        self.assertIn('-Dtck.deployment.leading.slash=true', arguments)

    def test_the_other_lanes_keep_the_standard_resource_lookup(self):
        for suite in ('jakarta-rest', 'core-profile', 'config'):
            self.assertNotIn('-Dtck.deployment.leading.slash=true', prepare_jpms.deployment_arguments(suite, 'x'))

    def test_the_resteasy_client_and_the_servlet_six_api_are_left_off_the_lane(self):
        for part in ('org/jboss/resteasy/', 'jakarta/servlet/jakarta.servlet-api/'):
            self.assertTrue(any(part in excluded or excluded in part for excluded in prepare_jpms.REST_CLIENT_EXCLUDED
                                + prepare_jpms.REST_CLIENT_NOT_FIXTURE), part)

    def test_the_lane_runs_with_the_reactive_streams_api_resolved(self):
        self.assertIn('org.reactivestreams', prepare_jpms.runtime_inputs('rest-client', False)[1])

    def test_the_api_comes_from_the_wrapper_and_never_from_the_upstream_jar(self):
        wrapper = 'repo/com/guicedee/services/microprofile-rest-client-api/2.9.0-SNAPSHOT/microprofile-rest-client-api-2.9.0-SNAPSHOT.jar'
        upstream = 'repo/org/eclipse/microprofile/rest/client/microprofile-rest-client-api/4.0/microprofile-rest-client-api-4.0.jar'
        prepare_jpms.verify_rest_client_api(['repo/com/guicedee/rest-client/x.jar', wrapper])
        with self.assertRaisesRegex(ValueError, 'upstream'):
            prepare_jpms.verify_rest_client_api([wrapper, upstream])
        with self.assertRaisesRegex(ValueError, 'upstream'):
            prepare_jpms.verify_rest_client_api([upstream], runtime=False)
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            prepare_jpms.verify_rest_client_api(['repo/com/guicedee/rest-client/x.jar'])
        prepare_jpms.verify_rest_client_api(['repo/com/guicedee/services/some-other.jar'], runtime=False)

    def test_the_lane_adds_the_reactive_streams_wrapper_the_graph_no_longer_carries(self):
        import hashlib, tempfile
        with tempfile.TemporaryDirectory() as folder:
            repository = Path(folder)
            directory = repository / 'com/guicedee/services/reactive-streams/2.9.0-SNAPSHOT'
            directory.mkdir(parents=True)
            (directory / 'reactive-streams-2.9.0-SNAPSHOT.jar').write_bytes(b'jar')
            (directory / 'reactive-streams-2.9.0-SNAPSHOT-sources.jar').write_bytes(b'sources')
            added = prepare_jpms.rest_client_additions([dict(path='x/com/guicedee/client/c.jar', sha256='')], repository)
            self.assertEqual(1, len(added))
            self.assertTrue(added[0]['path'].endswith('reactive-streams-2.9.0-SNAPSHOT.jar'))
            self.assertEqual(hashlib.sha256(b'jar').hexdigest(), added[0]['sha256'])
            # A graph that already carries it gets nothing added.
            self.assertEqual([], prepare_jpms.rest_client_additions([dict(path=added[0]['path'], sha256='')], repository))
            with self.assertRaisesRegex(ValueError, 'exactly one'):
                prepare_jpms.rest_client_additions([], repository / 'missing')

    def test_no_fixture_is_started_for_another_suite(self):
        with run_tcks.rest_client_fixtures([dict(id='jakarta-rest')], Path('jvm.args'), Path('unused')):
            pass


class RestClientApplicabilityTest(unittest.TestCase):
    def suite(self):
        return next(row for row in json.loads((ROOT / 'matrix.json').read_text())['suites'] if row['id'] == 'rest-client')

    def test_only_the_session_and_conversation_scope_classes_are_not_applicable(self):
        entries = {entry['class']: entry for entry in self.suite()['applicability']}
        self.assertEqual({'org.eclipse.microprofile.rest.client.tck.cditests.HasSessionScopeTest',
                          'org.eclipse.microprofile.rest.client.tck.cditests.HasConversationScopeTest'}, set(entries))
        for entry in entries.values():
            self.assertEqual('NOT_APPLICABLE', entry['disposition'])
            self.assertEqual((3, 7), (entry['methods'], entry['invocations']))
            self.assertIn('29 Dec 2026', entry['reason'])

    def test_the_class_run_leaves_those_two_out_and_keeps_every_other_class(self):
        import run_classes
        inventory = next(row for row in json.loads((ROOT / 'reports/inventory.json').read_text()) if row['id'] == 'rest-client')
        everything = {candidate['name'] for candidate in inventory['candidateClasses']}
        selected = set(run_classes.selection_candidates(self.suite(), inventory))
        self.assertEqual({entry['class'] for entry in self.suite()['applicability']}, everything - selected)
        self.assertIn('org.eclipse.microprofile.rest.client.tck.sse.ReactiveStreamsPublisherTckTest', selected)
        self.assertEqual(62, len(everything))


class RestClientRecipeTest(unittest.TestCase):
    """The README recipe is what an operator types, so it is checked the way the scripts read it."""

    def commands(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        section = text[text.index('### REST Client lane'):text.index('#### REST Client scope dispositions')]
        block = section[section.index('```sh'):]
        block = block[:block.index('```', 5)]
        joined = re.sub(r'\\\r?\n\s*', ' ', block)
        return [line.split() for line in joined.splitlines() if line.startswith('python scripts/')]

    def lanes(self):
        """Each lane as its prepare command and the run command that follows it."""
        commands = self.commands()
        self.assertEqual(['prepare_jpms.py', 'run_tcks.py', 'prepare_jpms.py', 'run_tcks.py'],
                         [Path(command[1]).name for command in commands])
        return [(commands[0], commands[1]), (commands[2], commands[3])]

    @staticmethod
    def option(command, name):
        return command[command.index(name) + 1].strip('"')

    def test_prepare_and_run_use_different_port_ranges(self):
        for prepare, run in self.lanes():
            fixtures = range(int(self.option(prepare, '--port-base')), int(self.option(prepare, '--port-base')) + 4)
            classes = range(int(self.option(run, '--port-base')), int(self.option(run, '--port-base')) + 62)
            self.assertFalse(set(fixtures) & set(classes), f'the fixture ports {fixtures} meet the class ports {classes}')

    def test_the_cdi_lane_is_documented_with_its_flag_manifest_and_jvm_args(self):
        cdi, plain = self.lanes()
        for command in cdi:
            self.assertIn('--with-cdi', command)
        for command in plain:
            self.assertNotIn('--with-cdi', command)
        self.assertTrue(self.option(cdi[0], '--runtime-manifest').endswith('/core-profile-10-modulepath.json'))
        self.assertTrue(self.option(plain[0], '--runtime-manifest').endswith('/plain-modulepath.json'))
        # the file the run reads is the one the prepare step writes, in the folder the script names for the lane
        for (prepare, run), with_cdi in ((cdi, True), (plain, False)):
            folder = prepare_jpms.output_folder('rest-client', with_cdi)
            self.assertEqual(str(folder.relative_to(ROOT)).replace('\\', '/') + '/jvm.args',
                             self.option(run, '--jvm-args-file'))

    def test_every_option_of_the_recipe_is_one_the_scripts_accept(self):
        sources = {name: (Path(__file__).with_name(name)).read_text(encoding='utf-8')
                   for name in ('prepare_jpms.py', 'run_tcks.py')}
        for prepare, run in self.lanes():
            for command in (prepare, run):
                for argument in command:
                    if argument.startswith('--'):
                        self.assertIn(f"'{argument}'", sources[Path(command[1]).name], f'{argument} of {command[1]}')


if __name__ == '__main__':
    unittest.main()

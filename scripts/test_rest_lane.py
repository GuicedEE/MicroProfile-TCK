import json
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

    def test_the_deployments_jakarta_rest_client_is_left_off_the_controller_module_path(self):
        repository = 'C:/r/'
        shared = [repository + 'com/guicedee/rest/2.9.0-SNAPSHOT/rest-2.9.0-SNAPSHOT.jar',
                  repository + 'org/jboss/resteasy/resteasy-tracing-api/2.0.2.Final/resteasy-tracing-api-2.0.2.Final.jar',
                  repository + 'commons-io/commons-io/2.22.0/commons-io-2.22.0.jar']
        client = [repository + 'org/jboss/resteasy/resteasy-client/6.2.20.Final/resteasy-client-6.2.20.Final.jar',
                  repository + 'org/jboss/resteasy/resteasy-client-api/6.2.20.Final/resteasy-client-api-6.2.20.Final.jar',
                  repository + 'org/jboss/resteasy/resteasy-core-spi/6.2.20.Final/resteasy-core-spi-6.2.20.Final.jar',
                  repository + 'com/guicedee/services/resteasy-core/2.9.0-SNAPSHOT/resteasy-core-2.9.0-SNAPSHOT.jar',
                  repository + 'com/guicedee/services/httpclient/2.9.0-SNAPSHOT/httpclient-2.9.0-SNAPSHOT.jar',
                  repository + 'com/guicedee/services/httpcore/2.9.0-SNAPSHOT/httpcore-2.9.0-SNAPSHOT.jar',
                  repository + 'commons-codec/commons-codec/1.23.0/commons-codec-1.23.0.jar',
                  repository + 'commons-logging/commons-logging/1.4.0/commons-logging-1.4.0.jar']
        self.assertEqual(shared, prepare_jpms.controller_paths([*shared[:1], *client, *shared[1:]]))

    def test_a_resteasy_client_module_on_the_controller_path_is_refused(self):
        for module in ('org.jboss.resteasy.client', 'org.jboss.resteasy.core', 'org.jboss.resteasy.spi'):
            self.assertTrue(prepare_jpms.CONTROLLER_FORBIDDEN.search(f'root {module} file:///x.jar'))
        self.assertFalse(prepare_jpms.CONTROLLER_FORBIDDEN.search('root org.jboss.resteasy.tracing.api file:///x.jar'))


if __name__ == '__main__':
    unittest.main()

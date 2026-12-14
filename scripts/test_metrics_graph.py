import unittest
from prepare_jpms import runtime_inputs


class MetricsGraphTest(unittest.TestCase):
    def test_metrics_does_not_require_cdi(self):
        self.assertEqual(runtime_inputs('metrics-api'), (['inject', 'metrics'],
                         ['com.guicedee.guicedinjection', 'com.guicedee.metrics']))
        self.assertEqual(runtime_inputs('metrics-api', True), (['inject', 'cdi', 'metrics'],
                         ['com.guicedee.guicedinjection', 'com.guicedee.cdi', 'com.guicedee.metrics']))

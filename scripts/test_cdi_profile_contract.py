"""Check the root POM's CDI opt-in contract without running Maven."""

import unittest
import xml.etree.ElementTree as ET

from maven import ROOT


NS = {"": "http://maven.apache.org/POM/4.1.0"}


def cdi_dependencies(element):
    return [
        dependency
        for dependency in element.findall("dependencies/dependency", NS)
        if dependency.findtext("groupId", namespaces=NS) == "com.guicedee"
        and dependency.findtext("artifactId", namespaces=NS) == "cdi"
    ]


class CdiProfileContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pom = ET.parse(ROOT / "pom.xml").getroot()

    def test_cdi_profile_requires_opt_in(self):
        profiles = [
            profile
            for profile in self.pom.findall("profiles/profile", NS)
            if profile.findtext("id", namespaces=NS) == "guiced-cdi"
        ]
        self.assertEqual(len(profiles), 1, "Expected one guiced-cdi profile")
        profile = profiles[0]
        self.assertEqual(
            profile.findtext("activation/property/name", namespaces=NS),
            "tck.withCdi",
        )
        self.assertEqual(
            profile.findtext("activation/property/value", namespaces=NS),
            "true",
        )
        active_by_default = profile.findtext(
            "activation/activeByDefault", default="false", namespaces=NS
        )
        self.assertEqual(active_by_default.strip().lower(), "false")

        dependencies = cdi_dependencies(profile)
        self.assertEqual(len(dependencies), 1, "Expected one com.guicedee:cdi dependency")
        dependency = dependencies[0]
        self.assertEqual(dependency.findtext("scope", namespaces=NS), "test")
        self.assertEqual(
            dependency.findtext("version", namespaces=NS), "${guiced.version}"
        )

    def test_root_has_no_unconditional_cdi_dependency(self):
        self.assertEqual(
            cdi_dependencies(self.pom), [], "com.guicedee:cdi must require opt-in"
        )

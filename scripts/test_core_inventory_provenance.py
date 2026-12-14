"""Offline regressions for inventory of the pinned Core Profile distribution."""
import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import inventory
import prepare_core


class CoreInventoryProvenanceTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(inventory, 'ROOT', root))
        self.enterContext(patch.object(prepare_core, 'ROOT', root))
        directory = root / 'target/core-profile'
        artifacts = directory / prepare_core.CORE_ARTIFACTS
        artifacts.mkdir(parents=True)
        self.distribution = directory / 'distribution.zip'
        artifact = 'core-profile-tck-impl'
        version = prepare_core.CORE_VERSION
        self.jar = artifacts / f'{artifact}-{version}.jar'
        jar_bytes = BytesIO()
        with zipfile.ZipFile(jar_bytes, 'w') as jar:
            jar.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\n')
        self.jar.write_bytes(jar_bytes.getvalue())
        self.signature = artifacts / 'common-annotations.sig'
        self.signature.write_bytes(b'#Signature file\r\nCLSS example.Annotation\r\n')
        with zipfile.ZipFile(self.distribution, 'w') as archive:
            for path in (self.jar, self.signature):
                archive.write(path, path.relative_to(directory).as_posix())
        digest = hashlib.sha256(self.distribution.read_bytes()).hexdigest()
        self.enterContext(patch.object(prepare_core, 'SHA256', digest))
        self.core_row = dict(id='core-profile', group='jakarta.ee.tck.coreprofile', artifact=artifact,
                             version=version, distribution=prepare_core.URL)
        self.signature_row = dict(id='annotations-signature', signature=self.signature.relative_to(root).as_posix())

    def test_inventories_members_of_the_pinned_distribution(self):
        core = inventory.inventory(self.core_row)
        self.assertEqual(core['url'], prepare_core.URL)
        self.assertEqual(core['sha256'], hashlib.sha256(self.jar.read_bytes()).hexdigest())
        signature = inventory.inventory(self.signature_row)
        self.assertEqual(signature['sha256'], hashlib.sha256(self.signature.read_bytes()).hexdigest())
        self.assertEqual(signature['signatureClasses'], 1)

    def test_rejects_changed_extracted_jar(self):
        with zipfile.ZipFile(self.jar, 'a') as jar:
            jar.writestr('extra.txt', 'changed')
        with self.assertRaisesRegex(ValueError, 'Extracted Core Profile artifact differs'):
            inventory.inventory(self.core_row)

    def test_rejects_changed_extracted_signature(self):
        self.signature.write_bytes(b'CLSS example.Different\n')
        with self.assertRaisesRegex(ValueError, 'Extracted Core Profile artifact differs'):
            inventory.inventory(self.signature_row)

    def test_rejects_changed_distribution_with_intact_extracted_files(self):
        with zipfile.ZipFile(self.distribution, 'a') as archive:
            archive.writestr('extra.txt', 'changed')
        for row in (self.core_row, self.signature_row):
            with self.subTest(suite=row['id']):
                with self.assertRaisesRegex(ValueError, 'distribution SHA-256 mismatch'):
                    inventory.inventory(row)

    def test_rejects_drift_in_the_matrix_origin_or_version(self):
        for changes in (dict(distribution='https://example.invalid/core.zip'), dict(version='10.0.2')):
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(ValueError, 'coordinate differs from the pinned distribution'):
                    inventory.inventory(dict(self.core_row, **changes))


if __name__ == '__main__':
    unittest.main()

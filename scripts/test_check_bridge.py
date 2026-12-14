import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_bridge


class LaunchEvidenceTest(unittest.TestCase):
    def test_records_runtime_and_effective_arguments_with_an_empty_classpath(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / 'target' / 'jpms-config'
            folder.mkdir(parents=True)
            artifact = folder / 'runtime fixture.jar'
            artifact.write_bytes(b'runtime fixture')
            (folder / 'jvm.args').write_text(
                f'--module-path\n"{artifact.as_posix()}"\n--add-modules\nexample.runtime\n',
                encoding='utf-8',
            )
            source = root / 'scripts' / 'bridge-smoke' / 'BridgeSmoke.java'
            source.parent.mkdir(parents=True)
            source.write_bytes(b'class BridgeSmoke {}')

            def run(command, **options):
                if command[0] == 'java':
                    argfile = Path(command[1][1:])
                    lines = argfile.read_text(encoding='utf-8').splitlines()
                    classpath = Path(lines[lines.index('--class-path') + 1].strip('"'))
                    self.assertTrue(classpath.is_dir())
                    self.assertEqual(list(classpath.iterdir()), [])
                    self.assertIn('-Dsmoke.allowApiOnly=true', lines)
                    options['stdout'].write('BridgeSmoke OK plain\n')

            with patch.object(check_bridge, 'ROOT', root), patch.object(check_bridge.subprocess, 'run', side_effect=run) as process:
                check_bridge.launch('config', 'plain', published=True)

            evidence = json.loads((folder / 'boot-inputs.json').read_text(encoding='utf-8'))
            compiler, launcher = [call.args[0] for call in process.call_args_list]
            self.assertEqual(evidence['compiler'], compiler)
            self.assertEqual(evidence['launcher'], launcher)
            self.assertEqual(evidence['argumentFileLines'][-2], '--class-path')
            self.assertEqual(evidence['runtimeArtifacts'], [dict(
                path=artifact.as_posix(), sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
            )])
            self.assertEqual(evidence['probeSources'], [dict(
                path=source.as_posix(), sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            )])

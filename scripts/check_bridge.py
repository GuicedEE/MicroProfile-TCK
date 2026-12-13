"""Run the same named Guice application against each complete generated graph."""
import os
from pathlib import Path
import subprocess
import tempfile

from maven import ROOT


def launch(graph, mode):
    folder = ROOT / 'target' / ('jpms-' + graph)
    args = (folder / 'jvm.args').read_text(encoding='utf-8').splitlines()
    i = args.index('--module-path') + 1
    path = args[i].strip('"')
    sources = sorted((ROOT / 'scripts/bridge-smoke').glob('*.java'))
    with tempfile.TemporaryDirectory() as output:
        subprocess.run(['javac', '-proc:none', '--module-path', path, '-d', output, *sources],
                       check=True, timeout=60)
        args[i] = '"' + path + os.pathsep + Path(output).as_posix() + '"'
        launch_file = Path(output) / 'launch.args'
        launch_file.write_text('\n'.join(args) + '\n', encoding='utf-8')
        with (folder / 'boot.log').open('w') as log:
            subprocess.run(['java', '@' + str(launch_file), '-m', 'guiced.tck.smoke/smoke.BridgeSmoke', mode],
                           stdout=log, stderr=subprocess.STDOUT, check=True, timeout=90)
        evidence = (folder / 'boot.log').read_text(encoding='utf-8', errors='replace')
        if '[ERROR]' in evidence or f'BridgeSmoke OK {mode}' not in evidence:
            raise RuntimeError(f'Incomplete or failed startup in {folder / "boot.log"}')
        print(graph, mode, 'OK')


if __name__ == '__main__':
    launch('inject', 'plain')
    for name in ('config', 'health', 'rest-smoke'):
        launch(name, 'plain')
        launch(name + '-with-cdi', 'cdi')
    launch('cdi', 'cdi')

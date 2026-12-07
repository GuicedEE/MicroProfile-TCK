"""Build a separate diagnostic copy of Core Profile 10 with the upstream StackWalker correction."""
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from zipfile import ZipFile

from maven import MAVEN, ROOT
from prepare_core import SHA256


VERSION = '10.0.1'
GROUP = 'jakarta.ee.tck.coreprofile'
OFFICIAL_ARTIFACT = 'core-profile-tck-impl'
DIAGNOSTIC_ARTIFACT = 'core-profile-tck-impl-stackwalker-diagnostic'
UPSTREAM_FIX = 'https://github.com/jakartaee/platform-tck/commit/9597841d73e5ad16569161a9ae5951fb0665e707'
HELPER = 'ee/jakarta/tck/core/common/Utils'


def prepare(folder, official_sha256):
    distribution = ROOT / 'target/core-profile/distribution.zip'
    archive = distribution.read_bytes()
    if hashlib.sha256(archive).hexdigest() != SHA256:
        raise ValueError('Core Profile distribution SHA-256 mismatch')

    folder.mkdir()
    prefix = f'core-profile-tck-{VERSION}/artifacts/{OFFICIAL_ARTIFACT}-{VERSION}'
    with ZipFile(BytesIO(archive)) as release:
        binary = release.read(prefix + '.jar')
        sources = release.read(prefix + '-sources.jar')
    if hashlib.sha256(binary).hexdigest() != official_sha256:
        raise ValueError('Core Profile integration artifact SHA-256 mismatch')

    source_files = []
    helper_source = HELPER + '.java'
    with ZipFile(BytesIO(sources)) as upstream_sources:
        for name in sorted(upstream_sources.namelist()):
            if not name.startswith('ee/jakarta/tck/core/') or not name.endswith('.java'):
                continue
            source = upstream_sources.read(name).decode('utf-8')
            if 'Apache Software License 2.0' not in source:
                raise ValueError(f'Missing Apache license header on {name}')
            if name == helper_source:
                call = 'StackWalker.getInstance()'
                if source.count(call) != 1:
                    raise ValueError('Core Profile helper does not contain the expected StackWalker call')
                source = source.replace(call, 'StackWalker.getInstance(StackWalker.Option.RETAIN_CLASS_REFERENCE)')
            path = folder / 'sources' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source, encoding='utf-8')
            source_files.append(path)
    if not (folder / 'sources' / helper_source).is_file():
        raise ValueError('The Core Profile source archive is missing the StackWalker helper')

    artifact = folder / f'{DIAGNOSTIC_ARTIFACT}-{VERSION}.jar'
    with (folder / 'prepare.log').open('wb') as log:
        classpath_file = folder / 'compile-classpath.txt'
        subprocess.run([MAVEN, '-B', '-ntp', '-f', str(ROOT / 'core-profile/pom.xml'),
                        'dependency:build-classpath', f'-Dmdep.outputFile={classpath_file}',
                        f'-Dcore.profile.integration.artifact={OFFICIAL_ARTIFACT}'],
                       cwd=ROOT, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=180)
        official_filename = prefix.rsplit('/', 1)[-1] + '.jar'
        classpath = os.pathsep.join(path for path in classpath_file.read_text().strip().split(os.pathsep)
                                    if Path(path).name != official_filename)
        classes = folder / 'classes'
        subprocess.run(['javac', '--release', '11', '-g', '-cp', classpath, '-d', str(classes),
                        *map(str, source_files)],
                       check=True, stdout=log, stderr=subprocess.STDOUT, timeout=60)
        license_file = classes / 'META-INF/LICENSE'
        license_file.parent.mkdir()
        license_file.write_bytes((ROOT / 'LICENSE').read_bytes())
        # ShrinkWrap enumerates package directories when adding nested fixture classes.
        subprocess.run(['jar', '--create', '--file', str(artifact), '--date=1980-01-01T00:00:02Z',
                        '-C', str(classes), '.'],
                       check=True, stdout=log, stderr=subprocess.STDOUT, timeout=60)

        subprocess.run([MAVEN, '-B', '-ntp', '-N', '-f', str(ROOT / 'pom.xml'),
                        'org.apache.maven.plugins:maven-install-plugin:3.2.0:install-file',
                        f'-DgroupId={GROUP}', f'-DartifactId={DIAGNOSTIC_ARTIFACT}', f'-Dversion={VERSION}',
                        '-Dpackaging=jar', f'-Dfile={artifact}', '-DgeneratePom=true'],
                       cwd=ROOT, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=180)

    manifest = dict(mode='stackwalker-diagnostic', coordinate=f'{GROUP}:{DIAGNOSTIC_ARTIFACT}:{VERSION}',
                    filename=artifact.name, sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
                    officialJarSha256=official_sha256, distributionSha256=SHA256,
                    sourcesJarSha256=hashlib.sha256(sources).hexdigest(), correctedSource=helper_source,
                    sourceFiles=len(source_files),
                    upstreamCorrection=UPSTREAM_FIX)
    (folder / 'artifact.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return manifest

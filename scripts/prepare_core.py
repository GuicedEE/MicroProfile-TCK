"""Install official Core Profile distribution artifacts missing from Maven Central."""
import hashlib
import subprocess
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from pathlib import Path

from maven import MAVEN, ROOT

URL = 'https://download.eclipse.org/jakartaee/coreprofile/10.0/jakarta-core-profile-tck-10.0.1.zip'
SHA256 = '0fa5ead035817dc8e408354d9a70053802383d503fe1413abb33491daba263f8'
CORE_VERSION = '10.0.1'
CORE_ARTIFACTS = Path(f'core-profile-tck-{CORE_VERSION}/artifacts')
CDI_SUITE = 'cdi-lite-tck-suite-10.0.1.xml'
CDI_CHALLENGE_485 = 'https://github.com/jakartaee/cdi-tck/issues/485'
CDI_EXCLUDED_CLASS = 'org.jboss.cdi.tck.tests.definition.bean.types.ManagedBeanTypesTest'
INJECT_VERSION = '2.0.2'
INJECT_URL = 'https://download.eclipse.org/jakartaee/dependency-injection/2.0/jakarta.inject-tck-2.0.2-bin.zip'
INJECT_DISTRIBUTION_SHA256 = '23bce4317ca061c3de648566cdf65c74b57e1264d6891f366567955d6b834972'
INJECT_ARTIFACT_SHA256 = '2fccb61e3203628771419bbf25fa8af0e6efcd572083a0867c42b69201f48155'


@contextmanager
def open_core_distribution(path):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != SHA256:
            raise ValueError('Core Profile distribution SHA-256 mismatch')
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            yield archive


def read_core_artifact(path):
    directory = ROOT / 'target/core-profile'
    member = path.relative_to(directory / CORE_ARTIFACTS)
    data = path.read_bytes()
    with open_core_distribution(directory / 'distribution.zip') as archive:
        if data != archive.read((CORE_ARTIFACTS / member).as_posix()):
            raise ValueError(f'Extracted Core Profile artifact differs from the pinned distribution: {member}')
    return data


def prepare_inject_artifact():
    directory = ROOT / 'target/jakarta-inject'
    directory.mkdir(parents=True, exist_ok=True)
    distribution = directory / 'distribution.zip'
    if not distribution.exists():
        with urllib.request.urlopen(INJECT_URL, timeout=60) as response:
            distribution.write_bytes(response.read())
    if hashlib.sha256(distribution.read_bytes()).hexdigest() != INJECT_DISTRIBUTION_SHA256:
        raise ValueError('Jakarta Inject TCK distribution SHA-256 mismatch')
    artifact = directory / f'jakarta.inject-tck-{INJECT_VERSION}.jar'
    with zipfile.ZipFile(distribution) as archive:
        jar = archive.read(f'jakarta.inject-tck-{INJECT_VERSION}/{artifact.name}')
    if hashlib.sha256(jar).hexdigest() != INJECT_ARTIFACT_SHA256:
        raise ValueError('Jakarta Inject TCK JAR SHA-256 mismatch')
    artifact.write_bytes(jar)
    return artifact


def install_artifact(group, name, version, artifact, directory):
    subprocess.run([MAVEN, '-B', '-N', '-f', str(ROOT / 'pom.xml'),
                    'org.apache.maven.plugins:maven-install-plugin:3.2.0:install-file',
                    f'-DgroupId={group}', f'-DartifactId={name}', f'-Dversion={version}',
                    '-Dpackaging=jar', f'-Dfile={artifact}', '-DgeneratePom=true'], cwd=directory, check=True)


def prepare_cdi_suite(source, destination):
    tree = ET.parse(source)
    tests = tree.findall('test')
    if len(tests) != 1 or tests[0].find('classes') is not None:
        raise ValueError('Unsupported official CDI suite structure')
    # CDI TCK 4.0.12+ excludes this class on JDK 21+. This harness runs on JDK 25.
    classes = ET.SubElement(tests[0], 'classes')
    classes.append(ET.Comment(f' {CDI_CHALLENGE_485} '))
    methods = ET.SubElement(ET.SubElement(classes, 'class', name=CDI_EXCLUDED_CLASS), 'methods')
    ET.SubElement(methods, 'exclude', name='.*')
    ET.indent(tree, space='    ')
    tree.write(destination, encoding='utf-8', xml_declaration=True)

def main():
    directory = ROOT/'target/core-profile'; directory.mkdir(parents=True,exist_ok=True)
    archive = directory/'distribution.zip'
    if not archive.exists(): archive.write_bytes(urllib.request.urlopen(URL,timeout=60).read())
    with open_core_distribution(archive) as z:
        for name in z.namelist():
            destination = (directory/name).resolve()
            if not destination.is_relative_to(directory.resolve()): raise ValueError('Unsafe archive entry')
        z.extractall(directory)
    artifacts = directory / CORE_ARTIFACTS
    prepare_cdi_suite(artifacts/CDI_SUITE, directory/CDI_SUITE)
    for name in ['core-profile-tck-impl','cdi-lite-tck-suite','rest-tck-suite','core-tck-jsonp-extension']:
        install_artifact('jakarta.ee.tck.coreprofile', name, CORE_VERSION, artifacts / f'{name}-{CORE_VERSION}.jar', directory)
    install_artifact('jakarta.inject', 'jakarta.inject-tck', INJECT_VERSION, prepare_inject_artifact(), directory)

if __name__=='__main__': main()

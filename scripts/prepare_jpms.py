"""Resolve the selected runtime's module graph, keeping Arquillian on the test classpath."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from maven import MAVEN, ROOT, CDI_SUITES
from prepare_core import INJECT_ARTIFACT_SHA256, prepare_inject_artifact


COMPONENT_MODULES = {'metrics-api': 'com.guicedee.metrics', 'config': 'com.guicedee.microprofile.config', 'health': 'com.guicedee.health', 'openapi': 'com.guicedee.openapi', 'jwt': 'com.guicedee.microprofile.jwt'}
JSON_PROCESSING_VERSION = '1.1.7'
REST_SIGNATURE_MODULES = ('java.base', 'java.rmi', 'java.sql', 'java.naming')
# The REST Client TCK's own fixtures (WireMock, Jetty, the Reactive Streams TCK) are test libraries, not product runtime.
# The deployments need them on their classpath, so the lane resolves them from the suite's test classpath and passes
# every jar the product runtime does not already carry as tck.deployment.classpath. The TCK jar itself is left out:
# each deployment archive packages the test classes it needs.
REST_CLIENT_NOT_FIXTURE = ('org/eclipse/microprofile/rest/client/microprofile-rest-client-tck/', 'com/guicedee/tck/harness/',
                           'jakarta/servlet/jakarta.servlet-api/')
# The Core Profile graph carries no RESTEasy client. The REST Client lane tests the Guiced client, and its Jetty fixtures
# need the Servlet 5 API, which a Servlet 6.1 module on the path would hide, so this lane's runtime keeps the RESTEasy
# client, its wrappers and the Servlet API out should a graph bring them.
REST_CLIENT_EXCLUDED = ('org/jboss/resteasy/', 'com/guicedee/services/resteasy-core/', 'com/guicedee/services/httpclient/',
                        'com/guicedee/services/httpcore/', 'com/guicedee/services/jandex/', 'commons-codec/',
                        'commons-logging/', 'jakarta/servlet/')
# The MicroProfile REST Client API reaches the lane as the Guiced Services wrapper, a named module. The upstream jar is an
# automatic module in the same packages, so a graph that carries both splits them; the lane stops instead of choosing.
REST_CLIENT_API_WRAPPER = 'com/guicedee/services/microprofile-rest-client-api/'
REST_CLIENT_API_UPSTREAM = 'org/eclipse/microprofile/rest/client/microprofile-rest-client-api/'
# The REST Client's Publisher return types need the Reactive Streams API, an optional dependency of com.guicedee:rest-client
# that the Core Profile graph does not carry (it used to arrive with the RESTEasy client). The lane adds the Guiced
# wrapper from the same private repository, so the Server-Sent Events tests run against a resolved module.
REST_CLIENT_ADDITIONS = (('com/guicedee/services/reactive-streams', 'reactive-streams'),)
REST_CLIENT_PROPERTIES = ('wiremock.server.host', 'wiremock.server.port', 'org.eclipse.microprofile.rest.client.ssl.port',
                          'sse.server.port', 'org.eclipse.microprofile.rest.client.tck.unusedURL')


def rest_signature_arguments(paths, folder):
    api = []
    for artifact in ('jakarta.ws.rs-api', 'jakarta.xml.bind-api'):
        matches = [path for path in paths if path.name.startswith(artifact + '-')]
        if len(matches) != 1:
            raise ValueError(f'REST signature testing requires exactly one shipped {artifact} JAR')
        api.extend(matches)
    # The signature test extracts the running JDK into this directory.
    image = folder / 'jdk-image'
    signature_path = os.pathsep.join(path.as_posix() for path in [*api, *(image / module for module in REST_SIGNATURE_MODULES)])
    return [f'"-Djimage.dir={image.as_posix()}"', f'"-Dsignature.sigTestClasspath={signature_path}"']


def artifact_key(path):
    """The repository directory of an artifact without its version, which identifies it across versions."""
    return Path(path).parent.parent.as_posix()


def rest_client_additions(nodes, repository):
    """Manifest entries for the optional jars the lane needs and the graph does not bring, from the runtime repository."""
    additions = []
    for directory, artifact in REST_CLIENT_ADDITIONS:
        if any('/' + directory + '/' in Path(node['path']).as_posix() for node in nodes):
            continue
        jars = [jar for jar in (repository / directory).glob(f'*/{artifact}-*.jar')
                if not jar.name.endswith(('-sources.jar', '-javadoc.jar'))]
        if len(jars) != 1:
            raise ValueError(f'The REST Client lane needs exactly one {artifact} JAR in {repository / directory}, found {len(jars)}')
        with jars[0].open('rb') as jar:
            additions.append(dict(path=jars[0].resolve().as_posix(), sha256=hashlib.file_digest(jar, 'sha256').hexdigest()))
    return additions


def verify_rest_client_api(paths, runtime=True):
    """The REST Client API must come from the wrapper alone: upstream on the module path or the fixture classpath is an error."""
    names = [Path(path).as_posix() for path in paths]
    upstream = [name for name in names if REST_CLIENT_API_UPSTREAM in name]
    if upstream:
        raise ValueError('The upstream microprofile-rest-client-api jar must not join the REST Client lane, which uses the '
                         'com.guicedee.services wrapper: ' + ', '.join(upstream))
    wrapper = [name for name in names if REST_CLIENT_API_WRAPPER in name]
    if runtime and len(wrapper) != 1:
        raise ValueError(f'The REST Client lane needs exactly one microprofile-rest-client-api wrapper JAR, found {len(wrapper)}')


def rest_client_arguments(paths, folder, port_base):
    """Ports and fixture libraries for the REST Client TCK, which runs WireMock, Jetty and Reactive Streams fixtures."""
    classpath_file = folder / 'suite.classpath'
    classpath_file.unlink(missing_ok=True)
    with (folder / 'suite-classpath.log').open('w') as log:
        subprocess.run([MAVEN, '-B', '-ntp', '-f', str(ROOT / 'rest-client/pom.xml'),
                        'org.apache.maven.plugins:maven-dependency-plugin:3.11.0:build-classpath',
                        f'-Dmdep.outputFile={classpath_file}'], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                       check=True, timeout=300)
    verify_rest_client_api(classpath_file.read_text().strip().split(os.pathsep), runtime=False)
    runtime = {artifact_key(path) for path in paths}
    fixtures = [jar.as_posix() for jar in map(Path, classpath_file.read_text().strip().split(os.pathsep))
                if artifact_key(jar) not in runtime and not any(part in jar.as_posix() for part in REST_CLIENT_NOT_FIXTURE)]
    return [
        f'"-Dtck.deployment.classpath={os.pathsep.join(fixtures)}"',
        f'"-Dtck.fixture.classpath.file={classpath_file.as_posix()}"',
        f'"-Dtck.deployment.logs={(folder / "deployment-logs").as_posix()}"',
        '-Dwiremock.server.host=127.0.0.1', f'-Dwiremock.server.port={port_base}',
        f'-Dorg.eclipse.microprofile.rest.client.ssl.port={port_base + 1}', f'-Dsse.server.port={port_base + 2}',
        # A host no route leads to, so a connect timeout elapses instead of a lookup or a refusal failing at once.
        f'-Dorg.eclipse.microprofile.rest.client.tck.unusedURL=http://10.255.255.1:{port_base + 3}/null',
    ]


def deployment_arguments(suite, roots, in_memory_telemetry=False):
    if suite == 'jakarta-inject':
        return ['--add-reads=com.google.guice=jakarta.inject.tck']
    arguments = [f'-Dtck.deployment.modules={roots}']
    properties = []
    if suite in ('core-profile', 'jakarta-rest'):
        arguments.append('-Dtck.deployment.layered=true')
    if in_memory_telemetry:
        arguments.append('-DTELEMETRY_USE_IN_MEMORY=true')
        properties.append('TELEMETRY_USE_IN_MEMORY')
    if suite == 'cdi-lite':
        arguments.append('-Dtck.deployment.support=com.guicedee.tck.porting.GuicedEEBeans')
        properties.append('tck.cdi.parameters')
    if suite == 'openapi':
        # The official deployments keep mp.openapi.* settings and the static document in the WAR root META-INF.
        arguments.append('-Dtck.deployment.war.root.resources=' + ','.join([
            'META-INF/microprofile-config.properties', 'META-INF/openapi.yaml',
            'META-INF/openapi.yml', 'META-INF/openapi.json',
        ]))
        # ModelConstructionTest asserts with Hamcrest, and the suite is driven by TestNG inside the deployment.
        arguments.append('-Dtck.deployment.support=' + ','.join([
            'org.hamcrest.Matcher', 'org.jboss.arquillian.testng.Arquillian',
            'org.jboss.shrinkwrap.api.Archive', 'org.testng.ITestResult',
        ]))
    if suite == 'rest-client':
        # The deployments run the TestNG tests, which extend Arquillian, and read the fixture settings below.
        arguments.append('-Dtck.deployment.support=' + ','.join([
            'org.hamcrest.Matcher', 'org.jboss.arquillian.testng.Arquillian',
            'org.jboss.shrinkwrap.api.Archive', 'org.testng.ITestResult',
        ]))
        properties.extend(REST_CLIENT_PROPERTIES)
        # The SSL tests read /META-INF/certificates-dir.txt through the context class loader. Application servers accept
        # the leading slash that ClassLoader.getResource rejects, so the deployment loader is made to as well.
        arguments.append('-Dtck.deployment.leading.slash=true')
        properties.append('tck.deployment.leading.slash')
    if suite == 'jwt':
        # The official deployments keep mp.jwt.* in the WAR root META-INF, a resource root of the deployment.
        arguments.append('-Dtck.deployment.war.root.config=true')
        # RsaAndEcSignatureAlgorithmTest (2.2) names /rs256es256.jwk but its archive does not add it. The file is the
        # public key set inside the official TCK tests JAR, which an embedded container sees on its flat classpath.
        arguments.append('-Dtck.deployment.test.resources=rs256es256.jwk')
    if suite == 'config':
        # Negative deployments can omit Arquillian auxiliaries while still containing test classes.
        arguments.append('-Dtck.deployment.support=' + ','.join([
            'org.hamcrest.Matcher', 'org.jboss.arquillian.testng.Arquillian',
            'org.jboss.shrinkwrap.api.Archive', 'org.testng.ITestResult',
        ]))
        properties.extend(['mp.config.profile', 'config_ordinal', 'mp.tck.prop.dummy', 'customer.hobby'])
    if properties:
        arguments.append('-Dtck.deployment.properties=' + ','.join(properties))
    return arguments


def add_inject_fixture(module_path, roots):
    fixture = prepare_inject_artifact()
    return module_path + os.pathsep + fixture.as_posix(), roots + ',jakarta.inject.tck', {
        'module': 'jakarta.inject.tck', 'path': fixture.as_posix(), 'sha256': INJECT_ARTIFACT_SHA256,
    }


def runtime_inputs(suite, with_cdi=False):
    artifacts = ['inject']
    roots = ['com.guicedee.guicedinjection']
    if suite in CDI_SUITES or with_cdi:
        artifacts.append('cdi')
        roots.append('com.guicedee.cdi')
    if suite in COMPONENT_MODULES:
        artifacts.append('metrics' if suite == 'metrics-api' else suite)
        roots.append(COMPONENT_MODULES[suite])
    if suite == 'openapi':
        # com.guicedee:openapi treats microprofile-openapi as optional and serves the MicroProfile model only when it
        # is present, so this lane adds it explicitly.
        artifacts.append('microprofile-openapi')
        roots.append('com.guicedee.microprofile.openapi')
    if suite in ('jakarta-rest', 'core-profile', 'jwt'):
        artifacts.append('rest')
        roots.append('com.guicedee.rest')
    if suite == 'rest-client':
        # The client under test, the Jakarta REST runtime that supplies its RuntimeDelegate, MicroProfile Config for the
        # configuration-key tests, and the JSON APIs with their implementations for the JSON-P and JSON-B providers.
        artifacts.extend(['rest-client', 'rest', 'config'])
        roots.extend(['com.guicedee.rest.client', 'com.guicedee.rest', 'com.guicedee.microprofile.config',
                      'jakarta.json', 'jakarta.json.bind', 'org.eclipse.parsson', 'org.reactivestreams'])
    if suite == 'jwt':
        # Key and claim configuration comes from MicroProfile Config, and the TCK endpoints are Jakarta REST resources.
        artifacts.append('config')
        roots.append('com.guicedee.microprofile.config')
        # The endpoints and the JsonValue claim types use Jakarta JSON Processing, which Guiced does not bundle.
        roots.append('org.eclipse.parsson')
    if suite in ('core-profile', 'jakarta-rest'):
        # JSON-B is opt-in: the REST runtime selects it for an application that supplies a ContextResolver<Jsonb> when the
        # API is resolved, and renders JSON with Jackson otherwise. The Core Profile graph carries the API and Yasson.
        roots.extend(['jakarta.json', 'jakarta.json.bind'])
    return artifacts, roots


def verify_bridge(module_path, suite, with_cdi):
    # Service binding can resolve the bridge even when it is not an explicit root.
    listing = subprocess.check_output(['java', '--module-path', module_path, '--list-modules'],
                                      text=True, timeout=60)
    modules = {line.split()[0].split('@')[0] for line in listing.splitlines() if line.strip()}
    if ('com.guicedee.cdi' in modules) != (with_cdi or suite in CDI_SUITES):
        raise ValueError('CDI bridge on the module path must match suite requirements and --with-cdi')


def output_folder(suite, with_cdi):
    name = 'cdi' if suite == 'cdi-lite' else suite
    if with_cdi and suite not in CDI_SUITES:
        name += '-with-cdi'
    return ROOT / 'target' / f'jpms-{name}'


def prepare_runtime_manifest(suite, manifest, repository, with_cdi=False, port_base=18100):
    nodes = json.loads(manifest.read_text(encoding='utf-8'))
    if not nodes:
        raise ValueError('The Core Profile runtime manifest is empty')
    if suite == 'rest-client':
        nodes = [node for node in nodes if not any('/' + part in node['path'] for part in REST_CLIENT_EXCLUDED)]
        nodes += rest_client_additions(nodes, repository)
    paths = []
    for node in nodes:
        path = (repository / node['path']).resolve(strict=True)
        with path.open('rb') as jar:
            digest = hashlib.file_digest(jar, 'sha256').hexdigest()
        if digest != node['sha256']:
            raise ValueError(f'Core Profile runtime checksum mismatch for {path}')
        paths.append(path.as_posix())

    if suite == 'rest-client':
        verify_rest_client_api(paths)
    folder = output_folder(suite, with_cdi)
    folder.mkdir(parents=True, exist_ok=True)
    roots = ','.join(runtime_inputs(suite, with_cdi)[1])
    module_path = os.pathsep.join(paths)
    verify_bridge(module_path, suite, with_cdi)
    fixture = None
    if suite == 'jakarta-inject':
        module_path, roots, fixture = add_inject_fixture(module_path, roots)
    command = ['java', '--module-path', module_path, '--add-modules', roots]
    with (folder / 'module-resolution.log').open('w') as log:
        subprocess.run([*command, '--validate-modules'], check=True, stdout=log, stderr=subprocess.STDOUT, timeout=60)
        subprocess.run([*command, '--show-module-resolution', '-version'], check=True, stdout=log,
                       stderr=subprocess.STDOUT, timeout=60)
    (folder / 'manifest.json').write_text(json.dumps(dict(roots=roots.split(','), fixtureModule=fixture, artifacts=[
        dict(path=path, sha256=node['sha256'])
        for path, node in zip(paths, nodes, strict=True)
    ]), indent=2) + '\n', encoding='utf-8')
    args_file = folder / 'jvm.args'
    suite_arguments = deployment_arguments(suite, roots, in_memory_telemetry=True)
    if suite == 'jakarta-rest':
        suite_arguments.extend(rest_signature_arguments([Path(path) for path in paths], folder))
    if suite == 'rest-client':
        suite_arguments.extend(rest_client_arguments(paths, folder, port_base))
    args_file.write_text('\n'.join([
        *suite_arguments,
        '--module-path', f'"{module_path}"', '--add-modules', roots,
    ]) + '\n', encoding='utf-8')
    print(f'{suite} JPMS argument file for {len(paths)} runtime JARs: {args_file}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=['inject', 'cdi-lite', 'cdi-lang-model', 'jakarta-inject', 'config', 'health', 'openapi', 'jwt', 'metrics-api', 'core-profile', 'jakarta-rest', 'rest-client'], default='cdi-lite')
    parser.add_argument('--rest-smoke', action='store_true', help='Startup only, no REST signature artifacts')
    parser.add_argument('--with-cdi', action='store_true', help='Add the Guiced CDI bridge to an optional runtime')
    parser.add_argument('--port-base', type=int, default=18100,
                        help='First of four ports the REST Client TCK fixtures use: WireMock, SSL, SSE and the unused URL')
    parser.add_argument('--runtime-manifest', type=Path)
    parser.add_argument('--runtime-repository', type=Path)
    args = parser.parse_args()
    suite = args.suite
    if args.rest_smoke and (suite != 'jakarta-rest' or args.runtime_manifest or args.runtime_repository):
        parser.error('--rest-smoke requires --suite jakarta-rest without replay inputs')
    if (suite in ('core-profile', 'jakarta-rest') and not args.rest_smoke) or args.runtime_manifest or args.runtime_repository:
        if suite not in ('core-profile', 'jakarta-inject', 'jakarta-rest', 'rest-client', *COMPONENT_MODULES):
            parser.error('Runtime manifest inputs apply only to core-profile, jakarta-inject, jakarta-rest, config, metrics-api and health')
        if not args.runtime_manifest or not args.runtime_repository:
            parser.error('Provide --runtime-manifest and --runtime-repository from the DevSuite replay')
        prepare_runtime_manifest(suite, args.runtime_manifest, args.runtime_repository.resolve(strict=True), args.with_cdi, args.port_base)
        return
    component = 'cdi' if suite in ('cdi-lite', 'cdi-lang-model', 'jakarta-inject') else suite
    folder = output_folder('rest-smoke' if args.rest_smoke else suite, args.with_cdi)
    folder.mkdir(parents=True, exist_ok=True)
    version=json.loads((ROOT/'matrix.json').read_text())['guicedee']
    artifacts, roots = runtime_inputs(suite, args.with_cdi)
    dependencies = ''.join(f'<dependency><groupId>com.guicedee</groupId><artifactId>{artifact}</artifactId>'
                           f'<version>{version}</version></dependency>' for artifact in artifacts)
    if suite == 'jwt':
        dependencies += ('<dependency><groupId>org.eclipse.parsson</groupId><artifactId>parsson</artifactId>'
                         f'<version>{JSON_PROCESSING_VERSION}</version></dependency>')
    pom=f'''<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>
<groupId>com.guicedee.tck</groupId><artifactId>{component}-runtime-resolution</artifactId><version>1</version>
<dependencies>{dependencies}</dependencies></project>'''
    (folder/'pom.xml').write_text(pom)
    (folder/'modulepath.txt').unlink(missing_ok=True)
    with (folder/'resolve.log').open('w') as log:
        subprocess.run([MAVEN,'-B','-ntp','-f',str(folder/'pom.xml'),
                        'org.apache.maven.plugins:maven-dependency-plugin:3.11.0:build-classpath',
                        f'-Dmdep.outputFile={folder/"modulepath.txt"}'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
    paths=[Path(p) for p in (folder/'modulepath.txt').read_text().strip().split(os.pathsep)]
    modulepath=os.pathsep.join(p.as_posix() for p in paths)
    verify_bridge(modulepath, suite, args.with_cdi)
    roots=','.join(roots)
    fixture = None
    if suite == 'jakarta-inject':
        modulepath, roots, fixture = add_inject_fixture(modulepath, roots)
    with (folder/'module-resolution.log').open('w') as log:
        subprocess.run(['java','--module-path',modulepath,'--add-modules',roots,'--validate-modules'],
                       stdout=log,stderr=subprocess.STDOUT,check=True,timeout=60)
        subprocess.run(['java','--module-path',modulepath,'--add-modules',roots,'--show-module-resolution','-version'],
                       stdout=log,stderr=subprocess.STDOUT,check=True,timeout=60)
    arguments = deployment_arguments(suite, roots, in_memory_telemetry=suite == 'jakarta-rest')
    if suite == 'rest-client':
        arguments.extend(rest_client_arguments(paths, folder, args.port_base))
    (folder/'jvm.args').write_text('\n'.join([
        *arguments, '--module-path', f'"{modulepath}"', '--add-modules', roots,
    ]) + '\n', encoding='utf-8')
    manifest=dict(roots=roots,guicedeeVersion=version,fixtureModule=fixture,artifacts=[dict(path=p.as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths],
                  note='The manifest identifies the resolved runtime artifacts. Test libraries run on the classpath.')
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(suite, 'JPMS argument file:',folder/'jvm.args')


if __name__=='__main__': main()

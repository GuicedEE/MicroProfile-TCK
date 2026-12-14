"""Fail on missing, extra, skipped or failed smoke cases and changed runtime artifacts."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path('target/harness-proof')
inventory = {x['id']:x for x in json.loads(Path('target/ci-inventory.json').read_text())}
results, ledger, graphs = {}, {}, {}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def reconcile(name, paths, expected):
    found = []
    for path in paths:
        suite = ET.parse(path).getroot()
        cases = suite.findall('testcase')
        if len(cases) != int(suite.get('tests')) or any(suite.findall('.//'+kind) for kind in ('error','failure','skipped')):
            raise ValueError(f'Incomplete or failed {path}')
        found.extend(t.get('name') for t in cases)
    if not found or Counter(found) != Counter(expected):
        raise ValueError(f'Selection mismatch in {name}: {Counter(expected)-Counter(found)}, {Counter(found)-Counter(expected)}')
    ledger[name] = dict(selected=expected, executed=found)
    results[name] = dict(selected=len(expected), passed=len(found), incomplete=0,
                         reports={str(p):sha(p) for p in paths})


for name, cls, folder in [('config','org.eclipse.microprofile.config.tck.ArrayConverterTest','target/config-smoke'),
                          ('jsonp','ee.jakarta.tck.jsonp.api.jsonstringtests.ClientTests','jsonp/target/surefire-reports')]:
    [selection] = [c for c in inventory[name]['candidateClasses'] if c['name']==cls]
    report = Path(folder)/f'TEST-{cls}.xml'
    reconcile(name, [report], [m['name'] for m in selection['methods']])
    cp = ET.parse(report).find("./properties/property[@name='java.class.path']").get('value')
    hashes = {p:sha(Path(p)) for p in cp.split(os.pathsep) if p.endswith('.jar')}
    if inventory[name]['sha256'] not in hashes.values():
        raise ValueError(f'Unverified {name} TCK input')
    (root/f'{name}-classpath.json').write_text(json.dumps(hashes,indent=2))

inject = Path('target/runs/inject-smoke/jakarta-inject')
selection = (inject/'factory-selection.txt').read_text().splitlines()
if len(set(selection)) != 61 or json.loads((inject/'result.json').read_text())['status'] != 'PASSED_DIAGNOSTIC':
    raise ValueError('Incomplete upstream Inject factory')
reconcile('inject', sorted((inject/'surefire').glob('TEST-*.xml')), [s.split('#')[1] for s in selection])
reconcile('signature', [Path('annotations-signature/target/surefire-reports/TEST-annotations.xml')], ['check'])
fixture = 'TEST-com.guicedee.tck.isolation.ArchiveIsolationIT.xml'
reconcile('isolation', [Path('config/target/surefire-reports')/fixture],
          'deployFirst insideFirst insideSecond replaceFirst insideReplacement secondStayedLive removeFirst'.split())
[http] = Path('web-fixtures/target').rglob('TEST-*ManagedHttpListenerTest.xml')
reconcile('http', [http], ['deploymentContextPathsAndRequestStateStayIsolatedThroughUndeploy',
                           'deploymentContextPathsRejectRoutePatternsAndAmbiguousSegments'])
bad = Path('target/negative')/fixture
if not any('EXPECTED_DEPLOYMENT_FAILURE' in ''.join(e.itertext()) for tag in ('failure','error') for e in ET.parse(bad).iter(tag)):
    raise ValueError('Induced failure missing from XML')
for graph in ('jpms-config','jpms-config-with-cdi','jpms-jakarta-inject'):
    path = Path('target')/graph/'manifest.json'
    data = json.loads(path.read_text())
    for entry in data['artifacts']:
        if sha(Path(entry['path'])) != entry['sha256']:
            raise ValueError('Runtime changed during verification')
    graphs[graph] = dict(roots=data['roots'], jars=len(data['artifacts']), manifest=sha(path), args=sha(path.with_name('jvm.args')))
(root/'cases.json').write_text(json.dumps(ledger,indent=2))
summary = dict(revision=os.environ['GITHUB_SHA'], run=os.environ['GITHUB_RUN_ID'], selections=results,
               graphs=graphs, negativeControl=dict(exit=int((root/'negative-exit').read_text()), marker='EXPECTED_DEPLOYMENT_FAILURE', xml=sha(bad)))
(root/'reconciliation.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary))

# Preserve mutable Guiced snapshots beside their hashes. Never package the runner's Maven settings.
import shutil
repository = (Path.home()/'.m2/repository').resolve()
frozen = {}
inputs = [json.loads((Path('target')/graph/'manifest.json').read_text())['artifacts'] for graph in graphs]
for file in root.glob('*-classpath.json'):
    inputs.append([dict(path=p,sha256=h) for p,h in json.loads(file.read_text()).items()])
for group in inputs:
    for entry in group:
        jar = Path(entry['path']).resolve()
        if 'SNAPSHOT' not in jar.name:
            continue
        if jar.name == 'harness-1.0-SNAPSHOT.jar' and jar.is_relative_to(Path.cwd()):
            relative = Path('guiced/net/tck/harness/1.0-SNAPSHOT')/jar.name
        else:
            relative = jar.relative_to(repository)
        if relative.parts[:2] != ('guiced','net') or jar.suffix != '.jar':
            raise ValueError(f'Unexpected mutable input: {jar}')
        dest = Path('target/frozen-snapshots')/relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(jar, dest)
        if sha(dest) != entry['sha256']:
            raise ValueError('Frozen snapshot mismatch')
        frozen[str(dest)] = entry['sha256']
(root/'snapshots.json').write_text(json.dumps(frozen,indent=2))

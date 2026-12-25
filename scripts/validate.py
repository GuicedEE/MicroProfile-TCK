"""Fail if the committed suite matrix silently drops tests or uses the wrong engine."""
import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REQUIRED={'config','health','fault-tolerance','jwt','jwt-2.1','openapi','rest-client','context-propagation','graphql',
          'reactive-messaging','reactive-streams','lra','metrics-api','metrics-rest','metrics-optional',
          'telemetry-tracing','telemetry-metrics','telemetry-logs','core-profile','cdi-lite','cdi-lang-model',
          'jakarta-rest','jsonb','jsonp','jsonp-pluggability','jakarta-inject','annotations-signature'}

def dependency_artifact_id(dependency, pom):
    artifact_id = dependency.findtext('{*}artifactId')
    if artifact_id and artifact_id.startswith('${') and artifact_id.endswith('}'):
        return pom.findtext('{*}properties/{*}' + artifact_id[2:-1])
    return artifact_id


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--inventory',default='reports/inventory.json');args=parser.parse_args()
    matrix=json.loads((ROOT/'matrix.json').read_text())
    suites=matrix['suites']
    ids=[s['id'] for s in suites]
    assert len(ids)==len(set(ids)) and set(ids)==REQUIRED,'Suite matrix is incomplete or contains duplicates'
    reactor=ET.parse(ROOT/'pom.xml')
    group=reactor.findtext('{*}groupId')
    assert group=='com.guicedee.tck','Unexpected TCK reactor group'
    assert reactor.findtext('{*}properties/{*}guiced.version')==matrix['guicedee'],'Runtime version drift'
    modules={e.text for e in reactor.findall('{*}subprojects/{*}subproject')}
    assert modules==REQUIRED|{'harness'},'Reactor and matrix differ'
    inventories={r['id']:r for r in json.loads((ROOT/args.inventory).read_text())}
    committed=json.loads((ROOT/'reports/inventory.json').read_text())
    assert inventories=={r['id']:r for r in committed},'Upstream inventory differs from committed coverage; review and regenerate selection'
    assert set(inventories)==REQUIRED,'Inventory is incomplete'
    for suite in suites:
        name=suite['id'];pom=ROOT/name/'pom.xml';tree=ET.parse(pom);text=pom.read_text();inventory=inventories[name]
        assert 'error' not in inventory,(name,'inventory failed')
        assert 'testFailureIgnore' not in text,(name,'failure suppression')
        assert suite['engine']=='sigtest' or '<skipTests>true' not in text,(name,'tests disabled')
        assert tree.findtext('{*}parent/{*}groupId')==group,(name,'TCK parent group drift')
        dependencies=tree.findall('{*}dependencies/{*}dependency')
        runtime=(suite.get('runtimeGroup','com.guicedee'),suite['runtime'],'${guiced.version}')
        assert any(tuple(d.findtext('{*}'+tag) for tag in ('groupId','artifactId','version'))==runtime
                   for d in dependencies),(name,'Guiced runtime coordinate drift')
        if suite.get('signature'):
            assert inventory['signatureClasses']>0
            continue
        matches=[d for d in dependencies
                 if d.findtext('{*}groupId')==suite['group'] and dependency_artifact_id(d, tree)==suite['artifact']
                 and d.findtext('{*}classifier')==suite.get('classifier')]
        assert matches and matches[0].findtext('{*}version')==suite['version'],(name,'TCK coordinate drift')
        if name=='cdi-lite':
            assert 'cdi-lite-tck-suite-10.0.1.xml' in text
        else:
            dispositions=suite.get('applicability',[])
            known={c['name'] for c in inventory['candidateClasses']}
            assert all(e['class'] in known and e['disposition'] and e['reason'] and e['group'] for e in dispositions),(name,'applicability entry is incomplete or names an unknown class')
            assert len({e['class'] for e in dispositions})==len(dispositions),(name,'duplicate applicability entry')
            expected={suite['factory'].replace('.','/')+'.java'} if suite.get('factory') else {c['name'].replace('.','/')+'.java' for c in inventory['candidateClasses'] if c['name'] not in {e['class'] for e in dispositions}}
            selected={e.text for e in tree.findall('.//{*}includes/{*}include')}
            assert expected and selected==expected,(name,'test selection differs from inventory')
        if suite.get('factory'):
            assert (ROOT/name/'src/test/java'/(suite['factory'].replace('.','/')+'.java')).exists()
        for candidate in inventory['candidateClasses']:
            for method in candidate['methods']:
                anns=method['annotations']
                if 'Lorg/junit/Test;' in anns: assert suite['engine']=='junit4',(name,'wrong JUnit engine')
                if 'Lorg/junit/jupiter/api/Test;' in anns: assert suite['engine']=='junit5',(name,'wrong Jupiter engine')
                if 'Lorg/testng/annotations/Test;' in anns: assert suite['engine']=='testng',(name,'wrong TestNG engine')
    print('Validated 27 suite modules, official coordinates, engines, factories and complete class selection.')

if __name__=='__main__':main()

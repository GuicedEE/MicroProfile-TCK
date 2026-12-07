"""Resolve the selected runtime's module graph, keeping Arquillian on the test classpath."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from maven import MAVEN, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=['cdi-lite', 'cdi-lang-model', 'jakarta-inject', 'config', 'health'], default='cdi-lite')
    suite = parser.parse_args().suite
    component = 'cdi' if suite in ('cdi-lite', 'cdi-lang-model', 'jakarta-inject') else suite
    folder = ROOT / 'target' / f"jpms-{component if suite == 'cdi-lite' else suite}"
    folder.mkdir(parents=True, exist_ok=True)
    version=json.loads((ROOT/'matrix.json').read_text())['guicedee']
    artifacts = ['inject', 'cdi']
    roots = ['com.guicedee.cdi', 'com.guicedee.guicedinjection']
    if component != 'cdi':
        artifacts.append(component)
        roots.append({'config': 'com.guicedee.microprofile.config', 'health': 'com.guicedee.health'}[component])
    dependencies = ''.join(f'<dependency><groupId>guiced.net</groupId><artifactId>{artifact}</artifactId>'
                           f'<version>{version}</version></dependency>' for artifact in artifacts)
    pom=f'''<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>
<groupId>guiced.net.tck</groupId><artifactId>{component}-runtime-resolution</artifactId><version>1</version>
<dependencies>{dependencies}</dependencies></project>'''
    (folder/'pom.xml').write_text(pom)
    with (folder/'resolve.log').open('w') as log:
        subprocess.run([MAVEN,'-B','-ntp','-f',str(folder/'pom.xml'),
                        'org.apache.maven.plugins:maven-dependency-plugin:3.11.0:build-classpath',
                        f'-Dmdep.outputFile={folder/"modulepath.txt"}'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
    paths=[Path(p) for p in (folder/'modulepath.txt').read_text().strip().split(os.pathsep)]
    modulepath=os.pathsep.join(p.as_posix() for p in paths)
    roots=','.join(roots)
    with (folder/'module-resolution.log').open('w') as log:
        subprocess.run(['java','--module-path',modulepath,'--add-modules',roots,'--show-module-resolution','-version'],
                       stdout=log,stderr=subprocess.STDOUT,check=True,timeout=60)
    deployment_args = ''
    if suite == 'jakarta-inject':
        # Guice's private lookup needs to read the classpath containing the official fixture.
        deployment_args = '--add-reads=com.google.guice=ALL-UNNAMED\n'
    if suite != 'jakarta-inject':
        deployment_args = f'-Dtck.deployment.modules={roots}\n'
    if suite == 'cdi-lite':
        # The test and its discovered beans must share the archive's module and class loader.
        deployment_args += ('-Dtck.deployment.support=com.guicedee.tck.porting.GuicedEEBeans\n'
                            '-Dtck.deployment.properties=tck.cdi.parameters\n')
    if component == 'config':
        deployment_args += ('-Dtck.deployment.support=org.hamcrest.Matcher\n'
                            '-Dtck.deployment.properties=mp.config.profile,config_ordinal,mp.tck.prop.dummy,customer.hobby\n')
    (folder/'jvm.args').write_text(deployment_args+'--module-path\n"'+modulepath+'"\n--add-modules\n'+roots+'\n')
    manifest=dict(roots=roots,guicedeeVersion=version,artifacts=[dict(path=p.as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths],
                  note='The manifest identifies the resolved runtime artifacts. Test libraries run on the classpath.')
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(suite, 'JPMS argument file:',folder/'jvm.args')


if __name__=='__main__': main()

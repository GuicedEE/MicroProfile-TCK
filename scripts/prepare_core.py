"""Install official Core Profile distribution artifacts missing from Maven Central."""
import hashlib
import subprocess
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

from maven import MAVEN, ROOT

URL = 'https://download.eclipse.org/jakartaee/coreprofile/10.0/jakarta-core-profile-tck-10.0.1.zip'
SHA256 = '0fa5ead035817dc8e408354d9a70053802383d503fe1413abb33491daba263f8'
CDI_SUITE = 'cdi-lite-tck-suite-10.0.1.xml'
CDI_CHALLENGE_485 = 'https://github.com/jakartaee/cdi-tck/issues/485'
CDI_EXCLUDED_CLASS = 'org.jboss.cdi.tck.tests.definition.bean.types.ManagedBeanTypesTest'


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
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256: raise ValueError('Core Profile distribution SHA-256 mismatch')
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            destination = (directory/name).resolve()
            if not destination.is_relative_to(directory.resolve()): raise ValueError('Unsafe archive entry')
        z.extractall(directory)
    artifacts=directory/'core-profile-tck-10.0.1/artifacts'
    prepare_cdi_suite(artifacts/CDI_SUITE, directory/CDI_SUITE)
    for name in ['core-profile-tck-impl','cdi-lite-tck-suite','rest-tck-suite','core-tck-jsonp-extension']:
        subprocess.run([MAVEN,'-B','-N','-f',str(ROOT/'pom.xml'),'org.apache.maven.plugins:maven-install-plugin:3.2.0:install-file',
                        '-DgroupId=jakarta.ee.tck.coreprofile',f'-DartifactId={name}','-Dversion=10.0.1','-Dpackaging=jar',
                        f'-Dfile={artifacts/(name+"-10.0.1.jar")}','-DgeneratePom=true'],cwd=directory,check=True)

if __name__=='__main__': main()

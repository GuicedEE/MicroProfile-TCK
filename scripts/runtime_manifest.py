"""Record the jars of a resolved runtime classpath as the manifest that prepare_jpms.py replays.

The input is the output of `mvn dependency:build-classpath -Dmdep.includeScope=runtime -Dmdep.outputFile=<file>` for the
runtime graph (for the Jakarta REST lane, tools/tck-runtime/core-profile-10 in DevelopmentSuite). Each jar is written
with its SHA-256 so the lane can refuse a graph that differs from the one that was recorded.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path


def manifest(classpath, excluded=()):
    nodes = []
    for entry in classpath.split(os.pathsep):
        entry = entry.strip()
        if not entry:
            continue
        path = Path(entry).resolve(strict=True)
        if any(f'/{artifact}/' in path.as_posix() for artifact in excluded):
            continue
        with path.open('rb') as jar:
            nodes.append(dict(path=path.as_posix(), sha256=hashlib.file_digest(jar, 'sha256').hexdigest()))
    if not nodes:
        raise ValueError('The classpath file lists no jars')
    return nodes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('classpath_file', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--exclude', action='append', default=[], metavar='DIRECTORY',
                        help='leave out jars whose repository path contains /DIRECTORY/, such as com/guicedee/cdi for the plain lane')
    args = parser.parse_args()
    nodes = manifest(args.classpath_file.read_text(encoding='utf-8'), args.exclude)
    args.output.write_text(json.dumps(nodes, indent=1) + '\n', encoding='utf-8')
    print(f'{len(nodes)} runtime jars recorded in {args.output}')


if __name__ == '__main__':
    main()

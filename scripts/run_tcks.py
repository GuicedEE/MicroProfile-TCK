"""Run every selected suite independently; never turn missing/failed tests into success."""
import argparse
import concurrent.futures
import contextlib
from collections import Counter
import datetime
import hashlib
import json
import os
import socket
import subprocess
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

import core_profile_stackwalker
from maven import MAVEN, ROOT, CDI_SUITES
from prepare_jpms import verify_bridge


def core_profile_selection(cases, inventory):
    expected = Counter((candidate['name'], method['name'])
                       for candidate in inventory['candidateClasses'] for method in candidate['methods'])
    reported = Counter((case['classname'], case['name'].split('(', 1)[0]) for case in cases)
    return dict(expected=sum(expected.values()), reported=sum(reported.values()),
                missing=sorted(f'{cls}#{method}' for cls, method in (expected - reported).elements()),
                unexpected=sorted(f'{cls}#{method}' for cls, method in (reported - expected).elements()))


def reconcile_inject(row, folder, inventory, factory):
    selection_dir = folder / 'classes' / factory if row.get('executionMode') == 'separate-class-processes' else folder
    selection_file = selection_dir / 'factory-selection.txt'
    selected = Counter(selection_file.read_text().splitlines()) if selection_file.is_file() else Counter()
    reported = Counter(f"{case['classname']}#{case['name']}" for case in row['cases'])
    selection = dict(expected=61, generated=sum(selected.values()), reported=sum(reported.values()),
                     missing=sorted((selected - reported).elements()), unexpected=sorted((reported - selected).elements()))
    row['selection'] = selection
    if len(selected) != selection['expected'] or selection['generated'] != selection['expected'] or selected != reported:
        row['issues'].append(dict(kind='TEST_SELECTION_MISMATCH',
                                  message='Jakarta Inject requires all 61 factory cases with static and private injection enabled'))

    records = folder / 'artifacts.json'
    _, artifact, version = inventory['coordinate'].split(':')
    jars = json.loads(records.read_text()) if records.is_file() else []
    candidates = [jar for jar in jars if Path(jar['path']).name.startswith(artifact + '-')]
    if (len(candidates) != 1 or Path(candidates[0]['path']).name != f'{artifact}-{version}.jar'
            or candidates[0]['sha256'] != inventory['sha256']):
        row['issues'].append(dict(kind='ARTIFACT_MISMATCH', message='Jakarta Inject TCK artifact does not match the pinned distribution'))
    if row['issues'] and row['status'] == 'PASSED_DIAGNOSTIC':
        row.update(status='FAILED', exitCode=1)
    (folder / 'result.json').write_text(json.dumps(row, indent=2) + '\n')


def reconcile_rest(row, folder, inventory, jvm_args_file, suite=None):
    row['applicability'] = list((suite or {}).get('applicability', []))
    selection = folder / 'selected-methods.txt'
    classpath_file = folder / 'classpath.txt'
    if classpath_file.is_file():
        classpath = os.pathsep.join([str(ROOT / 'jakarta-rest/target/test-classes'), classpath_file.read_text().strip()])
        with selection.open('w') as methods, (folder / 'selection.log').open('w') as log:
            result = subprocess.run(['java', '@' + str(jvm_args_file), rest_exclusion(suite or {}), '-cp', classpath,
                                     'com.guicedee.tck.rest.RestSuiteSelection'], stdout=methods, stderr=log,
                                    cwd=ROOT, timeout=120)
        expected = Counter(selection.read_text().splitlines()) if result.returncode == 0 else Counter()
    else:
        expected = Counter()
    reported = Counter(f"{case['classname']}#{case['name']}" for case in row['cases'])
    row['selection'] = dict(expected=sum(expected.values()), reported=sum(reported.values()),
                            missing=sorted((expected - reported).elements()),
                            unexpected=sorted((reported - expected).elements()))
    if not expected or expected != reported:
        row['issues'].append(dict(kind='TEST_SELECTION_MISMATCH', report=selection.name,
                                  message='Surefire results differ from the upstream REST suite discovery'))

    artifacts = json.loads((folder / 'artifacts.json').read_text())
    _, artifact, version = inventory['coordinate'].split(':')
    inputs = {f'{artifact}-{version}.jar': inventory['sha256'],
              'rest-tck-suite-10.0.1.jar': 'cbee185aba10cd5a74944eaba39e2725bb4cfc96c6c40ec350af3a01b2848af1'}
    observed = {Path(jar['path']).name: jar['sha256'] for jar in artifacts if Path(jar['path']).name in inputs}
    if observed != inputs:
        row['issues'].append(dict(kind='ARTIFACT_MISMATCH', report='artifacts.json',
                                  message='REST TCK inputs differ from the pinned artifacts'))
    if row['issues'] and row['status'] == 'PASSED_DIAGNOSTIC':
        row.update(status='FAILED', exitCode=1)
    (folder / 'result.json').write_text(json.dumps(row, indent=2) + '\n')


def check_launch_graph(args_file, suites):
    # Inspect the generated path without executing options from the input file.
    lines = args_file.read_text(encoding='utf-8').splitlines()
    if lines.count('--module-path') != 1 or lines[-1] == '--module-path':
        raise ValueError('Expected a generated JPMS argument file with one module path')
    path = lines[lines.index('--module-path') + 1].strip('"')
    if lines.count('--add-modules') != 1 or lines[-1] == '--add-modules':
        raise ValueError('Expected one generated root list')
    roots = lines[lines.index('--add-modules') + 1]
    if not all(part and all(c.isalnum() or c in '._' for c in part) for part in roots.split(',')):
        raise ValueError('Invalid module roots')
    checked = set()
    for row in suites:
        expected = row['id'] in CDI_SUITES or row['withCdi']
        if expected not in checked:
            if ('com.guicedee.cdi' in roots.split(',')) != expected:
                raise ValueError('CDI root does not match requested runtime')
            verify_bridge(path, row['id'], row['withCdi'])
            resolution = subprocess.check_output(['java', '--module-path', path, '--add-modules', roots,
                                                  '--show-module-resolution', '-version'],
                                                 stderr=subprocess.STDOUT, text=True, timeout=60)
            if any(line.startswith('root com.guicedee.cdi ') for line in resolution.splitlines()) != expected:
                raise ValueError('CDI resolution does not match requested runtime')
            checked.add(expected)


@contextlib.contextmanager
def rest_client_fixtures(suites, jvm_args_file, run):
    """The REST Client TCK needs a WireMock server the way its Arquillian setup would run one. It lives for the whole run."""
    if not jvm_args_file or not any(suite['id'] == 'rest-client' for suite in suites):
        yield
        return
    settings = {}
    for line in jvm_args_file.read_text(encoding='utf-8').splitlines():
        line = line.strip().strip('"')
        if line.startswith('-D') and '=' in line:
            name, value = line[2:].split('=', 1)
            settings[name] = value
    port, host = int(settings['wiremock.server.port']), settings.get('wiremock.server.host', '127.0.0.1')
    root = run / 'wiremock'
    root.mkdir()
    with (run / 'wiremock.log').open('w', encoding='utf-8') as log:
        # The server is a plain classpath process, so it takes the suite's whole test classpath, modules or not.
        fixture_classpath = Path(settings['tck.fixture.classpath.file']).read_text(encoding='utf-8').strip()
        process = subprocess.Popen(['java', '-cp', fixture_classpath,
                                    str(Path(__file__).with_name('WireMockFixture.java')), '--port', str(port),
                                    '--bind-address', host, '--root-dir', str(root), '--disable-banner'],
                                   stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 60
            while True:
                try:
                    socket.create_connection((host, port), timeout=1).close()
                    break
                except OSError:
                    if process.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError(f'WireMock did not start on {host}:{port}, see {run / "wiremock.log"}')
                    time.sleep(0.5)
            yield
        finally:
            if os.name == 'nt':
                # terminate() leaves the server running when it was started through the single-file source launcher.
                subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            else:
                process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()


def select_suites(suites, names, with_cdi):
    # Named bridge suites declare the add-on directly. Mixed suites request it via the profile.
    if names:
        return [dict(row, withCdi=with_cdi) for row in suites if row['id'] in names]
    return [dict(row, withCdi=with_cdi) for row in suites if with_cdi or row['id'] not in CDI_SUITES]


def rest_exclusion(suite):
    # Classes that matrix.json records as not applicable are left out of the suite run and of the selection discovery.
    return '-Dtck.rest.excluded=' + ':'.join(entry['class'] for entry in suite.get('applicability', []))


def suite_maven_options(suite, jvm_args_file):
    options = ['-Dtck.withCdi=true'] if suite.get('withCdi') and suite['id'] not in CDI_SUITES else []
    if suite['id'] == 'jakarta-rest' and jvm_args_file:
        return options + ['-Pjakarta-rest-core-profile', rest_exclusion(suite)]
    if suite['id'] != 'core-profile':
        return options
    profiles = 'core-profile-cdi-client,core-profile-jpms-client' if jvm_args_file else 'core-profile-cdi-client'
    options = [f'-P{profiles}']
    if suite.get('stackwalkerDiagnostic'):
        options.append(f'-Dcore.profile.integration.artifact={core_profile_stackwalker.DIAGNOSTIC_ARTIFACT}')
    return options


def core_profile_artifacts_match(records, expected):
    _, official, version = expected['officialCoordinate'].split(':')
    variants = {f'{official}-{version}.jar', f'{core_profile_stackwalker.DIAGNOSTIC_ARTIFACT}-{version}.jar'}
    selected = [entry for entry in records if Path(entry['path']).name in variants]
    return (len(selected) == 1 and Path(selected[0]['path']).name == expected['filename']
            and selected[0]['sha256'] == expected['sha256'])


def pinned_tck_input(suite, inventory, artifacts, suite_label):
    coordinate = f"{suite['group']}:{suite['artifact']}:{suite['version']}"
    filename = f"{suite['artifact']}-{suite['version']}.jar"
    candidates = [entry for entry in artifacts
                  if Path(entry['path']).name.startswith(suite['artifact'] + '-')
                  and Path(entry['path']).suffix == '.jar']
    evidence = dict(coordinate=coordinate, inventoryCoordinate=inventory.get('coordinate'),
                    sha256=inventory.get('sha256'), artifacts=candidates)
    if evidence['inventoryCoordinate'] != coordinate or not evidence['sha256']:
        return evidence, 'The upstream inventory must pin a SHA-256 for the matrix coordinate'
    if len(candidates) != 1 or Path(candidates[0]['path']).name != filename:
        return evidence, f'Expected exactly one {suite_label} TCK jar on the classpath, named {filename}'
    if candidates[0]['sha256'] != evidence['sha256']:
        return evidence, f'The classpath SHA-256 for {filename} differs from the upstream inventory'
    return evidence, None


def fault_tolerance_input(suite, inventory, artifacts):
    return pinned_tck_input(suite, inventory, artifacts, 'Fault Tolerance')


def metrics_api_evidence(suite, inventory, artifacts, cases):
    tck_input, mismatch = pinned_tck_input(suite, inventory, artifacts, 'Metrics API')
    issues = []
    if mismatch:
        issues.append(dict(kind='ARTIFACT_MISMATCH', report='artifacts.json', message=mismatch))

    expected = {candidate['name'] for candidate in inventory.get('candidateClasses', [])}
    reported = {case['classname'] for case in cases}
    selection = dict(expectedClasses=len(expected), reportedClasses=len(reported),
                     reportedInvocations=len(cases), missing=sorted(expected - reported),
                     unexpected=sorted(reported - expected))
    if not expected or expected != reported:
        issues.append(dict(kind='TEST_SELECTION_MISMATCH',
                           message='Metrics API Surefire case classes must match a nonempty upstream inventory'))
    return dict(metricsApiInput=tck_input, selection=selection), issues


def parse_reports(reports):
    cases = []
    issues = []
    seen_reports = {}
    # TestNG also emits nested junitreports copies. Only top-level Surefire XML supplies cases.
    for xml in sorted(reports.glob('TEST-*.xml')):
        try:
            contents = xml.read_bytes()
            root = ET.fromstring(contents)
        except (OSError, ET.ParseError) as error:
            issues.append(dict(kind='REPORT_PARSE', message=str(error), report=xml.name))
            continue
        digest = hashlib.sha256(contents).hexdigest()
        if digest in seen_reports:
            issues.append(dict(kind='DUPLICATE_REPORT', report=xml.name,
                               message=f'Identical to top-level report {seen_reports[digest]}'))
            continue
        seen_reports[digest] = xml.name
        if root.tag != 'testsuite':
            issues.append(dict(kind='REPORT_STRUCTURE', report=xml.name,
                               message=f'Expected a Surefire testsuite root, found {root.tag}'))
            continue
        tests = root.findall('testcase')
        observed = dict(tests=len(tests),
                        failures=sum(test.find('failure') is not None for test in tests),
                        errors=sum(test.find('error') is not None for test in tests),
                        skipped=sum(test.find('skipped') is not None for test in tests))
        for attribute, count in observed.items():
            declared = root.get(attribute)
            if declared is not None and declared != str(count):
                issues.append(dict(kind='REPORT_COUNT_MISMATCH', report=xml.name,
                                   message=f'Surefire declares {attribute}={declared}, but testcase records show {count}'))
        for test in tests:
            failure=test.find('failure'); error=test.find('error'); skip=test.find('skipped')
            problem=failure if failure is not None else error
            status='failed' if problem is not None else 'skipped' if skip is not None else 'passed'
            entry=dict(classname=test.get('classname',''),name=test.get('name',''),status=status,report=xml.name)
            if problem is not None:
                body=problem.text or problem.get('message','')
                causes=[line.strip() for line in body.splitlines() if line.strip().startswith('Caused by:')]
                message=causes[-1] if causes else problem.get('message','') or body.split('\n')[0]
                key=hashlib.sha256((problem.get('type','')+'|'+message).encode()).hexdigest()[:12]
                entry.update(issue='TCK-'+key,exception=problem.get('type',''),message=message)
                issues.append(dict(id=entry['issue'],kind='TEST_OR_DEPLOYMENT_FAILURE',message=message,
                                   test=entry['classname']+'#'+entry['name'],report=xml.name))
            elif skip is not None:
                message = skip.get('message') or (skip.text or '').strip() or 'Surefire reported a skipped invocation'
                entry['message'] = message
                issues.append(dict(kind='TEST_SKIPPED', message=message,
                                   test=entry['classname']+'#'+entry['name'], report=xml.name))
            cases.append(entry)
    return cases,issues


def execute(suite, run, timeout, port, test_class=None, suite_xml=None, jvm_args_file=None, inventory=None):
    name=suite['id']; folder=run/(test_class or name);folder.mkdir(parents=True)
    reports=folder/'surefire'; log=folder/'maven.log'
    command=[MAVEN,'-B','-ntp','-f',str(ROOT/name/'pom.xml'),'dependency:build-classpath','test',
             f'-Dmdep.outputFile={folder/"classpath.txt"}',
             f'-Dtck.reports.directory={reports}',f'-Dtck.http.port={port}']
    if test_class:
        # The caller compiles once before parallel class runs. Shared target output is read-only here.
        command=[MAVEN,'-B','-ntp','-f',str(ROOT/name/'pom.xml'),'surefire:test',
                 f'-Dtest={test_class}',f'-Dtck.reports.directory={reports}',f'-Dtck.http.port={port}']
        if suite_xml:
            command.remove(f'-Dtest={test_class}')
            command.append(f'-Dtck.cdi.suite={suite_xml}')
    # Concurrent Maven processes must never clean another fork's launcher directory.
    fork_id = hashlib.sha256(str(folder.resolve()).encode()).hexdigest()[:16]
    command.extend([f'-DtempDir=surefire-{fork_id}', *suite_maven_options(suite, jvm_args_file)])
    if name == 'jakarta-inject':
        command.append(f'-Dtck.inject.selection={folder / "factory-selection.txt"}')
    if jvm_args_file:
        jvm_arguments = f'@"{Path(jvm_args_file).as_posix()}"'
        if name == 'jakarta-rest':
            # Each run owns its temporary directory. The options travel in an argument file, not on the Maven command
            # line, because a second quoted option in -Dtck.jvm.args is rejected by mvnw.cmd on Windows ("The syntax
            # of the command is incorrect"). The TCK client resets java.io.tmpdir to the cts.tmp property (default
            # /tmp, which does not exist on Windows) when each test class starts, so cts.tmp names the same directory.
            temporary = folder / 'tmp'
            temporary.mkdir()
            run_arguments = folder / 'jvm.args'
            run_arguments.write_text(Path(jvm_args_file).read_text(encoding='utf-8').rstrip('\n') + '\n'
                                     + f'"-Djava.io.tmpdir={temporary.as_posix()}"\n"-Dcts.tmp={temporary.as_posix()}"\n',
                                     encoding='utf-8')
            jvm_arguments = f'@"{run_arguments.as_posix()}"'
        command.append(f'-Dtck.jvm.args={jvm_arguments}')
    start=time.monotonic()
    with log.open('w',encoding='utf-8') as stream:
        process=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,
                                 start_new_session=os.name!='nt')
        timed_out=False
        try: code=process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out=True
            if os.name=='nt': subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=stream,stderr=stream)
            else:
                import signal
                try: os.killpg(process.pid,signal.SIGTERM)
                except ProcessLookupError: pass
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: pass
                # Kill surviving children even if Maven already exited after TERM.
                try: os.killpg(process.pid,signal.SIGKILL)
                except ProcessLookupError: pass
            process.wait(timeout=10);code=124
    cases,issues=parse_reports(reports)
    counts={s:sum(c['status']==s for c in cases) for s in ['passed','failed','skipped']}
    provenance=[]
    classpath=folder/'classpath.txt'
    if classpath.exists():
        for value in classpath.read_text().strip().split(os.pathsep):
            jar=Path(value)
            if jar.is_file():
                with jar.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
                provenance.append(dict(path=str(jar),sha256=digest,bytes=jar.stat().st_size))
    (folder/'artifacts.json').write_text(json.dumps(provenance,indent=2)+'\n')
    fault_tolerance = None
    if name == 'fault-tolerance' and not test_class:
        fault_tolerance, mismatch = fault_tolerance_input(suite, inventory or {}, provenance)
        if mismatch:
            issues.append(dict(kind='ARTIFACT_MISMATCH', report='artifacts.json', message=mismatch))
    metrics_evidence = {}
    if name == 'metrics-api' and not test_class:
        metrics_evidence, metrics_issues = metrics_api_evidence(suite, inventory or {}, provenance, cases)
        issues.extend(metrics_issues)
    text=log.read_text(encoding='utf-8',errors='replace')
    if timed_out: status='TIMED_OUT'
    elif not cases: status='BLOCKED_NO_RESULTS'
    elif code or any(issue['kind'] != 'TEST_SKIPPED' for issue in issues): status='FAILED'
    elif counts['skipped']:status='INCOMPLETE_SKIPS'
    else:status='PASSED_DIAGNOSTIC'
    if code or not cases:
        errors=[line for line in text.splitlines() if '[ERROR]' in line]
        issues.append(dict(id='BUILD-'+name,kind='BUILD_OR_RUN_FAILURE',message='\n'.join(errors[-16:]) or status,report='maven.log'))
    raw_files = []
    for path in [log, *sorted(reports.rglob('*'))]:
        if path.is_file():
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            raw_files.append(dict(path=path.relative_to(folder).as_posix(), sha256=digest))
    row=dict(id=name,status=status,exitCode=code or int(status != 'PASSED_DIAGNOSTIC'),
             mavenExitCode=None if timed_out else code,elapsedSeconds=round(time.monotonic()-start,2),
             counts=counts,command=command,cases=cases,issues=issues,rawFiles=raw_files,
             **metrics_evidence)
    if test_class: row['selectedClass']=test_class
    if fault_tolerance is not None:
        row['faultToleranceInput'] = fault_tolerance
    (folder/'result.json').write_text(json.dumps(row,indent=2)+'\n')
    print(test_class or name,status,counts,flush=True)
    return row


def record_suite_error(run, suite, row, error):
    folder = run / suite['id']
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / 'runner-error.log'
    log.write_text(traceback.format_exc(), encoding='utf-8')
    if row is None:
        row = dict(id=suite['id'], counts=dict(passed=0, failed=0, skipped=0),
                   cases=[], issues=[])
    row.update(status='FAILED' if row['cases'] else 'BLOCKED_NO_RESULTS', exitCode=1)
    row['issues'].append(dict(kind='RUNNER_ERROR', report=log.name,
                              message=f'{type(error).__name__}: {error}'))
    row.setdefault('rawFiles', []).append(dict(path=log.name,
                                               sha256=hashlib.sha256(log.read_bytes()).hexdigest()))
    (folder / 'result.json').write_text(json.dumps(row, indent=2) + '\n', encoding='utf-8')
    return row


def write_run_summary(run, suites, rows, omitted=(), stackwalker_diagnostic=False):
    required = Counter(suite['id'] for suite in suites)
    observed = Counter(row['id'] for row in rows)
    complete = bool(required) and required == observed
    accepted = complete and all(
        row['status'] == 'PASSED_DIAGNOSTIC' and row['exitCode'] == 0 and not row['issues']
        and row['counts']['passed'] == len(row['cases']) > 0
        and row['counts']['failed'] == row['counts']['skipped'] == 0
        and all(case['status'] == 'passed' for case in row['cases'])
        for row in rows
    )
    (run / 'summary.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    verdict = 'PASS' if accepted else 'BLOCKED'
    lines = ['# TCK run', '', f'**Selected suite gate: {verdict}**', '',
             f'Required suite results: {sum(required.values())}. Recorded suite results: {len(rows)}.', '']
    if not required:
        lines += ['No suites were selected.', '']
    for label, difference in [('Missing suite results', required - observed),
                              ('Unexpected or duplicate suite results', observed - required)]:
        if difference:
            lines += [f'{label}: ' + ', '.join(sorted(difference.elements())), '']
    if omitted:
        lines += ['Plain Guiced diagnostic. Omitted without `--with-cdi`: ' + ', '.join(omitted), '']
    if stackwalker_diagnostic:
        lines += ['Core Profile used a locally corrected StackWalker helper. These results are diagnostic only.', '']
    lines += ['| Suite | Status | Expected invocations | Reported invocations | Passed | Failed | Skipped |',
              '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for row in rows:
        selection = row.get('selection', {})
        counts = row['counts']
        lines.append(f"| {row['id']} | {row['status']} | {selection.get('expected', '—')} | "
                     f"{len(row['cases'])} | {counts['passed']} | {counts['failed']} | {counts['skipped']} |")
    for row in rows:
        if row.get('applicability'):
            lines += ['', f"Applicability dispositions for {row['id']} (not executed, never counted as passes):", '',
                      '| Class | Disposition | Group | Methods | Reason |', '| --- | --- | --- | ---: | --- |']
            lines += [f"| {e['class']} | {e['disposition']} | {e['group']} | {e['methods']} | {e['reason']} |"
                      for e in row['applicability']]
    lines += ['', '`PASSED_DIAGNOSTIC` carries no certification credit.', '',
              'Per-test records, failure signatures, commands and raw XML/logs are retained with the run evidence.', '']
    summary = '\n'.join(lines)
    (run / 'SUMMARY.md').write_text(summary, encoding='utf-8')
    if step_summary := os.environ.get('GITHUB_STEP_SUMMARY'):
        with Path(step_summary).open('a', encoding='utf-8') as stream:
            stream.write('\n' + summary)
    return int(not accepted)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--suite',action='append');parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--timeout',type=int,default=1800);parser.add_argument('--run-id');parser.add_argument('--port-base',type=int,default=18080)
    parser.add_argument('--isolate-suite',action='append',default=[])
    parser.add_argument('--class-timeout',type=int,default=240);parser.add_argument('--class-jobs',type=int,default=2)
    parser.add_argument('--with-cdi', action='store_true', help='Include CDI suites and add the bridge to component test runtimes')
    parser.add_argument('--jvm-args-file',type=Path)
    parser.add_argument('--core-profile-stackwalker-diagnostic', action='store_true',
                        help='run the full Core integration selection with the local StackWalker helper correction')
    args=parser.parse_args()
    if args.jvm_args_file:
        args.jvm_args_file=args.jvm_args_file.resolve(strict=True)
    matrix=json.loads((ROOT/'matrix.json').read_text());suites=matrix['suites']
    if args.suite:
        unknown=set(args.suite)-{r['id'] for r in suites}
        if unknown:parser.error('Unknown suites: '+','.join(sorted(unknown)))
    suites=select_suites(suites,args.suite,args.with_cdi)
    if args.jvm_args_file:
        try:
            check_launch_graph(args.jvm_args_file, suites)
        except ValueError as error:
            parser.error(str(error))
    omitted=sorted(CDI_SUITES) if not args.suite and not args.with_cdi else []
    if omitted:
        print('Plain Guiced diagnostic. Not run without --with-cdi: ' + ', '.join(omitted), flush=True)
    if min(args.jobs,args.timeout,args.class_timeout,args.class_jobs)<1:parser.error('jobs and timeout must be positive')
    if set(args.isolate_suite)-{s['id'] for s in suites}:parser.error('Isolation suite must be in the selected matrix')
    if args.jvm_args_file and 'jakarta-rest' in args.isolate_suite:
        parser.error('The Jakarta REST Core Profile selector requires the upstream suite engine')
    if args.core_profile_stackwalker_diagnostic and (args.suite != ['core-profile'] or not args.jvm_args_file):
        parser.error('--core-profile-stackwalker-diagnostic requires --suite core-profile and JPMS JVM arguments')
    from run_classes import execute_classes, selection_candidates
    inventories={r['id']:r for r in json.loads((ROOT/'reports/inventory.json').read_text())}
    ports={};next_port=args.port_base
    for suite in suites:
        ports[suite['id']]=next_port
        next_port+=len(selection_candidates(suite,inventories[suite['id']])) if suite['id'] in args.isolate_suite else 1
    if args.port_base<1024 or next_port>65535:parser.error('Invalid port range')
    run_id=args.run_id or datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    if Path(run_id).name!=run_id or run_id in ('.','..'):parser.error('run-id must be a directory name')
    run=ROOT/'target/runs'/run_id;run.mkdir(parents=True,exist_ok=False)
    core_input = None
    if any(suite['id'] == 'core-profile' for suite in suites):
        inventory = inventories['core-profile']
        coordinate = inventory['coordinate']
        _, artifact, version = coordinate.split(':')
        core_input = dict(mode='official', coordinate=coordinate, filename=f'{artifact}-{version}.jar',
                          sha256=inventory['sha256'])
        if args.core_profile_stackwalker_diagnostic:
            core_input = core_profile_stackwalker.prepare(run / 'stackwalker-diagnostic', inventory['sha256'])
            suites = [dict(suites[0], stackwalkerDiagnostic=True)]
        core_input['officialCoordinate'] = coordinate
    metadata=dict(matrix=matrix,withCdi=args.with_cdi,omittedCdiSuites=omitted,startedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  gitHead=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                  gitStatus=subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True),
                  java=subprocess.run(['java','-version'],capture_output=True,text=True).stderr,
                  maven=subprocess.run([MAVEN,'-version'],capture_output=True,text=True).stdout,
                  matrixSha256=hashlib.sha256((ROOT/'matrix.json').read_bytes()).hexdigest(),
                  isolatedSuites=args.isolate_suite,classTimeoutSeconds=args.class_timeout,classJobs=args.class_jobs,
                  coreProfileInput=core_input,
                  jvmArgumentsFile=str(args.jvm_args_file) if args.jvm_args_file else None,
                  jvmArgumentsSha256=hashlib.sha256(args.jvm_args_file.read_bytes()).hexdigest() if args.jvm_args_file else None)
    (run/'environment.json').write_text(json.dumps(metadata,indent=2)+'\n')
    with rest_client_fixtures(suites, args.jvm_args_file, run), concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures=[pool.submit(execute_classes,suite,run,args.class_timeout,ports[suite['id']],args.class_jobs,args.jvm_args_file)
                 if suite['id'] in args.isolate_suite else pool.submit(
                     execute, suite, run, args.timeout, ports[suite['id']],
                     jvm_args_file=args.jvm_args_file, inventory=inventories.get(suite['id'])) for suite in suites]
    rows = []
    for suite, future in zip(suites, futures, strict=True):
        row = None
        try:
            row = future.result()
            if row['id'] == 'jakarta-rest' and args.jvm_args_file:
                reconcile_rest(row, run / 'jakarta-rest', inventories['jakarta-rest'], args.jvm_args_file, suite)
            if row['id'] == 'jakarta-inject':
                reconcile_inject(row, run / 'jakarta-inject', inventories['jakarta-inject'], suite['factory'])
            if row['id'] == 'core-profile':
                selection = core_profile_selection(row['cases'], inventories['core-profile'])
                row['selection'] = selection
                row['coreProfileInput'] = core_input
                artifacts = run / 'core-profile/artifacts.json'
                if artifacts.is_file() and not core_profile_artifacts_match(json.loads(artifacts.read_text()), core_input):
                    row['issues'].append(dict(kind='ARTIFACT_MISMATCH', message='Core Profile integration artifact does not match the run input'))
                if selection['missing'] or selection['unexpected']:
                    row['issues'].append(dict(kind='TEST_SELECTION_MISMATCH', message='The reported invocations differ from the pinned integration selection'))
                if row['issues'] and row['status'] == 'PASSED_DIAGNOSTIC':
                    row.update(status='FAILED', exitCode=1)
                result_path = run / 'core-profile/result.json'
                result_path.write_text(json.dumps(row, indent=2) + '\n')
        except Exception as error:
            row = record_suite_error(run, suite, row, error)
        rows.append(row)
    exit_code = write_run_summary(run, suites, rows, omitted, args.core_profile_stackwalker_diagnostic)
    print('Results:', run, flush=True)
    return exit_code

if __name__=='__main__':raise SystemExit(main())

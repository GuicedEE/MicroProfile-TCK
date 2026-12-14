"""Keep a durable, explicit composite baseline without copying upstream binaries into Git."""
import argparse
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def finding_signature(issue):
    source_id = issue.get('id', '')
    if source_id.startswith('TCK-'):
        return source_id
    evidence = json.dumps([issue['kind'], issue['message']], ensure_ascii=True)
    return 'EVIDENCE-' + hashlib.sha256(evidence.encode('ascii')).hexdigest()[:16]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', action='append', required=True,
                        help='Run ID to import, in order from oldest to newest')
    parser.add_argument('--output')
    parser.add_argument('--previous', type=Path, help='Preserved baseline directory to link by test failure signature')
    args = parser.parse_args(argv)
    if args.previous and not args.output:
        parser.error('--previous requires a separate --output directory')
    out = (ROOT / (args.output or 'reports/baseline-2026-10-23')).resolve()
    prior_occurrences = {}
    previous_link = None
    if args.previous:
        previous = (ROOT / args.previous).resolve()
        if out == previous:
            parser.error('--output and --previous must be different directories')
        for finding in json.loads((previous / 'findings.json').read_text()):
            if finding['id'].startswith('TCK-'):
                for occurrence in finding['occurrences']:
                    key = (occurrence['suite'], finding['id'])
                    prior_occurrences.setdefault(key, []).append(occurrence)
        previous_readme = previous / 'README.md'
        if previous_readme.anchor == out.anchor:
            previous_link = Path(os.path.relpath(previous_readme, out)).as_posix()
        else:
            previous_link = previous_readme.as_uri()
    matrix=json.loads((ROOT/'matrix.json').read_text());inventories={r['id']:r for r in json.loads((ROOT/'reports/inventory.json').read_text())}
    chosen={}
    for run_name in args.run:
        if not run_name or Path(run_name).name != run_name or run_name in ('.', '..'):
            parser.error('Run ID must be a directory name')
        directory = ROOT / 'target/runs' / run_name
        results = sorted(directory.glob('*/result.json'))
        if not results:
            parser.error(f'No suite results found for run {run_name}')
        for path in results:
            result = json.loads(path.read_text())
            result['run'] = run_name
            chosen[result['id']] = result
    missing={r['id'] for r in matrix['suites']}-set(chosen)
    if missing:raise ValueError('No completed run record for: '+', '.join(sorted(missing)))
    out.mkdir(parents=True, exist_ok=True)
    summaries=[];findings={};cases=[];provenance=[]
    for suite in matrix['suites']:
        r=chosen[suite['id']];inventory=inventories[suite['id']]
        observed={c['classname'] for c in r['cases']}
        candidates={c['name'] for c in inventory['candidateClasses']}
        row={k:r[k] for k in ['id','run','status','exitCode','elapsedSeconds','counts']}
        for key in ['executionMode','selectedClasses','classResults']:
            if key in r: row[key]=r[key]
        row['upstreamCandidateClasses']=len(candidates)
        row['unobservedCandidateClasses']=sorted(candidates-observed)
        row['selection']=suite.get('officialSelection') or suite.get('factory') or suite.get('signature') or 'All inventoried concrete test classes'
        row['coverageNote']='Unobserved classes are not counted as passed; factories and official CDI Lite groups change the execution set.'
        raw = ROOT / 'target/runs' / r['run'] / r['id']
        if 'selection' in r:
            row['selectionEvidence'] = r['selection']
        manifest = raw / 'selection.json'
        if r['id'] == 'cdi-lite' and manifest.is_file():
            selection = json.loads(manifest.read_text())
            row['cdiSelection'] = dict(selectedMethods=len(selection['selectedMethods']),
                                       excludedMethods=selection['excludedMethods'],
                                       exclusionSource=selection['exclusionSource'], manifest=manifest.name)
        summaries.append(row)
        for case in r['cases']:
            cases.append(dict(suite=r['id'], run=r['run'], **case))
        for issue in r['issues']:
            signature = finding_signature(issue)
            key = (r['id'], signature)
            if key not in findings:
                findings[key] = dict(id=signature, suite=r['id'], state='OPEN', kind=issue['kind'],
                                     message=issue['message'], occurrences=[],
                                     previousOccurrences=prior_occurrences.get(key, []))
            report = issue.get('report') or 'result.json'
            findings[key]['occurrences'].append(dict(suite=r['id'], run=r['run'], test=issue.get('test'),
                                                     report=report, sourceId=issue.get('id')))
        provenance.append(dict(suite=r['id'],run=r['run'],command=r['command'],
                               rawFiles=[dict(path=str(p.relative_to(ROOT)).replace('\\','/'),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                                         for p in sorted(raw.rglob('*')) if p.is_file() and p.suffix in ['.xml','.log','.json','.dump','.dumpstream','.txt']]))
    environments={name:json.loads((ROOT/'target/runs'/name/'environment.json').read_text()) for name in sorted({r['run'] for r in summaries})}
    (out/'environments.json').write_text(json.dumps(environments,indent=2)+'\n')
    (out/'summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
    (out/'findings.json').write_text(json.dumps(list(findings.values()),indent=2)+'\n')
    (out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    (out/'cases.jsonl').write_text(''.join(json.dumps(c)+'\n' for c in cases))
    for source in ['matrix.json','reports/inventory.json']:
        (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
    lines = ['# TCK diagnostic baseline', '',
             'Each suite uses the last supplied run that contains its result. Raw test counts include lifecycle and configuration entries emitted by upstream test engines.', '']
    if previous_link:
        lines += [f'[Previous baseline]({previous_link}) contains its original run IDs and evidence. Current findings include earlier occurrences when the suite and test failure signature match.', '']
    lines += ['| Suite | Run | Status | Passed | Failed | Skipped |',
              '| --- | --- | --- | ---: | ---: | ---: |']
    for row in summaries:
        lines.append(f"| {row['id']} | {row['run']} | {row['status']} | {row['counts']['passed']} | {row['counts']['failed']} | {row['counts']['skipped']} |")
    lines+=['','## Tracking records','',
            '- [Per-test records](cases.jsonl): every reported test/lifecycle result.',
            '- [Open findings](findings.json): failure signatures and affected tests; no failures have been waived.',
            '- [Coverage](summary.json): unobserved classes, factory/group selections, status and run provenance.',
            '- [Upstream inventory](inventory.json): artifact coordinates, checksums and annotated methods.',
            '- [Evidence hashes](provenance.json): exact commands and hashes of raw reports retained under `target/runs/`.',
            '- [Run environments](environments.json): Java, Maven, matrix and working-tree state captured when each run began.',
            '- [Work register](../WORK_REGISTER.md): shared harness and runtime investigation items.','',
            'All results are diagnostic. The embedded adapter has deployment-isolation limitations; blocked, skipped and unobserved tests prevent a compatibility claim.','']
    interventions=[]
    for row in summaries:
        raw=ROOT/'target/runs'/row['run']/row['id']
        for note in sorted(raw.glob('*-timeout.txt')):
            interventions.append(f"- {row['id']}: {note.read_text().strip()}")
    if interventions: lines+=['## Run interventions','']+interventions+['']
    (out/'README.md').write_text('\n'.join(lines))
    print(len(summaries),'suites;',len(cases),'reported entries;',len(findings),'open failure signatures')

if __name__=='__main__':main()

"""Record the per-method ledger of a run from its result.json, and compare the ledgers of two runs.

The ledger is one `class#method<TAB>status` line per recorded invocation, sorted, so two lanes can be compared with a
diff. `--providers` also fills `perClass` of a committed report with the count per class and status.
"""
import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path


def load_ledger(result):
    """Maps `class#method` to its status. A class-level record has an empty method name, as in the Surefire report."""
    data = json.loads(Path(result).read_text(encoding='utf-8'))
    ledger, duplicates = {}, []
    for case in data['cases']:
        key = f"{case['classname']}#{case['name']}"
        if key in ledger:
            duplicates.append(key)
        ledger[key] = case['status']
    if duplicates:
        raise ValueError(f'{len(duplicates)} invocations are recorded more than once, first {duplicates[0]}')
    return ledger


def ledger_text(ledger):
    return ''.join(f'{key}\t{status}\n' for key, status in sorted(ledger.items()))


def per_class(ledger):
    classes = collections.defaultdict(collections.Counter)
    for key, status in ledger.items():
        classes[key.split('#', 1)[0]][status] += 1
    return {name: dict(sorted(counts.items())) for name, counts in sorted(classes.items())}


def compare(first, second):
    """Methods only one run records, and methods whose status differs."""
    return {'onlyInFirst': sorted(first.keys() - second.keys()), 'onlyInSecond': sorted(second.keys() - first.keys()),
            'different': sorted(key for key in first.keys() & second.keys() if first[key] != second[key])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path, help='target/runs/<run-id>/<suite>/result.json')
    parser.add_argument('--out', type=Path, help='Write the sorted ledger here')
    parser.add_argument('--providers', type=Path, help='A committed report whose perClass is filled from the ledger')
    parser.add_argument('--compare', type=Path, help='The result.json of another run to compare per method')
    args = parser.parse_args()
    ledger = load_ledger(args.result)
    text = ledger_text(ledger)
    print(f'{len(ledger)} invocations, sha256 {hashlib.sha256(text.encode("utf-8")).hexdigest()}',
          dict(sorted(collections.Counter(ledger.values()).items())))
    if args.out:
        args.out.write_text(text, encoding='utf-8', newline='\n')
    if args.providers:
        report = json.loads(args.providers.read_text(encoding='utf-8'))
        report['perClass'] = per_class(ledger)
        args.providers.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
    if args.compare:
        difference = compare(ledger, load_ledger(args.compare))
        print({name: len(keys) for name, keys in difference.items()})
        for name, keys in difference.items():
            for key in keys[:20]:
                print(f'  {name}: {key}')
        return 1 if any(difference.values()) else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())

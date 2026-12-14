"""Verify the pinned release inputs. Keep legacy Jakarta checks distinct from current signatures."""
import hashlib
import json
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from prepare_core import ROOT, URL, SHA256, INJECT_URL, INJECT_DISTRIBUTION_SHA256

JAKARTA = '0EBE2237AC8194941AD654C3E1C20D29AAAAC46C'
MP = 'FEE97C6B44364F385E419CE22733B6177E5CD6D5'
JSONP = 'D58760A74BFDE983E890B455005B27E7CA8E530D'


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def verify(home, folder, name, url, path, digest, key):
    if hashlib.file_digest(path.open('rb'), 'sha256').hexdigest() != digest:
        raise ValueError(f'{name} archive changed')
    legacy = key == JAKARTA
    signature = folder / (name + '.sig')
    signature.write_bytes(fetch(url + ('.sig' if legacy else '.asc')))
    gpg = ['gpg', '--batch', '--no-options', '--homedir', home]
    public = folder / (key + '.asc')
    if not public.exists():
        public.write_bytes(fetch('https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x' + key))
        subprocess.run(gpg + ['--import', str(public)], check=True)
    # Historical SHA-1 signatures only on the two SHA-256-pinned 2022 archives.
    args = ['--allow-weak-digest-algos'] if legacy else []
    output = subprocess.run(gpg + args + ['--status-fd=1', '--verify', str(signature), str(path)],
                            stdout=subprocess.PIPE, text=True, check=True).stdout
    (folder / (name + '.status')).write_text(output)
    [valid] = [line.split() for line in output.splitlines() if line.startswith('[GNUPG:] VALIDSIG ')]
    if valid[-1] != key or any(code in output for code in ('REVKEYSIG', 'BADSIG', 'ERRSIG', 'EXPSIG')):
        raise ValueError(f'{name} invalid signer')
    if legacy:
        if not valid[3].startswith('2022-') or not valid[2].endswith('ABE05725E77C2B44'):
            raise ValueError('Unexpected archived Jakarta signature')
    elif 'EXPKEYSIG' in output or valid[9] not in ('8', '9', '10'):
        raise ValueError('Expired or weak current signature')
    return dict(input=name, url=url, sha256=digest, primary=key, signer=valid[2], signed=valid[3],
                digestAlgorithm=valid[9], expiredKey='EXPKEYSIG' in output, historicalOnly=legacy)


def main():
    folder = ROOT / 'target/harness-proof'
    folder.mkdir(exist_ok=True, parents=True)
    inputs = [('core', URL, ROOT/'target/core-profile/distribution.zip', SHA256, JAKARTA),
              ('inject', INJECT_URL, ROOT/'target/jakarta-inject/distribution.zip', INJECT_DISTRIBUTION_SHA256, JAKARTA)]
    for row in json.loads((ROOT/'reports/inventory.json').read_text()):
        if row['id'] in ('config', 'jsonp'):
            path = ROOT/'target/upstream'/row['url'].split('/maven2/')[1]
            inputs.append((row['id'], row['url'], path, row['sha256'], MP if row['id']=='config' else JSONP))
    with tempfile.TemporaryDirectory() as home:
        results = [verify(home, folder, *entry) for entry in inputs]
    (folder/'signatures.json').write_text(json.dumps(results, indent=2))
    print(json.dumps(results))


if __name__ == '__main__':
    main()

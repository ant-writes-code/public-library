"""Check locally reachable versions for common secrets. Never print matched values."""
from collections import Counter
import gzip
from pathlib import Path
import re
from subprocess import check_output, Popen, PIPE

root = Path(__file__).resolve().parents[2]
def git(*args):
    return check_output(['git', *args], cwd=root)

patterns = {
    'private key': rb'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----',
    'service token': rb'\b(?:gh[pousr]_[0-9A-Za-z]{36,}|github_pat_\w{50,}|AKIA[A-Z0-9]{16}|xox[baprs]-[A-Za-z0-9-]{20,}|sk-[A-Za-z0-9_\-]{40,})\b',
    'credential in URL': rb'https?://[^/\s:@]{1,90}:[^\s/@]{6,150}@',
    'assigned secret': rb'''(?i)\b(?:api[_-]?key|client[_-]?secret|password|access_token)\b["']?\s*[:=]\s*["'][a-z0-9_/+=.-]{16,}["']''',
}
rules = {name: re.compile(regex) for name,regex in patterns.items()}
def inspect(path, payload):
    if path.endswith('.gz'):
        payload = gzip.decompress(payload)
    for name, pattern in rules.items():
        if pattern.search(payload):
            print('Review',name,'in',path)
            yield name

if __name__ == '__main__':
    versions = {}
    for line in git('rev-list','--objects','--all').decode().splitlines():
        oid, _, path = line.partition(' ')
        versions[oid] = path
    hits = Counter()
    count = 0
    with Popen(['git','cat-file','--batch'],cwd=root,stdin=PIPE,stdout=PIPE) as proc:
        for oid, path in versions.items():
            proc.stdin.write(oid.encode()+b'\n')
            proc.stdin.flush()
            _, kind, size = proc.stdout.readline().split()
            payload=proc.stdout.read(int(size))
            proc.stdout.read(1)
            if kind in (b'blob',b'commit'):
                count += 1
                hits.update(inspect(path or oid[:9],payload))
        proc.stdin.close()
    identities = git('log','--all','--format=%ae%n%ce').splitlines()
    personal = {m for m in identities if not m.endswith((b'@users.noreply.github.com',b'@github.com'))}
    print(f"Checked {count} file versions and commits. Non-GitHub author/committer addresses: {len(personal)}. Matches: {sum(hits.values())}.")
    if hits:
        raise SystemExit(1)

"""Run the browser suites against one exact HTML, never a development server."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys

actions = os.environ.get("GITHUB_ACTIONS") == "true"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("html", type=Path)
parser.add_argument("--jobs", type=int, choices=[1, 2], default=2 if actions else 1)
parser.add_argument("--file", action="store_true", help="Use file:// for the smoke test if allowed by browser policy")
args = parser.parse_args()
html = args.html.resolve(strict=True)
tests = sorted((Path(__file__).resolve().parents[1] / 'portable').glob('test_*.py'))


def run(path):
    cmd = [sys.executable, str(path), str(html)]
    if path.name == 'test_browser.py' and not args.file:
        cmd.append('--in-memory')
    print('Running', path.name, flush=True)
    if not actions:
        return subprocess.run(cmd).returncode
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace")
    print(result.stdout, end="", flush=True)
    if result.returncode:
        # Pin the failure to the last test-code frame, even if the runner log
        # expires. Keep page content, exception text and local paths out of annotations.
        frames = re.findall(r'File "[^"\n]*/' + re.escape(path.name) + r'", line (\d+)', result.stdout)
        line = frames[-1] if frames else "1"
        kind = next((name for name in ("TimeoutError", "AssertionError", "net::ERR_", "TargetClosedError")
                     if name in result.stdout), "Browser check failed")
        print(f"::error file=portable/{path.name},line={line}::{path.name} line {line} ({kind})", flush=True)
    return result.returncode


with ThreadPoolExecutor(max_workers=args.jobs) as pool:
    failed = [p.name for p, status in zip(tests, pool.map(run, tests)) if status]
if not tests or failed:
    raise SystemExit(f"Browser checks failed: {failed}")
print(f"All {len(tests)} browser suites passed.")

#!/usr/bin/env bash
# Pre-push verification gate: runs bash/JS syntax checks and the entire Python test suite
# in parallel before any push to GitHub. Prevents broken CI runs and failure emails.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PY="/var/www/quantum_saas/.venv/bin/python3"
if [ ! -x "$PY" ]; then
  PY="$(command -v python3)"
fi

echo "[verify] 1/3 Checking shell script syntax..."
for file in deploy/*.sh; do
  [ -f "$file" ] && bash -n "$file"
done

echo "[verify] 2/3 Checking JavaScript syntax..."
if command -v node >/dev/null 2>&1; then
  while IFS= read -r -d '' file; do
    node --check "$file"
  done < <(find static cli wordpress-plugin -name '*.js' -print0 2>/dev/null)
fi

echo "[verify] 3/3 Running full Python test suite (parallel)..."
"$PY" - <<'PY'
import concurrent.futures, glob, os, subprocess, sys

root = os.getcwd()
py = sys.executable
files = sorted(glob.glob(os.path.join(root, "tests", "test_*.py")))
if not files:
    sys.exit("No tests found!")

def run_one(path):
    mod = "tests." + os.path.basename(path)[:-3]
    env = dict(os.environ)
    env["WEASYPRINT_BIN"] = "/nonexistent/weasyprint"
    p = subprocess.run([py, "-B", "-m", "unittest", mod], cwd=root, env=env, capture_output=True, text=True, timeout=180)
    return mod, p.returncode, p.stderr + "\n" + p.stdout

failed = []
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for mod, rc, out in ex.map(run_one, files):
        if rc != 0:
            failed.append((mod, out))

if failed:
    print(f"\n[verify] FAILED {len(failed)}/{len(files)} test modules:")
    for mod, out in failed:
        print(f"\n--- {mod} ---")
        print(out[-1500:])
    sys.exit(1)

print(f"[verify] ALL {len(files)}/{len(files)} test modules PASSED.")
PY

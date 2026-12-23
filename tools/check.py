"""One-command check: every test file under tests/ and batches.py lint, side by side. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]

tests = sorted((ROOT / "tests").glob("test_*.py"))
assert tests, "no tests found"
steps = [[*PY, "tools/batches.py", "lint"]] + [[*PY, "-m", "pytest", "-q", str(t.relative_to(ROOT))] for t in tests]
runs = [(cmd, subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)) for cmd in steps]
failed = []
for cmd, run in runs:
    out = run.communicate()[0].decode("utf-8", "replace").strip()
    print(f"{' '.join(cmd[3:])}: {out if run.returncode else out.splitlines()[-1] if out else ''}")
    if run.returncode:
        failed.append(" ".join(cmd[3:]))
if failed:
    sys.exit(f"FAILED: {', '.join(failed)}")
print("check ok")

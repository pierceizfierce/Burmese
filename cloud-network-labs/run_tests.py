"""Run the offline Python diagnostic suite; never connect to live infrastructure."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
LABS = sorted(ROOT.glob("*/*/test_diagnose.py"))

def main():
    # A missing or incomplete catalog should fail CI, not report false success.
    if len(LABS) < 60:
        print(f"Expected at least 60 labs, found {len(LABS)}", file=sys.stderr)
        return 1
    failures = []
    cases = 0
    for test in LABS:
        lab = test.parent
        # Separate process per lab prevents conflicting diagnose.py imports.
        commands = [
            ([sys.executable, "-B", "-m", "unittest", "-q"], 0),
            ([sys.executable, "-B", "diagnose.py", "healthy.json"], 0),
            ([sys.executable, "-B", "diagnose.py", "unhealthy.json"], 1),
        ]
        for command, expected in commands:
            cases += 1
            try:
                result = subprocess.run(command, cwd=lab, capture_output=True,
                                        text=True, timeout=60, check=False)
            except (OSError, subprocess.TimeoutExpired) as exc:
                failures.append(f"{lab.name}: {type(exc).__name__}")
                continue
            if result.returncode != expected:
                failures.append(f"{lab.name}: unexpected exit {result.returncode} "
                                f"(expected {expected})\n{result.stdout}{result.stderr}")
        print(f"Checked {lab.relative_to(ROOT)}", flush=True)
    print(f"Labs: {len(LABS)}; commands: {cases}; unexpected failures: {len(failures)}")
    for message in failures:
        print(message, file=sys.stderr)
    return int(bool(failures))

if __name__ == "__main__":
    raise SystemExit(main())

"""Run all G6 regression checks with the same Humboldt as the OS build."""
from pathlib import Path
import os
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    executable = os.environ.get("HUMBOLDT")
    if not executable:
        raise SystemExit("Set HUMBOLDT to the path of the desktop Humboldt executable")
    env = dict(os.environ, HUMBOLDT=str(Path(executable).resolve()))
    failures = []
    for suite in ("work", "accounting", "desktop", "storage"):
        try:
            subprocess.run([sys.executable, HERE / (suite + ".py")],
                           cwd=ROOT, env=env, check=True, timeout=180)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            print(e, file=sys.stderr)
            failures.append(suite)
    if failures:
        raise SystemExit("G6 failed in " + ", ".join(failures))
    print("G6 host regression suites passed. Hardware and full OS checks are separate.")


if __name__ == "__main__":
    main()

"""Return fast local test feedback after Claude changes a lab source file."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    if not sys.stdin.isatty():
        try:
            payload = json.load(sys.stdin)
            path = payload["tool_input"]["file_path"]
            if not isinstance(path, str):
                return 0
            candidate = ROOT / path
            relative = candidate.resolve().relative_to(ROOT)
        except (KeyError, TypeError, ValueError, OSError, RuntimeError):
            return 0
        if not relative.parts or relative.parts[0] not in {"trace_lab", "tests", "fixtures"}:
            return 0
    try:
        check = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        print("Lab tests could not finish. Run python3 -m unittest discover -s tests.", file=sys.stderr)
        return 2
    if check.returncode:
        print("Lab tests failed after the edit; the edit itself was not undone.", file=sys.stderr)
        print((check.stdout + check.stderr)[-4000:], file=sys.stderr)
        return 2
    print("Agent Trace Lab tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

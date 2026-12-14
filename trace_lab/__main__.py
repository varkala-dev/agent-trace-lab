"""Command-line entry point: 0 clean, 1 findings, 2 input or usage error."""

import argparse
import sys
from pathlib import Path

from .audit import audit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit a synthetic agent trace (one JSON event per line).")
    parser.add_argument("trace", type=Path, help="Path to a UTF-8 .jsonl trace")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable report")
    args = parser.parse_args(argv)
    try:
        with args.trace.open(encoding="utf-8") as source:
            result = audit(source)
    except (OSError, UnicodeError):
        print("Input error: expected a readable UTF-8 trace file.", file=sys.stderr)
        return 2

    if args.json:
        print(result.as_json())
    else:
        status = "PASS" if result.ok else "FAIL"
        def count(value: int, label: str) -> str:
            return f"{value} {label}{'' if value == 1 else 's'}"

        print(" | ".join((status, count(result.events, "event"), count(result.runs, "run"),
                          count(len(result.findings), "finding"))))
        for finding in result.findings:
            print(f"line {finding.line}: {finding.code}")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

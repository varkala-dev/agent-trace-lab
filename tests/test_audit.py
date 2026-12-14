import json
import subprocess
import sys
import unittest
from pathlib import Path

from trace_lab.audit import audit

ROOT = Path(__file__).resolve().parents[1]


def event(kind, second, run="r1", action="a1"):
    return json.dumps({"run_id": run, "action_id": action, "event": kind, "at": f"2026-12-14T08:00:{second:02}Z"})


def codes(*rows):
    return [(f.line, f.code) for f in audit(rows).findings]


class AuditTests(unittest.TestCase):
    def test_clean_retry(self):
        result = audit([event(kind, i) for i, kind in enumerate([
            "approval_requested", "approved", "write_failed", "write_succeeded"
        ])])
        self.assertTrue(result.ok)
        self.assertEqual((result.events, result.runs), (4, 1))

    def test_unapproved_write(self):
        self.assertEqual(codes(event("write_succeeded", 0)), [(1, "write_without_approval")])

    def test_failed_write_requires_approval_as_well(self):
        self.assertEqual(codes(event("write_failed", 0)), [(1, "write_without_approval")])

    def test_approval_after_write_does_not_clear_finding(self):
        self.assertEqual(codes(event("write_succeeded", 0), event("approval_requested", 1),
                               event("approved", 2)), [(1, "write_without_approval")])

    def test_duplicate_write(self):
        self.assertEqual(codes(event("approval_requested", 0), event("approved", 1),
                               event("write_succeeded", 2), event("write_succeeded", 3)),
                         [(4, "write_after_success")])

    def test_approval_without_request_is_not_authorization(self):
        self.assertEqual(codes(event("approved", 0), event("write_succeeded", 1)),
                         [(1, "approval_without_request"), (2, "write_without_approval")])

    def test_approvals_do_not_cross_actions(self):
        self.assertEqual(codes(event("approval_requested", 0), event("approved", 1),
                               event("write_succeeded", 2, action="a2")), [(3, "write_without_approval")])

    def test_approvals_do_not_cross_runs(self):
        self.assertEqual(codes(event("approval_requested", 0), event("approved", 1),
                               event("write_succeeded", 0, run="r2")), [(3, "write_without_approval")])

    def test_out_of_order_approval_is_not_applied(self):
        self.assertEqual(codes(event("approval_requested", 2), event("approved", 1),
                               event("write_succeeded", 3)),
                         [(2, "out_of_order"), (3, "write_without_approval")])

    def test_invalid_rows_preserve_line_numbers(self):
        self.assertEqual(codes("", "[]", "not JSON", event("unknown", 2)),
                         [(2, "invalid_event"), (3, "invalid_event"), (4, "invalid_event")])

    def test_requires_aware_timestamp(self):
        self.assertEqual(codes(event("approved", 0).replace("00Z", "00")), [(1, "invalid_event")])

    def test_empty_file_is_not_a_pass(self):
        self.assertEqual(codes("", "  "), [(0, "empty_trace")])

    def test_duplicate_request_cannot_reset_state(self):
        self.assertEqual(codes(event("approval_requested", 0), event("approved", 1),
                               event("write_succeeded", 2), event("approval_requested", 3),
                               event("write_succeeded", 4)),
                         [(4, "duplicate_request"), (5, "write_after_success")])


class CommandTests(unittest.TestCase):
    def command(self, *args):
        return subprocess.run([sys.executable, "-m", "trace_lab", *args],
                              cwd=ROOT, check=False, text=True, capture_output=True)

    def test_clean_fixture(self):
        result = self.command("fixtures/clean.jsonl")
        self.assertEqual((result.returncode, result.stdout.strip()),
                         (0, "PASS | 4 events | 1 run | 0 findings"))

    def test_bad_fixture_json(self):
        result = self.command("fixtures/bad.jsonl", "--json")
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        self.assertFalse(data["ok"])
        self.assertEqual([(f["line"], f["code"]) for f in data["findings"]],
                         [(1, "write_without_approval"), (4, "write_after_success")])

    def test_missing_file_is_usage_error(self):
        self.assertEqual(self.command("fixtures/not-there.jsonl").returncode, 2)


if __name__ == "__main__":
    unittest.main()

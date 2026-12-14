"""Audit synthetic agent traces without importing an AI SDK or making network calls."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Iterable

KINDS = frozenset({"approval_requested", "approved", "write_failed", "write_succeeded"})


@dataclass(frozen=True)
class Event:
    run_id: str
    action_id: str
    kind: str
    at: datetime


@dataclass(frozen=True)
class Finding:
    line: int
    code: str
    run_id: str | None = None
    action_id: str | None = None


@dataclass
class ActionState:
    requested: bool = False
    approved: bool = False
    succeeded: bool = False


@dataclass
class Report:
    events: int = 0
    runs: int = 0
    findings: list[Finding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.findings

    def as_json(self) -> str:
        return json.dumps({"ok": self.ok, **asdict(self)}, indent=2)


def parse_event(line: str) -> Event:
    data = json.loads(line)
    if not isinstance(data, dict):
        raise ValueError("event must be an object")
    values = [data.get(key) for key in ("run_id", "action_id", "event", "at")]
    if any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError("required string is missing")
    run_id, action_id, kind, raw_time = values
    if kind not in KINDS:
        raise ValueError("unknown event")
    at = datetime.fromisoformat(raw_time)
    if at.utcoffset() is None:
        raise ValueError("timestamp must carry a UTC offset")
    return Event(run_id, action_id, kind, at)


def audit(lines: Iterable[str]) -> Report:
    """Read in file order. Never reorder an approval to make a write look valid."""
    report = Report()
    latest_by_run: dict[str, datetime] = {}
    actions: dict[tuple[str, str], ActionState] = {}

    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = parse_event(line)
        except (ValueError, OverflowError, RecursionError):
            report.findings.append(Finding(number, "invalid_event"))
            continue

        report.events += 1
        run, action = event.run_id, event.action_id
        previous = latest_by_run.get(run)
        if previous is not None and event.at < previous:
            report.findings.append(Finding(number, "out_of_order", run, action))
            # A reordered approval must not authorize future writes.
            continue
        latest_by_run[run] = event.at
        state = actions.setdefault((run, action), ActionState())

        if event.kind == "approval_requested":
            if state.requested:
                report.findings.append(Finding(number, "duplicate_request", run, action))
            state.requested = True
        elif event.kind == "approved":
            if not state.requested:
                report.findings.append(Finding(number, "approval_without_request", run, action))
            elif state.approved:
                report.findings.append(Finding(number, "duplicate_approval", run, action))
            else:
                state.approved = True
        else:
            if not state.approved:
                report.findings.append(Finding(number, "write_without_approval", run, action))
            if state.succeeded:
                report.findings.append(Finding(number, "write_after_success", run, action))
            if event.kind == "write_succeeded":
                state.succeeded = True

    report.runs = len(latest_by_run)
    if not report.events and not report.findings:
        report.findings.append(Finding(0, "empty_trace"))
    return report

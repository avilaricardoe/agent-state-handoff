"""Reference implementation of the agent state handoff protocol.

No dependencies. See protocol.md for the rules this encodes.

Typical run:

    state = load_state(STATE_PATH)
    status = check_handoff(state, expected_date="2026-12-01")
    # status is one of: "ok", "died_midway", "missed_runs", "first_run"
    # branch on it, verify claims if needed, then:

    state = begin_run(STATE_PATH, state, run_date="2026-12-02")
    # ... do the work ...
    finish_run(STATE_PATH, state)
"""

import json
import os
import tempfile
from datetime import datetime, timezone


def load_state(path):
    """Return the state dict, or None when no state file exists yet."""
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def check_handoff(state, expected_date):
    """Classify what the previous run left behind.

    expected_date is the ISO date the schedule says should have run last.
    """
    if state is None:
        return "first_run"
    if state.get("run_date") != expected_date:
        return "missed_runs"
    if not state.get("completed_at"):
        # begin_run nulls the sentinel, so null here means the run
        # that set run_date never reached finish_run.
        return "died_midway"
    return "ok"


def begin_run(path, state, run_date, agent=None):
    """Mark the new run as started: new date, sentinel cleared.

    Saving immediately means a crash during the work is visible
    to the next run as died_midway rather than as a clean finish.
    """
    if state is None:
        state = {"agent": agent or "unnamed", "counters": {}, "last_outputs": {}}
    state["run_date"] = run_date
    state["completed_at"] = None
    save_state(path, state)
    return state


def finish_run(path, state):
    """Set the sentinel and persist. Call this last, after all side effects."""
    state["completed_at"] = datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S%z"
    )
    save_state(path, state)
    return state


def save_state(path, state):
    """Atomic write: temp file in the same directory, then rename."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

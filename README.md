# Agent State Handoff

A file-based state protocol for unattended AI agents that run on a schedule.

A scheduled agent is amnesiac. Every run starts from nothing, and the interesting failures live in the gap between runs: the Tuesday run silently died, the Wednesday run assumed Tuesday happened, and by Friday the streak counter is fiction and the daily report has quietly skipped two days of real events. Nobody notices for a week because every individual run looked fine.

This protocol fixes the gap with one small state file per agent and a handful of rules about how runs read and write it. I run it across a fleet of scheduled agents on a home server: a morning brief that reads inbox and calendar, market watchers, weekly posters. The pattern is the same for anything that runs unattended on a schedule.

## The idea

Each agent owns one JSON state file. Every run:

1. Reads the state file before doing anything.
2. Checks the run date: if the previous expected run is missing, branch into catch-up instead of assuming continuity.
3. Checks the sentinel: a field the previous run wrote only after everything succeeded. Stale sentinel means the last run died partway, so its claims cannot be trusted.
4. Verifies claims against the owning system before building on them. The state file saying "posted" is a claim; the platform's record of the post is a fact.
5. Writes state atomically, and writes the sentinel last.

The full rules: [protocol.md](protocol.md). A reference implementation in about 80 lines of Python with no dependencies: [example/agent_state.py](example/agent_state.py), with a sample state file in [example/state.json](example/state.json).

## Why a file and not a database

Because you will debug this at 7 am when the brief did not arrive, and `cat state.json` answers in two seconds. A scheduled agent has exactly one writer, itself, so file locking is a non-problem and a database adds a dependency that can itself be the thing that failed. Use the simplest state that survives a reboot.

## Related

- [ai-incident-taxonomy](https://github.com/avilaricardoe/ai-incident-taxonomy): what to watch for once agents touch the real world.

Maintained by Ricardo Avila. I work as an AI delivery lead and senior TPM in Austin, TX; more at [512ai.co](https://512ai.co).

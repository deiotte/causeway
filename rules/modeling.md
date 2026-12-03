---
description: Editing a governed engineering model, by hand, by a tool or by an AI agent
globs: ["**/*.sysml", "**/*.kerml", "**/*.mdzip", "**/*.xmi", "baselines/**", "changes/**"]
---

# Engineering models

A governed model is the version of record for a design (ADR 0073). An AI agent's
edit to it is not deterministic, and nothing here pretends it is. What can be
deterministic is everything around the edit: the bytes it started from, what it was
asked to do, what it was allowed to touch, what checked the result, and whose merge
approved it. These rules are that floor. They apply to a person and a tool too; an
agent is simply the one most likely to break them without noticing.

## Before the edit

- **Start from the latest published baseline, and say so.** `python3
  tools/baseline.py verify <file>` answers CURRENT before you change anything. An
  edit that begins from a superseded copy is the failure the whole version of
  record exists to catch, and the gate reports it.
- **Know which files are governed.** `baselines/governed.json` lists them. A
  change to any of them carries a change record in the same pull request.

## The edit

- **Never edit a published baseline**: `baselines/<ID>.json`, its `.sig`, or a
  line of `baselines/PUBLISHED`. A later baseline supersedes it instead.
- **Never invent a requirement ID.** A requirement's short name (`<'VR-1'>`) is
  cited by ADRs, change records and tests. A new requirement gets an ID from
  whoever owns the requirement set; a renumbered one breaks every citation at once.
- **Never delete or weaken a verification to close the thread.** If a
  requirement is not verified, `trace-closure` says so, and the honest answers are
  a verification or a dated exclusion naming that requirement. Removing a `verify`
  to make the check pass is the modeling form of deleting a failing test.
- **Change only what the task names.** A reformat, a reordering or a "tidy" of
  untouched elements makes the diff unreadable and the review meaningless. If a
  file needs reformatting, that is its own change with its own record.
- **Rebuild a derived output with its declared command, never by hand.** An
  export, report or document generated from the model is listed under `derived`
  in `governed.json`, and `python3 tools/baseline.py reproduce` must rebuild it
  byte for byte from what is committed.

## The record

- **One change record per change**, from `templates/model-change-record.md`,
  listing every governed file touched, deletions included.
- **`made_by` says what made the edit.** An AI edit names the agent, the model
  version, the task and the baseline it `started_from`. That is what lets someone
  run the same task from the same bytes and compare, which is as close to
  determinism as an AI edit gets.
- **The approver is a person, by name**, and their merge is the approval
  (AGENTS.md §8.7). The agent never approves, merges or signs a baseline.

## Before review

- `python3 tools/trace.py` — every requirement satisfied and verified, or excused
  by ID until a date.
- `python3 tools/baseline.py reproduce` — every derived output rebuilds.
- `python3 tools/baseline.py check` — the register ties and every signature
  verifies.

A model that fails one of these is not ready for a human to review: their time
goes on the design, not on finding what a tool could have found.

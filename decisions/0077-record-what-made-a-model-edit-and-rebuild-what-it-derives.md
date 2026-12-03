---
adr: "0077"
title: Record what made a model edit and from which baseline, rebuild what the model derives, and write the rules for editing it
status: Accepted
date: 2026-12-03
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: A program names its modeling tool and whether AI may edit its models (the two
  Phase 0 answers still open), which decides whether a canonical text form and a parse
  check are worth building; or reproduce runs in a real program's CI for a cycle and its
  results show whether it has earned a gate check.
approver:
  name: Karl Deiotte
  role: Maintainer
supersedes:
superseded_by:
supersession_cause:
corrects: []
corrected_by: []
---

## Context

Phase 3 of the MBSE work asks what determinism means when an AI agent edits a
governed model. The honest answer is that the edit itself is not deterministic:
the same prompt to the same model can produce different text. What can be
deterministic is everything around the edit — the bytes it started from, what it
was asked and by which model, what it was allowed to touch, what has to rebuild
from it, and who approved the result.

ADRs 0073 to 0075 already fix the bytes (signed baselines), the approval (a change
record in the same pull request) and the thread (`trace-closure`). Three things
were still prose: a change record's *How it was made* section was free text no
check could read; an export generated from the model was trusted to match it; and
nothing told an agent what it must not do to a model.

The Phase 3 proposal had five pieces. Two — a canonical text form and a parse
check with a real SysML v2 parser — depend on which modeling tool a program uses
and whether it lets AI edit models at all. Neither answer exists yet. The
maintainer chose to build the other three now (the Phase 3 thread, 2026-12-03).

## Forces

- **A record a check cannot read is a convention.** Free-text provenance is
  skipped exactly when it matters.
- **The failure the version of record exists to catch is an edit made from a
  superseded copy.** An AI session handed an old export is the likeliest way it
  happens now.
- **A derived file nobody can rebuild is a claim.** The demo's export script
  already rebuilds byte for byte; nothing checked that it still does.
- **A check earns blocking behavior from a warn cycle** (gate-configuration.md §9),
  and the evaluator reads; it does not run a repository's commands.
- **Changing what a check means moves its engine contract** (§11).

## Decision

1. **A change record carries `made_by`.** `kind` is `person`, `tool` or `ai`. A
   tool names itself in `agent`. An AI edit names the `agent`, the `model` version,
   the `task` and `started_from`, a published baseline that must be the latest.
   `templates/model-change-record.md` carries the block.
2. **`model-change-record` reads it.** Gate configuration moves to 0.12 and the
   check to engine contract 2: a record added or edited by the change with no
   `made_by`, an incomplete one, or one that started from a superseded or unknown
   baseline is a finding, reported under `records_without_provenance`. Its inputs
   and cells do not change; it still warns everywhere. The logic is
   `baseline.py`'s `provenance_problems`, so the tool and the gate agree.
3. **`governed.json` may list `derived` outputs**, each with the command that
   rebuilds it, as a list of arguments, never a shell string. `tools/baseline.py
   reproduce` runs each command, compares the result with the committed bytes and
   puts the committed file back. Exit 0 or 8. It is a tool a project runs in CI, not
   a gate check: the evaluator does not execute a repository's commands, and the
   check it would become waits on a warn cycle.
4. **`rules/modeling.md`** is the floor for editing a governed model, by anyone:
   start from the latest baseline and say so; never edit a published baseline;
   never invent a requirement ID; never delete or weaken a verification to close
   the thread; change only what the task names; rebuild derived outputs only with
   their declared command; one record per change; a person approves. It is
   vendored, and the bundle grows to 69 files.
5. **Not built: a canonical text form and a parse check.** Both wait on a
   program's tool. Gate configuration §10 item 18 records them with the derived
   output check, so the gap is visible.
6. **The ServiceNow overlay is ratified again at 1.22.** No row moves.

## Alternatives

- **All five pieces now.** The formatter and parser are the expensive two, and a
  program on a tool-native format would use neither.
- **Run the derived-output commands inside the gate.** It would make the reference
  evaluator execute repository code, which nothing else in it does, before anyone
  has measured what the check fires on.
- **Provenance as advisory evidence only, verdict unchanged.** A field the gate
  reads and never acts on is the free text again.

## Consequences

- An AI edit to a governed model leaves a record that says which agent and model
  made it, what it was asked, and from which signed baseline, and the gate files a
  finding when it does not.
- A program that commits an export can prove it still matches the model in one
  command.
- Change records written before this, in earlier pull requests, are not read
  again: the check reads only records the change adds or edits.

Ships in the next minor release with ADRs 0071 to 0076. Gate configuration moves to
0.12: `model-change-record` moves to engine contract 2; no input class, verdict or
profile cell changes. The spine stays at 0.9 and Build DNA at 2.0.

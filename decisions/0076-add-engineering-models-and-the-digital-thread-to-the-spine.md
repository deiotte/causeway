---
adr: "0076"
title: Add SA-10, Engineering Models & Digital Thread, to the spine — owed only by a system that declares a model
status: Accepted
date: 2026-12-03
spine_rows: []         # adds rows; closes none
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: A program holds an engineering model it has not declared in baselines/governed.json
  and so owed none of SA-10 — the condition is then too easy to step around and should move
  to a declared field or an SA-1 row; or the first program to close SA-10 finds a row it
  answers the same way every time, which is a row that should be a default.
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

ADRs 0073 to 0075 built the mechanics for a project that holds an engineering
model: governed files, signed baselines, change records, and a requirement's short
name as the thread. They are tools. None of them asks the design questions those
tools answer to — where the model's source of truth lives, which language, who sits
on the board that approves a change, how each requirement is verified — so a
program could adopt every tool and never record a single one of those choices.

The spine is where Causeway asks design questions. It had no section for this. Its
open question 5 had held the name SA-10 loosely for AI-system rows, without
deciding anything.

## Forces

- **Most systems that run Causeway hold no engineering model.** A section every
  C1–C2 system owes would put ten rows, or at least a coverage ADR, on every one of
  them through the adoption horizon, to say nothing.
- **The maintainer chose that only a system that declares a model owes the
  section** (the decision card in the Phase 2 thread, 2026-12-03), over owing it
  everywhere and closing it with a coverage ADR, and over adding no rows yet.
- **Causeway derives rather than declares** where it can (§9: the profile is
  derived, never declared). A condition the gate can read from the tree is one
  nobody can set to dodge it by editing a field.
- **`baselines/governed.json` already is the declaration.** ADR 0073 made it the
  file that says which governed models exist; the gate's `model-change-record` and
  `baseline-signed` checks are not applicable without it.
- **Moving a model's source of truth is a re-baseline**, not an edit: every
  element, relationship and its history cross tools that rarely agree on what an
  element is.
- **A ninth named approver would answer the same inquiry as SA-1.8.** A model
  cannot be less controlled than the data it describes.

## Decision

1. **Decision Spine moves to 0.9 with section SA-10, Engineering Models & Digital
   Thread**, ten rows: what the governed model consists of (10.1), its source of
   truth (10.2, one-way), language and version (10.3), interchange format (10.4),
   how requirements carry stable IDs (10.5), baseline cadence and signer (10.6),
   who approves a change (10.7), verification method per requirement (10.8), the
   model's own marking (10.9) and its disposition at retirement (10.10). All apply
   at C1–C2. None is in the short form. None is a named-approver row; 10.9 inherits
   SA-1.8's approver.
2. **SA-10 is the spine's first conditional section.** Its rows are marked `◇` in
   the `Applies` column and are owed only when the repository commits
   `baselines/governed.json`. A system without it owes nothing new — no row, no
   coverage ADR — and its counts stay 23 / 89 / 94. `gate/profiles.json` gains
   `conditional_rows`, naming the condition and its rows. The three closure checks
   and `adoption-horizon-60d` scope a conditional row in only when its condition
   holds; an engine that does not know a condition treats the row as owed.
   `tools/validate.py` ties the `◇` marks to that list.
3. **Four references join the reference set**, in a new *Systems engineering and
   configuration management* group: EIA-649C, DoDI 5000.97, ISO/IEC/IEEE 15288,
   and OMG SysML v2 with the Systems Modeling API. NIST SP 800-53's entry now feeds
   SA-10.6 for CM-2, CM-3 and SI-7. Twenty-six entries.
4. **The adoption horizon applies as written.** spine 0.9's release date is this
   ADR's; a system that already declares a model owes the C1–C2 rows in 365 days and
   SA-10.2 in 180.
5. **Spine open question 5 no longer names SA-10** for AI-system rows. If they
   become a section, it takes the next free number.
6. **The ServiceNow overlay is ratified again at 1.21.** All ten rows dispose to
   `P`; nothing existing moves. Totals 11 / 39 / 54 of 104.

## Alternatives

- **Owed by every C1–C2 system, closed by one coverage ADR where there is no
  model.** Uses only existing rules, and costs every model-less system one ADR it
  writes to say nothing. Not chosen.
- **A declared field in `system.json`** (`engineering_model: true`). Cheaper to
  read, and settable to dodge the section. The file the tools already need is
  harder to fake: a program that leaves it out has ungoverned models, which is the
  larger finding. `revisit_if` names when to move.
- **Add the standards, hold the rows** until a real program pilots them. Leaves the
  design choices the tools depend on unasked.

## Consequences

- Nothing changes for a system with no `baselines/governed.json`: same scope, same
  findings, same counts.
- A system that declares a model sees ten more rows in scope at C1–C2 and one more
  one-way door, as adoption findings until the horizon, then as ordinary rows.
- The spine's counts now come in two forms: 23 / 89 / 94 for every system, and 99
  and 104 at C2 and C1 for one that declares a model. Every place that states a
  count says which.
- A program can avoid SA-10 by not declaring its model. It also then gets none of
  the version-of-record checks, and `revisit_if` is the tripwire.

Ships in the next minor release with ADRs 0071 to 0075. Decision Spine moves to
0.9. Gate configuration stays at 0.11: no check, verdict, input class or profile
cell changes, though the closure checks now read `conditional_rows`. Build DNA stays
at 2.0.

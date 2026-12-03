---
adr: "0075"
title: Follow a requirement through the model by its SysML v2 short name, and check the thread closes — warn-only everywhere
status: Accepted
date: 2026-12-03
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: A program's model writes requirements, satisfy or verify in a form the reader
  does not follow often enough that trace-closure's findings stop matching what its
  systems engineers believe is open; or a conforming open-source SysML v2 parser becomes
  small and offline enough to vendor in place of the reader.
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

ADRs 0073 and 0074 made a model's version of record checkable: which bytes are
published, and which approved change produced them. They deliberately do not read
inside a model. Whether a requirement is met by something in the design, and checked
by some verification, is a separate question, and it is the one a program review
asks first.

Today that question is usually answered by a mapping table: requirement IDs in one
tool, model elements in another, test cases in a third, and a spreadsheet joining
them that drifts from all three. `tools/impact.sh` (ADR 0049) already follows an ID
from a constraint to the decisions resting on it. It stops at the model.

## Forces

- **SysML v2 already has a stable ID.** A requirement's short name, the ID in angle
  quotes (`requirement def <'VR-1'> MaxCurbMass`), is part of the language. Using it
  needs no Causeway-specific annotation, and the same string a Survey row, an ADR, a
  change record or a test cites is the one the model declares.
- **The test suite makes no network calls and the install path assumes no
  toolchain** (Build DNA §3.6, §6.2). A full SysML v2 parser is a JVM service or a
  large dependency. The three things this needs — requirement declarations,
  `satisfy`, `verify` — are a small, regular part of the textual notation.
- **A comment is not a relationship.** A doc comment that shows an example
  `satisfy` must not close a requirement, and a commented-out line must not either.
- **A check earns blocking behavior from a warn cycle** (gate-configuration.md §9),
  and no program's model has been read by this yet.
- **Applicability has to cost nothing where nobody has a model.**
- **An open requirement is sometimes legitimately open.** A verification booked for
  next quarter is a dated statement someone can sign; a blanket exclusion of the
  whole thread is the gate turned off.

## Decision

1. **The thread is the short name.** A requirement is identified by its SysML v2
   short name. `satisfy X by Y` and `verify X` may name the requirement by its
   declared name or by its short name, plain, quoted or qualified.
2. **`tools/trace.py` reads the thread from SysML v2 text**, and only enough to
   follow those three things. It blanks comments first, keeping line numbers true.
   It reads the `.sysml` files `baselines/governed.json` governs when there is one,
   and every `.sysml` file outside vendored directories when there is not. It is
   vendored with the bundle. It is not a parser and does not judge whether a model
   is valid.
3. **`tools/impact.sh` follows a requirement ID into the model**: where it is
   declared, what satisfies it, what verifies it or that nothing does, and the change
   records in `changes/` that name it, beside the decisions it already found.
4. **Gate configuration moves to 0.11 with one check, `trace-closure`**
   (`repo-tree`, `gate-config`; SA-8.3; SA-11, SA-17, CM-2), introduced in 0.11,
   engine contract 1. It fails when a requirement is unsatisfied or unverified, or a
   `satisfy` or `verify` names no requirement. Not applicable when the model
   declares no requirement with a short name. It warns at every profile; §9 gains
   step 13 and §10 item 17 records the promotion owed.
5. **It is waiverable per requirement through `ato-gate.json`.** An exclusion for
   `trace-closure` lists the requirement IDs it covers under `requirements`, with the
   expiry every exclusion carries. One with no list covers nothing. A dangling
   reference is never waived: it is a broken model, not an open end.
6. **Conformance grows to 27 fixtures over 18 checks.** `trace-closed` declares one
   requirement that is satisfied and verified; `trace-unverified` removes the
   verification. Every other fixture states `not_applicable`. The reference
   evaluator runs 23 of 32.
7. **The ServiceNow overlay is ratified again at 1.20.** No row moves. A requirement
   record in an instance table is not the short name a model declares, so the check
   has no platform source.

## Alternatives

- **A mapping file beside the model** (`trace.json` joining IDs to elements). It is
  the spreadsheet again, in a different format, and it drifts the same way.
- **Vendor or require a full SysML v2 parser.** Correct in every corner the reader
  is not, and it breaks the offline, no-toolchain install. The door stays open:
  `revisit_if` names the condition.
- **Read the tool's native format.** A binary project file cannot be diffed or read
  without the tool. Its exports can still be baselined under ADR 0073; its thread
  needs the tool or a text export.

## Consequences

- A project writing SysML v2 text with short names gets its thread reported, by
  `trace.py`, by `impact.sh`, and as a gate finding, from the first run. A project
  with no model sees one more `not_applicable` line.
- The reader can miss a relationship written in a form it does not follow — a
  `satisfy` nested inside a part usage without `by`, for example — and report a
  requirement unsatisfied that a parser would close. That is a false finding, not a
  false pass, and the warn cycle is what measures how often it happens.
- Promotion waits on a program's model. The demo repository is a first, invented
  one.

Ships in the next minor release with ADRs 0071 to 0074. Gate configuration moves to
0.11: one check is added, and no existing check, verdict, input class or profile cell
changes. The spine stays at 0.8 and Build DNA at 2.0.

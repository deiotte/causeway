---
adr: "0079"
title: A hardware design file is not an engineering model — add SA-11, Hardware Design & Configuration, owed by a project that declares design files
status: Accepted
date: 2026-12-09
spine_rows: []         # adds rows; closes none
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: A program governs design files and declares only system-model, or the reverse,
  to step around a section — then governs should be derived from the artifacts rather than
  declared; or the first hardware program to close SA-11 answers a row the same way every
  time, or finds a design question SA-11 does not ask; or a third kind of governed file
  (software builds, test data, a requirements database) asks for a third section, which
  means the condition wants a general shape rather than another name.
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

SA-10 (ADR 0076) asks the design questions behind an engineering model, "SysML,
UAF, or a modeling tool's repository". Its condition is a committed
`baselines/governed.json`. The tools under it are wider than that:
`docs/version-of-record.md` says a baseline works for any file and names a CAD
export as one. So a program whose design lives in hardware design files (parts,
assemblies, drawings and the neutral exports made from them) can commit
`governed.json` today, and then owes ten rows of which several have no fitting
answer. SA-10.3 asks for a modeling language. SA-10.4 lists SysML text, API JSON,
XMI and tool-native as the interchange formats. SA-10.5 and SA-10.8 assume the
requirements are written in the model.

Issue #64 asked which it is: does such a program owe SA-10, part of it, or a
section of its own. Issue #63, the parent, listed what nobody had framed yet: item
identity (part number, revision, effectivity), large binary files, files that
cannot be merged, and the physical configuration audit.

## Forces

- **A system model and a design file describe different things.** A SysML or UAF
  model says what the system is and how its parts relate. A part, an assembly or a
  drawing defines the physical shape of one item, so it can be made and inspected.
  A row answered "SysML v2 / XMI" beside "STEP AP242 / native files" is a row no
  reviewer can check either half of.
- **Configuration management of hardware has its own vocabulary, and it is
  older than the software kind.** Part numbers, revision letters, released versus
  work in progress, the bill of materials, engineering change orders, effectivity
  by serial or lot, first article inspection (EIA-649C, ASME Y14.35, SAE AS9102).
  None of it maps onto an SA-10 row without turning that row into "N/A" for one
  half or the other.
- **Two facts about hardware design data escape the repository on the day they
  are made.** A part number is printed on drawings, BOMs, purchase orders and the
  parts themselves. Design data is commonly export-controlled technical data
  (ITAR, EAR). Neither can be recalled by a later commit.
- **The maintainer's direction** (project thread, 2026-12-09): hardware gets its
  own section, SA-10 stays about system models and gains one sentence saying a CAD
  file is not an engineering model in its sense.
- **Causeway derives rather than declares where it can** (§9), and ADR 0076 made
  `governed.json` the declaration a section's condition reads. The file says which
  files are governed; it did not say what they are.
- **Causeway stays tool-neutral.** No vendor, geometry kernel or file format can
  be required. Where an answer is tool-specific the project names its tool.
- **Programs that build information systems govern system drawings, not part
  geometry** (the maintainer, project thread, 2026-12-09, with an example AutoCAD
  wiring diagram for a room's audio system). A wiring, interconnect, rack,
  signal-flow or network diagram shows physical devices and the information
  flowing between them. Its configuration questions are hardware ones: drawing
  number, revision, release, the equipment list and cable schedule, effectivity
  by site, and whether the installation matches the drawing. The example also
  showed three things the first draft of the rows missed: a multi-sheet set with a
  revision status per sheet, off-page references to other drawings (a fiber run
  arriving "from matrix switch output 9" on another sheet), and a list of
  materials whose bought devices carry a manufacturer part number or NSN rather
  than a number the program issues. SA-11.3, 11.4 and 11.10 carry them. Its logical flow is
  not a SysML model and has no modeling language to pin.
- **The link between the two is the useful part.** A part that implements a block
  in the architecture model, or meets a requirement, is the digital thread for
  hardware. It belongs on the hardware side, pointing back.

## Decision

1. **A hardware design file is not an engineering model under SA-10.** SA-10 gains
   one scoping sentence saying so, and pointing at SA-11. "Hardware design file"
   covers two kinds: item design (parts, assemblies, their drawings) and system
   drawings (wiring, interconnect, cabling, rack elevation, signal-flow and network
   diagrams), including one that shows logical information flow between physical
   devices. Both are `hardware-design`; the rows' answer sets carry both.
2. **Decision Spine moves to 0.10 with section SA-11, Hardware Design &
   Configuration**, thirteen rows: what the governed design files consist of
   (11.1), their source of truth (11.2, one-way), how each item is identified
   (11.3, one-way), revision and release state and what makes a revision released
   (11.4), the neutral format (11.5), the bill of materials (11.6), where large
   and unmergeable files live and whether they are locked (11.7), who approves a
   change and what record it leaves (11.8), effectivity (11.9), the trace to what
   an item implements and the requirements it meets, with each verification
   method (11.10), the check of a built item against its baseline (11.11), the
   design data's marking (11.12) and its disposition (11.13). All apply at C1–C2.
   None is in the short form. None names an approver; 11.12 inherits SA-1.8's, as
   SA-10.9 does.
3. **SA-11.3 is one-way**, as well as 11.2. A part number is cited by things the
   repository cannot reach, so changing the scheme is a renumbering of the world
   outside it. The spine has 31 one-way doors, three of them conditional.
4. **`governed.json` gains an optional `governs` list**: `system-model`,
   `hardware-design`, or both. SA-10's condition (`engineering-model`) now holds
   when the file exists and `governs` is absent or names `system-model`. SA-11's
   (`hardware-design`) holds when it names `hardware-design`. Absent means
   `system-model`, so every `governed.json` written before this ADR keeps the scope
   it had. A `governs` that is not a non-empty list of those two kinds holds both
   conditions: a malformed declaration widens scope and never narrows it.
   `tools/baseline.py` ignores the field; it governs bytes, not kinds.
5. **Five entries join the reference set**: ISO 10303-242 (STEP AP242); ASME
   Y14.100, Y14.35 and Y14.41; MIL-STD-31000; SAE AS9102; ITAR and EAR, which also
   feed SA-10.9. EIA-649C now also feeds SA-11. Thirty-one entries.
6. **The adoption horizon applies as written.** Spine 0.10's release date is this
   ADR's. A system that already declares design files owes the C1–C2 rows in 365
   days and SA-11.2 and SA-11.3 in 180. Nobody declares `hardware-design` yet, so
   nothing is owed today.
7. **The ServiceNow overlay is ratified again at 1.23.** All thirteen rows dispose
   to `P`; nothing existing moves. Totals 11 / 39 / 67 of 117.

### What a design-only program owes of SA-10

Issue #64 asked for each SA-10 row to be marked. For a program whose `governs` is
`["hardware-design"]`, none of SA-10 is owed. Each row's question is still asked,
in the SA-11 row that fits hardware:

| SA-10 row | For a design-only program |
|---|---|
| 10.1 What the model consists of | Not owed. SA-11.1 asks it of design files. |
| 10.2 Source of truth (one-way) | Not owed. SA-11.2 asks it, and stays one-way. |
| 10.3 Modeling language | Not owed, and nothing replaces it: a design file has a tool and a format, which 11.1 and 11.5 ask. |
| 10.4 Interchange format | Not owed. SA-11.5 asks it with a hardware answer set. |
| 10.5 Stable requirement IDs | Not owed. SA-11.10 asks where requirements live and how an item cites them. |
| 10.6 Baseline cadence and signer | Not owed. SA-11.4 asks it as what makes a revision released. |
| 10.7 Who approves a change | Not owed. SA-11.8 asks it as the engineering change order. |
| 10.8 Verification method | Not owed. SA-11.10 asks it per requirement, and 11.11 asks how a built item is checked. |
| 10.9 Marking | Not owed. SA-11.12 asks it. |
| 10.10 Disposition | Not owed. SA-11.13 asks it. |

A program that governs a system model and design files owes both sections, and
SA-11.10 is where a part says which model element it implements, by short name
(ADR 0075).

### What this does not decide

The tooling #63 lists stays open in its own issues: declared checks on a governed
artifact (#65), how a rebuild is compared (#66), the source revision of an export
(#67), an editing floor for design files (#68), evidence behind a verification
(#69), the website path (#70), a browser verifier (#71), signing without a terminal
(#72) and a floor for someone who edits a governed artifact (#73). SA-11 asks the
questions those tools will answer to, the way SA-10 did for ADRs 0073 to 0075.
SA-11.5's evidence says "or a declared comparison", which #66 builds.

## Alternatives

- **A third kind, `system-drawing`, with its own section or its own subset.**
  Wiring and network diagrams differ from part design in what is made and what is
  bought. Their configuration questions do not differ: eleven of the thirteen rows
  read the same, and the other two (11.6, 11.11) needed one more answer each. A
  third section would repeat SA-11 with the nouns changed. Not chosen;
  `revisit_if` covers a third kind.
- **System drawings under SA-10, since they show logical flow.** The flow is drawn,
  not modeled: nothing in a DWG is a requirement with a short name or an element in
  a modeling language, so SA-10.3, 10.5 and 10.8 would be "N/A" again. Not chosen.
  A program that holds both ties them through SA-11.10.

- **Widen SA-10 to engineering design artifacts in general.** One section, one
  condition, no new field. Every row would carry two answer sets, and three rows
  (10.3, 10.5, 10.8) would be "N/A" for half the programs that owe them. The
  hardware questions #63 named (part numbers, effectivity, BOM, the audit of a
  built item) have no SA-10 row to widen. Not chosen.
- **Design files owe a named subset of SA-10.** The smallest change. It answers
  "which rows" and asks nothing new, so a hardware program would close five rows
  and never record its numbering scheme or its effectivity. Not chosen.
- **Tell the kinds apart by file extension in `artifacts`.** Fully derived, no
  field to set. It needs Causeway to keep a list of formats, which breaks tool
  neutrality, and a STEP file can hold a system model's geometry or a part. Not
  chosen; `revisit_if` names when deriving it would be worth that cost.
- **A field in `system.json`.** Rejected for the reason ADR 0076 rejected it: the
  file the tools already read is the declaration.

## Consequences

- Nothing changes for a system with no `governed.json`, or with one that has no
  `governs` field: same scope, same findings, same counts.
- A program can now commit `governed.json` for design files and owe questions it
  can answer. A program that governs both owes 23 conditional rows at C1–C2 and
  three conditional one-way doors.
- The spine's counts now come in four forms at C1 (94, 104, 107, 117) and at C2
  (89, 99, 102, 112). Every place that states a count says which.
- A program can avoid SA-10 by declaring only `hardware-design` while holding a
  system model, or avoid SA-11 the other way. That is a false declaration in a
  reviewed file, and `revisit_if` is the tripwire.
- A section for AI-system rows, if it comes, takes SA-12 (spine open question 5).

Ships in the next minor release. Decision Spine moves to 0.10. Gate configuration
stays at 0.12: no check, verdict, input class or profile cell changes, though the
closure checks now read the second condition. Build DNA stays at 2.0.

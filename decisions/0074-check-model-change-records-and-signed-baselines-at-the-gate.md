---
adr: "0074"
title: Check model change records and signed baselines at the gate — two checks, warn-only everywhere
status: Accepted
date: 2026-12-02
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: A warn cycle in a repository that governs a model shows model-change-record
  firing mostly on reformats or re-exports rather than on real edits; or a program needs
  a model change record to live in its PLM tool and be cited, not committed.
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

ADR 0073 gave a project a version of record for its models: `baselines/governed.json`
names the governed files, a change record in `changes/` travels with each change, and
signed manifests in `baselines/PUBLISHED` say which bytes are published. It left the
gate out on purpose, because adding a check changes the gate configuration and the
formats had to exist first.

Without a check the record is a convention. A model edited without its change record,
or a baseline merged without its approver's signature, looks the same in the
repository as one done properly until someone runs `baseline.py check` by hand. That
is the gap the MBSE work set out to close: the record of a change has to be
impossible to forget, not merely possible to keep.

## Forces

- **A check earns blocking behavior from a warn cycle** (gate-configuration.md §9).
  No repository governs a model under ADR 0073 yet, so nothing has been measured.
- **Applicability has to cost nothing where nobody governs a model.** Most projects
  that run the gate have no model, and a new check must not make them do anything.
- **A change record written later is a story told afterwards.** The record and the
  edit belong in one commit (ADR 0065), so the check judges the changeset, not the
  tree.
- **A missing signature and an engine that cannot verify one are different
  answers** (gate-configuration.md §11): one is a finding, the other is
  `unsupported`.
- **An overlay is ratified against the gate configuration by name**, so a new check
  re-ratifies the ServiceNow overlay.

## Decision

1. **Gate configuration moves to 0.10 with two checks** in `gate/checks.json`, both
   introduced in 0.10, engine contract 1, neither waiverable:
   - **`model-change-record`** (`repo-changeset`, `repo-tree`; SA-8.5; CM-3, CM-5,
     SA-10). Every governed file the change touches, deletions included, is listed
     under `artifacts` in a change record the same change adds or edits, and that
     record names an approver. Not applicable when no `baselines/governed.json`
     exists or no governed file changed. With no base it is `unsupported`, as
     `tests-with-source` is.
   - **`baseline-signed`** (`repo-tree`, `repo-git`; SA-8.8; CM-2, CM-3, SI-7, SA-10).
     Everything `baseline.py check` proves: digests, fields and predecessors against
     the register, change records present, each signature verifying for its
     principal, and with a base, that the register only grew. A missing
     allowed-signers file is a finding; no `ssh-keygen` is `unsupported`. Not
     applicable until a baseline is published.
2. **Both warn at every profile** in `gate/profiles.json`. §9 gains step 12 and §10
   item 16 records the promotion still owed, likely to blocking at G2 and above.
3. **The reference evaluator implements both** through `tools/baseline.py`, so the
   gate and the tool cannot disagree about what a valid baseline is. It runs 22 of
   31. The changeset logic `tests-with-source` used moves into one helper both
   checks call, so a base resolves the same way for each.
4. **A change record's `artifacts` may be a flow list or a block list.** The
   evaluator's frontmatter reader handles only the first, and a person editing YAML
   by hand writes either; the template uses the flow form.
5. **Conformance grows from 23 fixtures over 16 checks to 25 over 17.**
   `baseline-signed-current` and `baseline-unsigned` publish one baseline, signed and
   not; every other fixture states `not_applicable`. The fixture's signing key was
   discarded after signing. `model-change-record` stays out of scope for the reason
   `tests-with-source` does, and `tools/test-evaluate.sh` covers it against a real
   history.
6. **The ServiceNow overlay is ratified again at 1.19.** No row moves. Neither check
   has a platform source: a ServiceNow change request approves a change but is not
   committed beside it, and an update set's identifier is not a signature.

## Consequences

- A project that writes `baselines/governed.json` gets a finding for every model
  edit without a record and every baseline that does not verify, from the first run.
  A project that does not write it sees two more `not_applicable` lines.
- Promotion waits on someone governing a real model. The pilot that follows this is
  that evidence.
- `model-change-record` fires on any change to a governed file, including a
  reformat or a re-export that only moved a timestamp. That is right for a model
  under configuration control and noisy for an export that is not byte-stable;
  `revisit_if` names it.
- Build DNA open item 12 now counts 22 of 31 and names both changeset checks as
  lacking a fixture.

Ships in the next minor release with ADRs 0071 to 0073. Gate configuration moves to
0.10: two checks are added, and no existing check, verdict, input class or profile
cell changes. The spine stays at 0.8 and Build DNA at 2.0.

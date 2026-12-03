---
adr: "0073"
title: Publish signed baselines of a project's governed files, so any copy of a model can say whether it is the version of record
status: Accepted
date: 2026-12-02
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: A program's authoritative model lives in a tool whose exports are not
  byte-stable, so the same model exported twice hashes differently; or approvers
  cannot sign with SSH keys and a second signing scheme is needed; or Phase 2 of the
  MBSE work needs the manifest to carry more than paths and hashes.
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

In model-based systems engineering and digital engineering, a model and its change
record usually live in two places. The model sits in a modeling tool or on a share;
the change request, approval and release note sit in a PLM, ticketing or document
tool. Nothing in the model file points back to its record. Handed a copy, nobody can
check from the copy itself whether it is published, whether it is the latest, or
which approved changes produced it.

Causeway already answers that question for its own files. Each release is a signed
statement over a digest of every bundled file (ADR 0019), and `check-drift.sh` proves
on any machine whether a vendored copy still matches. A project has nothing like it
for the files it governs.

This is Phase 1 of the MBSE and digital engineering proposal Karl asked for on
2026-12-02. Phase 0 asked which tool holds the source of truth. That answer differs
by program, so the standard cannot pick it: this ADR makes it a declared field and
builds the part that works whichever answer a program gives.

## Forces

- **The answer has to come from the copy's bytes.** A copy arrives renamed, by email,
  from a share, out of a tool export. Its name and path are not evidence.
- **Binary models are common.** A check that parses SysML v2 text reaches none of
  the models held in proprietary formats. A hash reaches all of them.
- **Published means someone with authority signed it.** A file in a folder called
  `released` is a convention, not a record. EIA-649C asks for identified,
  approved baselines; NIST SP 800-53 CM-2 for a baseline under configuration
  control; SI-7 for integrity a verifier can check.
- **Offline, no keyring, no service** (ADR 0019, Build DNA 3.6). The programs this
  is for often cannot reach a transparency log.
- **The pull request is the unit, and the merge is the approval** (ADR 0065). A
  change record written somewhere else is the problem being solved, not a design.
- **A register that can be edited proves nothing about the past.** A published
  line has to stay as it was.
- **Stdlib only** (Build DNA 6.2, ADR 0054).

## Decision

1. **A project declares its governed files** in `baselines/governed.json`
   (`templates/baselines-governed.json`): globs for `artifacts`, the
   `change_records` directory (default `changes/`), the `allowed_signers` file
   (default `baselines/allowed-signers`), and `source_of_truth`, with `kind`
   `git-text` (the files are the model, edited in pull requests) or `tool-export`
   (a tool is authoritative and the files are its committed exports) and the tool's
   name. The standard names no modeling tool.
2. **A baseline is a manifest**, `baselines/<ID>.json`, schema
   `causeway-baseline/1`: the ID, the date published, the baseline it supersedes,
   the approver (name, role and the SSH principal that signs), the change records
   it holds, and every governed file by path, SHA-256 and size. It is written in one
   canonical byte form (sorted keys, two-space indent, trailing newline), so its
   digest is reproducible.
3. **The approver signs the manifest** with `ssh-keygen -Y sign`, namespace
   `causeway-baseline`, into `baselines/<ID>.json.sig`. The signature verifies
   against `baselines/allowed-signers` for the principal the manifest names. A
   baseline needs at least one change record and a named approver; a role is not a
   name.
4. **`baselines/PUBLISHED` is the register**, oldest first, one line per baseline:
   `ID YYYY-MM-DD sha256:<manifest digest> supersedes <ID or ->`. Each line
   supersedes the line before it, dates never go backwards, IDs never repeat, and a
   line once merged is never edited or removed. A manifest not in the register is a
   draft and is not a version of record.
5. **`tools/baseline.py` does the four jobs**: `cut` writes a manifest and its
   register line, `sign` signs it, `check` proves the register ties (every digest,
   every field, every signature, every change record still in the repository, and
   with `--base REF` that the register only grew), and `verify FILE...` answers for
   any copy: **CURRENT** (in the latest baseline), **SUPERSEDED** (only in older
   ones, and by which), **NOT A VERSION OF RECORD** (in none), or **UNVERIFIED**
   (its baseline's signature fails). A file carried unchanged into a later baseline
   counts as being in that later baseline. Exit codes: 0, 5 (answered, but no
   signature could be checked), 6, 7, 8, with 8 > 7 > 6 > 5 > 0.
6. **A model change record** is `changes/MCR-NNNN-<slug>.md`
   (`templates/model-change-record.md`), written in the same pull request as the
   change: the governed files it touches, the reason, the effect, how the edit was
   made (including an AI session's agent and model version), and the approver,
   whose merge approves it. It is not an ADR. A change notice records an edit to an
   artifact, not a choice between designs, and numbering them in `decisions/` would
   bury the decision register under them. A change that does rest on a decision
   cites the ADR.
7. **The tool, both templates and `docs/version-of-record.md` are vendored.** The
   bundle grows from 63 to 67 files, so a consuming project can verify a copy
   without fetching anything.
8. **No gate check yet.** `model-change-record` and `baseline-signed` are the next
   step and need a gate configuration change; this ADR fixes the formats they will
   read first. Until then a project runs `baseline.py check` in its own CI.
9. **The governing standards are cited here, not in the spine's reference set.**
   EIA-649C, DoDI 5000.97, ISO/IEC/IEEE 15288 and SP 800-53 CM-2, CM-3 and SI-7.
   The reference set attaches sources to spine sections, and no spine section asks
   the modeling questions yet. They move there when the SA-10 domain in Phase 2
   does.

## Consequences

- Any copy of a governed file can be checked offline against a checkout of the
  project, from its bytes, whatever format it is in.
- The approver's signature, not the merge alone, is what publishes a baseline. An
  approver who never uses a terminal still has to produce a signature once per
  baseline; `docs/version-of-record.md` says how someone else can run `cut` and the
  approver only `sign`, or upload a signature made elsewhere.
- A `tool-export` project is only as good as its exports are stable. A tool that
  writes a timestamp into every export makes the same model hash differently each
  time. `revisit_if` names it.
- Key custody is the project's. The register proves which key signed; it cannot
  prove the key was kept safe.
- Nothing here reads inside a model. Traceability, `trace-closure` and SysML v2
  identifiers are Phase 2.

Ships in the next minor release with ADRs 0071 and 0072: capability is added, and no
check, verdict, input class, profile cell or spine row changes. Gate configuration
stays at 0.9, the spine at 0.8, and Build DNA at 2.0.

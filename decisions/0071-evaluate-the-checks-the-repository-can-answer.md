---
adr: "0071"
title: Evaluate the seven checks the repository can answer — secrets, waivers, as-built notice, the adoption horizon, the DR plan and the AO signature
status: Accepted
date: 2026-12-02
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: An engine other than the reference evaluator reads approver.signed, a DR
  posture or spine_history differently from this file, or a project shows a release
  date in spine_history starting a clock on the wrong day.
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

ADR 0063 shipped `tools/evaluate.py` running 8 of the 29 gate checks and reporting
the other 21 `unsupported`. That was honest, and on a real project it meant a full
run exited 4 at every profile, because three checks that block everywhere
(`secrets-scan`, `waiver-expiry`, `as-built-notification`) were among the 21.
Build DNA open item 12 also recorded two things the closure checks could not do:
read the adoption horizon, so a system that closed against an older spine got
`unsupported`, and treat an expired waiver as anything but a reopened row.

Seven of the 21 need nothing outside the repository. Their inputs are classes the
evaluator already reads (`repo-tree`, `repo-decisions`, `system-record`) plus
`gate-config`, the per-system `ato-gate.json` (gate-configuration.md §6):

| Check | Reads | Cell |
|---|---|---|
| `secrets-scan` | the tracked tree | block everywhere |
| `waiver-expiry` | waiver ADRs, `ato-gate.json` exclusions | block everywhere, exit 2 |
| `waiver-horizon-60d` | the same | warn everywhere |
| `as-built-notification` | `as_built` frontmatter | block everywhere |
| `adoption-horizon-60d` | `system.json`, ADRs, the spine's history | warn everywhere |
| `dr-plan-of-record` | the ADR closing SA-7.4 | block at G2–G3 |
| `ao-signature-sa510` | the ADR closing SA-5.10 | warn G1–G2, block G3 |

Three of them needed a fact the standard had never written down where a tool could
read it.

## Forces

- **A check this file cannot run has found nothing** (gate-configuration.md §11,
  ADR 0063). Every check added here still reports `unsupported` or `error` when it
  cannot look, never `pass`.
- **The adoption clock starts at the revision's release date, not the sync date**
  (Decision Spine, *Adoption and version drift*). That date and the list of rows
  each revision added lived only in the change notes at the top of `spine.md`.
- **A missing `closed_against` gets no grace** (gate-configuration.md §4). Nothing
  here may turn an unknown into a deadline.
- **A named approver is not a signature** (`checks.json`, `ao-signature-sa510`),
  and the contract never said which field holds the signature.
- **Exit 2 means an expired waiver** (gate-configuration.md §8). A check that
  could not read `decisions/` has not established that.
- **Install from a signed archive anywhere** (Build DNA 3.6). The scan has to run
  in a consuming project without a download.

## Decision

1. **The reference evaluator implements the seven checks above.** It runs 15 of 29.
2. **The spine's history becomes data.** `gate/profiles.json` gains
   `spine_history`: each spine version from 0.3 to 0.8, the rows it added, and its
   release date where it added any. 0.6's date (2026-08-08) is the one `spine.md`'s
   worked example gives, and it is ADR 0004's date, so 0.5 takes ADR 0002's
   (2026-08-05). A `closed_against` the history does not list is `unsupported`. The
   v0.5 correction that widened SA-9.3 to C3 is not modelled: `spine.md` says such
   a system owes it at its next review, so it is owed now, the strict default.
   `tools/validate.py` checks the history ends at the spine in force and names only
   real rows.
3. **The closure checks apply the adoption horizon** as gate-configuration.md §4
   writes it: an unclosed row added after `closed_against` and still inside its
   deadline is reported in `rows_in_adoption` with its deadline, not in
   `open_rows`. When those are the only unclosed rows, the profile's `block` cell
   is downgraded to `warn`, which is the modifier `profiles.json` already declares.
   Past the deadline the row is an ordinary open row again.
4. **`ao-signature-sa510` reads `approver.signed`**, a date, beside `approver.name`
   and `approver.role` AO (or *Authorizing Official*) on the Accepted ADR closing
   SA-5.10. A date after the evaluation date is not a signature yet. Where
   `ato-gate.json` names the SA-5.10 approver, the signer must be that person.
   `templates/adr-template.md` gains the field, commented as SA-5.10 only.
5. **`dr-plan-of-record` reads the posture from the closing ADR's text**: one of
   backup-restore (or backup and restore), active-passive, active-active, the
   answer set SA-7.4 gives. An SA-7.4 ADR that names none fails. A live waiver on
   SA-7.4 is `waived`.
6. **`secrets-scan` runs `tools/scan-secrets.py`**, which is now vendored beside the
   evaluator (the bundle grows from 62 to 63 files). It scans the tracked tree,
   reads suppressions from the project's own `tools/secret-scan-allow.json`, and
   reports rule and fingerprint, never the matched text.
7. **An `error` blocks with exit 1**, never with the check's own 2 or 3.
   `tools/validate.py` likewise counts `error` and `unsupported` as blocking a
   fixture only where that check's cell at the fixture's profile is `block`.
8. **The conformance scope grows from 5 checks to 12**, with eight new fixtures,
   one per behavior worth pinning: `committed-secret`, `expired-waiver`,
   `waiver-at-horizon` (exactly 60 days), `as-built-unnotified`, `missing-dr-plan`,
   `unsigned-ao`, `adoption-in-horizon` and `unresolvable-closed-against`. Every
   fixture now carries an SA-7.4 ADR, because every fixture resolves to G2.
   `committed-secret` holds AWS's documented example access key ID, which was never
   issued to anyone; the standard's own scan suppresses it by fingerprint.

## Consequences

- A project at G0 can now get a clean exit from the reference evaluator, provided
  its closure is done. At G1 and above the 14 remaining checks still make a full
  run exit 4, and `--advisory` remains the way to run it in CI.
- The seven checks are new to projects that already run the evaluator. Each takes
  the warn cycle every new check gets (gate-configuration.md §9); the evaluator is
  warn-only unless a project says otherwise (ADR 0063), so nothing starts failing
  a build on upgrade.
- The release dates in `spine_history` are now load-bearing. The date for 0.5 is
  inferred from an ADR, as point 2 says, and is the first thing to correct if a
  better record turns up. `revisit_if` names it.
- `approver.signed` defines a field the gate contract left open. Gate configuration
  stays at 0.9: no check, verdict, profile cell or input class moves, and the check
  still reads ADR frontmatter, as its row in the §4 inventory says.
- Build DNA open item 12 stays open with a narrower note: the five checks that read
  a CI report (`tests-with-source`, `known-vulnerabilities`, `static-analysis`,
  `sbom-drift`, `contract-tests`) and the §7 receipt. The nine that need a catalog,
  a Tactical Authorization record or an evidence store stay `unsupported`.

Ships in the next minor release: capability is added, and no check semantics,
verdict, input contract, profile cell or spine row changes. Gate configuration
stays at 0.9, the spine at 0.8, and Build DNA at 2.0.

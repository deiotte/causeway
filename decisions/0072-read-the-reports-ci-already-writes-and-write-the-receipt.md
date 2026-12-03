---
adr: "0072"
title: Read the reports CI already writes — SBOM drift, known vulnerabilities, static analysis, contract tests, tests with source — and write the receipt
status: Accepted
date: 2026-12-02
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: A scanner's own output format turns out to be what projects actually
  have, so that converting to the vulnerability shape here is the step people skip;
  or an engine other than this one writes receipts and the two disagree on a field.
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

After ADR 0071 the reference evaluator ran 15 of the 29 gate checks. Of the 14 it
still reported `unsupported`, five read something the project's own CI already
produces: a software bill of materials (`sbom-drift`), a vulnerability scan
(`known-vulnerabilities`), static-analysis results (`static-analysis`), contract
test results (`contract-tests`) and the set of files a change touched
(`tests-with-source`). The other nine need a catalog, a Tactical Authorization
record or an evidence store, and none exists.

The evaluator also wrote no receipt, although gate-configuration.md §7 and §11 say
the receipt is the whole of what an engine owes back. `known-vulnerabilities`
needs one more than any other check: the date a match was first seen is what its
window is measured from, and a scanner does not remember it. The engine does,
from the first receipt that reported the match.

The gate contract names input classes, not files. It never said where a report
sits in a repository, and for vulnerabilities it deliberately names no scanner.

## Forces

- **A missing report is `unsupported`, never a pass** (gate-configuration.md §4 and
  §11). An engine that cannot read a scan has not found zero vulnerabilities.
- **The standard names no scanner or analyzer** (`checks.json`, `vuln-report` and
  `sast-report`). SARIF, CycloneDX, SPDX and JUnit are formats, not products, and
  nearly every tool writes one of them. No common format carries a vulnerability's
  first-seen date.
- **Per-system tuning belongs in `ato-gate.json`** (§6), which already declares
  paths as one of the things it holds.
- **A receipt that does not say what ran cannot be replayed** (§11): bundle digest,
  engine name and version, input classes, per-check `engine_contract`.
- **Squashing must not change the `tests-with-source` verdict** (§4). The check
  judges the whole change against its base, not each commit.
- **Stdlib only, offline** (Build DNA 6.2, ADR 0054).

## Decision

1. **The reference evaluator implements the five checks.** It runs 20 of 29.
2. **Reports sit under `evidence/` by default**, at fixed names, and
   `ato-gate.json` `paths` can move any of them (`paths.evidence` moves the
   directory; `paths.sbom`, `sbom_baseline`, `vuln_report`, `sast_report` and
   `contract_results` move one report). CI writes them before the evaluator runs.

   | Report | Default | Format |
   |---|---|---|
   | The build's SBOM | `evidence/sbom.json` | CycloneDX or SPDX JSON |
   | The approved baseline | `evidence/sbom-baseline.json` | the same, committed |
   | Vulnerability matches | `evidence/vulnerabilities.json` | the shape in point 4 |
   | Static analysis | `evidence/static-analysis.sarif` | SARIF 2.1.0 |
   | Contract tests | `evidence/contract-tests/*.xml` | JUnit XML |

3. **`sbom-drift` compares by component identity**: the purl without its version
   where there is one, otherwise group and name. Added, removed and version-shifted
   components are drift. The build's own root component (CycloneDX
   `metadata.component`, the package an SPDX document describes) is not a
   dependency and is not counted.
4. **`known-vulnerabilities` reads one plain shape**, because no scanner format
   carries the first-seen date: `{"generated", "sources", "matches": [{"component",
   "version", "advisory", "severity", "first_seen"?, "known_exploited"?: {"list",
   "due"}}]}`. A match with no `first_seen` takes the earliest date a receipt in
   `evidence/sbom-runs/` recorded for it, and otherwise today. Severity *medium*
   reads as moderate; a severity it does not recognize gets the critical window,
   the shortest, and is listed. `ato-gate.json` `vulnerability_windows` shortens a
   window and never lengthens one; a longer value is ignored and reported.
5. **`static-analysis` reads SARIF 2.1.0.** A result's level is its own, else its
   rule's `defaultConfiguration.level`, else warning, as SARIF defines. A result
   whose `kind` is not `fail` carries no level. A suppression counts unless its
   status is rejected or under review, and resolves an error only with a non-empty
   justification.
6. **`contract-tests` reads JUnit XML.** Any suite with a failure or an error is
   red and blocks where the cell does.
7. **`tests-with-source` diffs `HEAD` against `--base REF`**, or
   `origin/$GITHUB_BASE_REF` on a GitHub pull request. Paths in `.causeway-lock`,
   the usual vendored directories and generated patterns (plus
   `ato-gate.json` `paths.generated`) count as neither source nor test. Pure
   deletions and 100%-similarity renames are subtracted. With no base, or a
   `GITHUB_BASE_REF` the checkout does not hold, it is `unsupported`; a `--base` the
   project named and git cannot resolve is an `error`.
8. **A live `ato-gate.json` exclusion waives** the two checks whose waiver form is
   a gate exclusion, `tests-with-source` and `contract-tests`. Waiver ADRs for the
   other three are not read: which match or which drift a row waiver covers is not
   something the contract says, so the evaluator reports the finding and leaves the
   judgment with the reader.
9. **`--receipt` writes the §7 receipt** to `evidence/sbom-runs/<date>T<time>Z.json`:
   the `causeway` block §7 lists, and the §11 fields (bundle digest, engine name and
   version, the input classes this engine can supply, each check's
   `engine_contract`). `release_state` is computed from tags as §4 ranks them. The
   receipt is unsigned. It is opt-in, so a run never writes into a project unasked.
10. **The conformance scope grows from 12 checks to 16**, with six new fixtures:
    `sbom-drift-added`, `sbom-baseline-missing` (unsupported where the cell blocks:
    exit 4), `vuln-past-window` (one match at exactly 30 days, one at 31),
    `vuln-report-missing`, `sast-unjustified-suppression` and `contract-suite-red`.
    Every fixture gains an `evidence/` directory with a clean copy of each report.
    `tests-with-source` stays out of scope: a fixture has no history to diff, and
    saying what a changeset fixture is needs a schema change.

## Consequences

- Every check whose input lives in the repository or its CI is now implemented. A
  project that writes the five reports and closes its rows can get a clean exit at
  G0. At G1 and above the nine outside-system checks still make a full run exit 4,
  and `--advisory` remains the way to run it in CI.
- A project using a scanner has one conversion to write: its scanner's output into
  the vulnerability shape. That is a real cost, named in `revisit_if`. The shape is
  small on purpose so the conversion is a few lines.
- Receipts accumulate in `evidence/sbom-runs/`. Committing them is what lets the
  first-seen date survive a fresh CI runner; a project that discards them restarts
  every vulnerability's clock, which the receipts make visible rather than prevent.
- `evidence-emitting` reads the same directory. It is still unimplemented: it asks
  whether receipts are recent enough, against a cadence nothing yet declares.
- Build DNA open item 12 stays open for the changeset fixture and the nine checks.

Ships in the next minor release with ADR 0071: capability is added, and no check
semantics, verdict, input class, profile cell or spine row changes. Gate
configuration stays at 0.9, the spine at 0.8, and Build DNA at 2.0.

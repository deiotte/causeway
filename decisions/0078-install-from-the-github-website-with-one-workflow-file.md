---
adr: "0078"
title: Install from the GitHub website with one workflow file, and give adopters a quickstart that ends in their coding agent
status: Superseded
date: 2026-12-09
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: An outside adopter reports the quickstart took far longer than 15 minutes or
  failed at a step; GitHub changes what an Actions token may push or open; or a second
  forge (GitLab, Azure DevOps) has an adopter who needs the same path there.
approver:
  name: Karl Deiotte
  role: Maintainer
supersedes:
superseded_by: "0080"
supersession_cause:
corrects: []
corrected_by: []
---

## Context

The first person outside the project to look at Causeway asked the question every
adopter asks first: what are the literal first steps to put it in a repository and
use it with a coding agent. The answer on 2026-12-08 was the README's *Try the
shipped tools on Linux*: download, checksum, extract and `sync.sh` from a terminal,
into a scratch directory.

Walking that path as a new user, on a fresh repository, on 2026-12-09, found three
things:

1. **There was no path without a terminal.** ADR 0030 removed git from the
   install, but every route still needed bash, curl, tar and `ssh-keygen` on the
   adopter's own machine. The maintainer, and the people the standard is built for,
   often work only in the GitHub website on machines where nothing can be installed.
2. **The README's last trial step failed.** `python3 tools/evaluate.py --coverage`
   on a fresh install stops with `configuration error: no system.json`. Correct,
   since nothing has been placed yet, but the README presented it as a step to run
   and said nothing about the error.
3. **Doctor blamed the wrong thing.** On the same fresh install its coverage line
   read *tools/evaluate.py or python3 is not available here*, when both were
   present and the real reason was the missing `system.json`.

And nothing told an adopter what to do with their coding agent once the files were
in, which was the half of the question that mattered most.

## Forces

- **The install has to need nothing on the adopter's machine.** ADR 0030 and Build
  DNA §3.6: the install path may not assume the target's toolchain.
- **Signature verification is not optional on the paved road.** `sync.sh
  --require-release` must still be what writes the files.
- **An Actions token cannot create or change a file under `.github/workflows/`,**
  and cannot open a pull request until a repository setting, off by default, is
  turned on. It can push an ordinary branch.
- **A human owns every merge** (Build DNA §7.1). The install must arrive as a pull
  request someone reads, never as a push to the default branch.
- **The agent step has to work for any agent.** The adapters already point Claude
  Code, Codex, Cursor, Copilot and Gemini CLI at `AGENTS.md`; the quickstart should
  lean on that, not on one vendor's features.

## Decision

1. **`templates/causeway-workflow.yml` is the web install.** An adopter pastes it
   into `.github/workflows/causeway.yml` with **Add file**, then starts it from the
   **Actions** tab. Its `install` job downloads the named release, checks the
   SHA-256 sidecar, runs `sync.sh --require-release` (which verifies the signature
   offline), commits the result to a branch named `causeway-v<version>`, and puts a
   link to open the pull request, plus doctor's report, in the run summary. It holds
   `contents: write` for that job only, refuses a malformed version, and refuses
   to overwrite an existing branch.
2. **The same file is the project's CI.** Its `check` job runs on every pull
   request and every push to `main` or `master`: before install it passes with a
   notice; after, it runs `check-drift.sh`, `verify-release.sh`, and doctor
   (advisory). Doctor's CI finding is satisfied by it, so one paste covers both.
3. **The workflow is not vendored.** It arrives before any install, so sync cannot
   deliver it, and a project will edit its own CI. `bundle/scope.json` declares it
   ungoverned with that reason.
4. **`docs/quickstart.md` is the front door**, linked first from the README. Part 1
   is the website install; Part 2 is a table of which file each agent reads and one
   prompt that has the agent run doctor, fix what it can from the repository, and
   ask the person for placement, approvers and policy rather than guess; Part 3 is
   the first Survey and the first `impact.sh`. The terminal path stays in the
   README as the alternative.
5. **Doctor says why coverage is not measured.** When `python3` and
   `tools/evaluate.py` are present and `system.json` is not, the line names the
   missing placement. `test-doctor.sh` holds it. The README explains the expected
   `evaluate.py` error instead of listing the command as a trial step.
6. **`docs/demo-video-script.md`** is the maintainer's recording script for the
   same path, so the video and the document cannot describe two different installs.

## Alternatives

- **Upload the extracted archive with *Add file > Upload files*.** No lock, no
  signature check, no seeded starters, and a hundred files dragged by hand. It
  installs a copy, not a release.
- **Have the workflow open the pull request itself.** Needs the repository setting
  that lets Actions create pull requests, which is off by default and is one more
  step to explain before anything works.
- **Ask the coding agent to install it.** Works for agents with a shell and
  network, and the quickstart's terminal alternative covers them. It makes the
  install depend on which agent and sandbox the adopter has, which is the thing the
  question asked us to avoid.
- **A reusable workflow called from this repository** (`uses: deiotte/causeway/...`).
  Shorter to paste, but every adopter's CI would then run code from this repository's
  default branch at run time, which is exactly the unpinned dependency Build DNA §3.3
  forbids.

## Consequences

- An adopter with only a browser can install a signed release, get a drift check on
  every pull request, and hand the rest to their agent in about 15 minutes. That
  figure is an estimate until an outside adopter measures it; ADOPTING.md already
  asks for the measure.
- The workflow pins `actions/checkout` by SHA. When this repository moves that pin,
  adopters' copies do not follow; the quickstart tells them the file is theirs.
- Re-running the workflow with a newer version re-syncs the standard but does not
  merge edited starters; the quickstart sends that case to the `causeway-upgrade`
  skill.
- The bundle stays at 69 files. Doctor's change moves the manifest digest; no gate
  check, verdict, input contract, profile cell or spine row moves.

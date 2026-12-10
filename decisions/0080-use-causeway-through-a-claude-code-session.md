---
adr: "0080"
title: Use Causeway through a Claude Code session on the repository, and keep the website install for every other agent
status: Accepted
date: 2026-12-10
spine_rows: []         # process layer only; closes no design row
survey_rows: []
forces: []             # not Survey rows — see the Forces section
door: two-way
revisit_if: An outside adopter without Claude Code is turned away by the quickstart; a
  Claude Code session cannot reach the release download or push the workflow file for
  most adopters; or another agent loads skills on demand from the repository the way
  Claude Code does.
approver:
  name: Karl Deiotte
  role: Maintainer
supersedes: "0078"
superseded_by:
supersession_cause: S2
corrects: []
corrected_by: []
---

## Context

ADR 0078 made `docs/quickstart.md` the front door: install from the GitHub
**Actions** tab, then hand the repository to any coding agent, and record a demo
video of that path.

Rehearsing the video on 2026-12-10, the maintainer walked the Start Here path in a
plain chat with no repository attached. Loading the standard up front made every
turn slow before any work started. The same job started as a Claude Code session
("use this repository and pin the Causeway standard") got to work at once: the
session clones the repository, `CLAUDE.md` loads the rules card, and the skills
under `.claude/skills/causeway-*` load only when a task asks for them. That is how
the standard was designed to be read (Build DNA §7.3, ADR 0062), and the
recommended path should be the one that reads it that way.

## Forces

- **Read in proportion to the change** (Build DNA §7.3). The rules card loads every
  session; a skill loads when its task comes up. A plain chat cannot do the second
  half.
- **The install needs nothing on the adopter's machine** (ADR 0030, Build DNA
  §3.6). A cloud Claude Code session runs off the adopter's machine, and its default
  network reaches github.com and the release-asset host.
- **Signature verification stays on the paved road.** `sync.sh --require-release`
  still writes the files, whoever runs it.
- **A human owns every merge** (Build DNA §7.1). The session opens a pull request;
  the person merges it in the GitHub website.
- **Other agents still need a way in.** ADR 0078's website install works for any
  agent and stays, one link away.

## Decision

1. **`docs/quickstart.md` recommends a Claude Code session on the repository**, in
   the browser or the desktop app. One prompt has the session download the named
   release, check its checksum, run `sync.sh --require-release`, save the
   workflow file, run check-drift, verify-release and doctor, and open one pull
   request. The person reviews and merges it on GitHub. Later sessions start by
   saying what to build; the setup, Survey, `impact.sh` and upgrade prompts follow.
2. **The website install moves to `docs/install-from-the-website.md`**, unchanged
   in substance: ADR 0078's decisions 1 to 3 (the workflow file is the web install
   and the project's CI, and is not vendored) and 5 (doctor names the missing
   placement) carry forward as they were. `validate.py` pins this page's version to
   `VERSION` as it does the quickstart's.
3. **The demo video script is removed.** ADR 0078's decision 6 is withdrawn; there is
   no video to keep in step with the document.
4. **A plain chat is named as the slow fallback**, for reading about Causeway when
   no session can be opened, not as a way to adopt it.

## Alternatives

- **Keep ADR 0078's agent-neutral front door.** It treats every agent alike, but
  it sends the people most likely to adopt (who already use Claude Code) through a
  slower path than the one the standard was built for.
- **Keep the video and re-script it for the session path.** A recording goes stale
  at every release and duplicates the quickstart; the maintainer chose not to
  maintain one.
- **Drop the website install.** Leaves Codex, Cursor, Copilot and Gemini CLI users
  with only the terminal.

## Consequences

- The recommended path depends on one vendor's product. The cost is held down by
  keeping the agent-neutral route intact and linked from the quickstart and README.
- The session path has not yet been run end to end by an outside adopter. Two
  steps can fail for reasons outside this repository: a session environment whose
  network does not reach github.com, and a GitHub App that may not push a file under
  `.github/workflows/`. The quickstart says what to do for each.
- The workflow template is fetched from this repository's default branch, because
  the v3.2.0 archive does not carry it. It is the project's own file once saved, as
  ADR 0078 already said.
- The bundle does not change: both pages are declared ungoverned in
  `bundle/scope.json`. No gate check, verdict, input contract, profile cell or spine
  row moves.

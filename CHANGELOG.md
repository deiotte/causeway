# Changelog

Every release of the Causeway standard, newest first.

This file exists because a consumer deciding whether to re-sync had no way to
answer *what changed since the release I pinned* without reading every ADR in
`decisions/` and a git log. `check-drift.sh` tells a project that its copy moved; it does not
tell anyone what moving would cost. That is the question this file answers.

**What a version number means here.** `VERSION` is the release number of the
whole bundle and moves whenever anything in it moves. Build DNA, the Decision
Spine, and the gate configuration each carry their own version and move only
when their own content does — ADR 0012 decoupled them deliberately, so three
numbers advancing independently inside one release is the design and not drift.
Each entry below names all four where they moved.

**Compatibility.** A major bump changes what a conforming engine or a pinned
project owes. A minor bump adds content or capability without changing check
semantics, input contracts, verdicts, or the profile matrix. A patch bump
corrects the artifacts without changing what anyone owes.

Entries before v1.9.0 were reconstructed when this file was introduced. Each
change is placed by the value of `VERSION` at the commit that introduced it,
which is why a few land one release from where their own ADR text guesses. They
are accurate about what shipped and are not the release notes that were written
at the time, because none were.

---

## v3.3.0 — 2026-12-10

A minor release, since it adds content: hardware design and configuration
management (ADR 0079), and the session-first way in (ADR 0080). The Decision
Spine moves to 0.10 for one new section that only a project declaring hardware
design files owes (ADR 0079); no existing row moves. No gate check, verdict, input contract or profile cell moves. Gate
configuration stays at 0.12 and Build DNA at 2.0.

### Use Causeway through a Claude Code session (ADR 0080, supersedes 0078)

- **`docs/quickstart.md`** is rewritten around the recommended way in: open a
  Claude Code session on your repository (claude.ai/code or the desktop app), tell
  it to use the repository and pin the standard, merge the pull request it opens,
  and start every later session by saying what you want. Skills load on demand,
  so nothing has to be read up front.
- **`docs/install-from-the-website.md`** keeps the Actions-tab install and the
  per-agent table for Codex, Cursor, Copilot, Gemini CLI and anyone not using
  Claude Code. `validate.py` pins its version to `VERSION` too.
- **The release archive now carries `templates/causeway-workflow.yml`.** The
  quickstart's prompt copies it from the release you pinned instead of fetching
  it from `main`, which ADR 0080 did only because the v3.2.0 archive lacked it.
  It stays ungoverned, as ADR 0078 said: the project owns it once saved.
- **`docs/demo-video-script.md` is removed.** It scripted the old Actions-tab
  walkthrough.
- **The README's Start here section embeds a five-minute video** of the
  session-first flow: connect the agent to GitHub, create a repository, ask the
  agent to pin the latest release, answer its first questions.

### A CAD file is not an engineering model: hardware gets SA-11 (ADR 0079)

- **SA-11, Hardware Design & Configuration**: thirteen rows for a project whose
  design lives in parts, assemblies and drawings, or in system drawings (wiring,
  interconnect, rack, signal-flow and network diagrams), and their neutral exports. Source of
  truth and part numbering are one-way. The rest: revision and release state,
  neutral format, bill of materials, large files and locking, change orders,
  effectivity, the trace to what a part implements, first article or physical
  configuration audit, marking, disposition.
- **SA-10 says in one sentence** that a hardware design file is not an engineering
  model in its sense.
- **`governed.json` gains an optional `governs` list** (`system-model`,
  `hardware-design`). Left out, it means `system-model`, so existing projects keep
  their scope. A malformed value owes both sections.
- **Five references** join the set (STEP AP242, ASME Y14.100/Y14.35/Y14.41,
  MIL-STD-31000, SAE AS9102, ITAR and EAR). The ServiceNow overlay is ratified
  again at 1.23: all thirteen rows `P`.

### Adopt from the GitHub website, then hand it to your coding agent (ADR 0078)

- **`docs/quickstart.md`** is the new front door, linked first from the README:
  install in the GitHub website, point any coding agent at it with one prompt,
  and start the first feature with a Survey. No terminal, no git on your machine.
- **`templates/causeway-workflow.yml`**, pasted into
  `.github/workflows/causeway.yml`, installs a signed release onto a
  `causeway-v<version>` branch from **Actions > Run workflow**, and checks drift
  and the release signature on every pull request after that.
- **Doctor** now says coverage is not measured because there is no `system.json`
  yet, instead of blaming a missing `python3`.
- **README:** the trial no longer ends in an expected-but-unexplained
  `evaluate.py` error.

---

## v3.2.0 — 2026-12-04

A minor release, since it adds capability: the version of record and digital
thread for engineering models (ADRs 0073 to 0077). Gate configuration
moves to 0.12: three new checks that warn everywhere (ADRs 0074 and 0075), and
`model-change-record` at engine contract 2 (ADR 0077); no input class, verdict or
profile cell moves. The Decision Spine
moves to 0.9 for one new section that only a system declaring an engineering model
owes (ADR 0076); no existing row moves. Build DNA stays at 2.0.

### An AI edit to a model says what made it, and from which baseline (ADR 0077)

The part of Phase 3 that holds whatever tool a program uses. An AI edit is not
deterministic; the record around it can be.

- **`made_by` in every change record**: `person`, `tool` or `ai`. An AI edit names
  the agent, the model version, the task and `started_from`, the latest published
  baseline. `model-change-record` (engine contract 2) files a finding when it is
  missing or incomplete, or the edit began from a superseded baseline.
- **`baseline.py reproduce`** reruns the command `governed.json` declares for each
  derived output (an export, a report) and compares the bytes. A CI tool, not a
  gate check yet.
- **`rules/modeling.md`**: never edit a published baseline, never invent a
  requirement ID, never delete a verification to close the thread, change only
  what the task names. Vendored; the bundle is 69 files.
- **Not built:** a canonical text form and a SysML v2 parse check, which wait on a
  program's tool. Gate configuration §10 item 18.
- **The ServiceNow overlay is ratified again at 1.22.** No row moved.

### The spine asks the design questions behind a model (ADR 0076)

Decision Spine 0.9 adds **SA-10, Engineering Models & Digital Thread**: ten rows
on what the governed model consists of, its source of truth (one-way), language and
version, interchange format, requirement IDs, baseline cadence and signer, who
approves a change, verification method, the model's marking, and its disposition at
retirement.

- **Conditional.** The rows are marked `◇` and owed only when the repository
  commits `baselines/governed.json`. A system without one owes nothing new, not even
  a coverage ADR, and its counts stay 23 / 89 / 94. `gate/profiles.json` gains
  `conditional_rows`; the closure checks and the adoption horizon read it.
- **Four references ratified:** EIA-649C, DoDI 5000.97, ISO/IEC/IEEE 15288 and OMG
  SysML v2 with the Systems Modeling API. NIST SP 800-53 now also feeds SA-10.6.
- **The ServiceNow overlay is ratified again at 1.21**: all ten rows `P`, nothing
  existing moved.

### A requirement is followed through the model by its short name (ADR 0075)

The second slice of the MBSE and digital engineering work: the digital thread.

- **The thread is the SysML v2 short name** (`requirement def <'VR-1'> MaxCurbMass`).
  The same ID a Survey row, an ADR, a change record or a test cites is the one the
  model declares, so no mapping table sits between them.
- **`tools/trace.py`** reads requirement declarations, `satisfy ... by ...` and
  `verify ...` from SysML v2 text, ignoring comments, and reports what satisfies and
  verifies each requirement. Exit 3 when the thread is open. Vendored.
- **`tools/impact.sh VR-1`** now shows where a requirement lives in the model, what
  satisfies and verifies it, and the change records that name it.
- **`trace-closure`**, gate configuration 0.11, files a finding when a requirement
  is unsatisfied or unverified or a reference names no requirement. Warns at every
  profile; not applicable without a requirement. An `ato-gate.json` exclusion can
  waive named requirements until a date.
- **The reference evaluator runs 23 of 32.** Conformance grows to 27 fixtures over
  18 checks. The ServiceNow overlay is ratified again at 1.20; no row moved.

### The gate checks model change records and signed baselines (ADR 0074)

Gate configuration 0.10 adds two checks. Both warn at every profile until a warn
cycle earns them more, and both are not applicable until a project writes
`baselines/governed.json`.

- **`model-change-record`** files a finding when a change touches a governed file
  without a change record, in the same change, that lists it and names an approver.
  Deleting a model counts.
- **`baseline-signed`** files a finding when a published baseline does not tie to
  the register, lacks its approver's signature, or the register was edited rather
  than appended to.
- **The reference evaluator runs both: 22 of 31.** Conformance grows to 25 fixtures
  over 17 checks.
- **The ServiceNow overlay is ratified again at 1.19.** No row moved.

### A copy of a model can say whether it is the version of record (ADR 0073)

The first slice of the MBSE and digital engineering work. A project declares its
governed files, publishes signed baselines of them, and anyone can check a copy
from its bytes alone, in any format.

- **`baselines/governed.json`** says which files are governed and where the
  model's source of truth lives (`git-text` or `tool-export`).
- **`tools/baseline.py cut`** writes `baselines/<ID>.json`, a manifest of every
  governed file by SHA-256 with its change records and approver, and appends it to
  `baselines/PUBLISHED`, the append-only register.
- **`baseline.py sign`** is the approver's SSH signature over the manifest.
- **`baseline.py verify FILE`** answers CURRENT, SUPERSEDED (and by what), NOT A
  VERSION OF RECORD, or UNVERIFIED.
- **`baseline.py check`** proves the register ties and, with `--base`, that it
  only grew.
- **`templates/model-change-record.md`** is the change record that lands in the
  same pull request as the model edit, in `changes/`.
- **`docs/version-of-record.md`** walks through setup, a change, a baseline and a
  check. The bundle grows from 63 to 67 files.

The two gate checks that read it are ADR 0074, above.

### The reference evaluator runs 20 of the 29 checks and writes the receipt (ADR 0072)

Up from 15. The five added read reports the project's CI already writes. They sit
under `evidence/` by default, and `ato-gate.json` `paths` can move any of them.

- **`sbom-drift`** compares `evidence/sbom.json` with the committed
  `evidence/sbom-baseline.json` (CycloneDX or SPDX JSON) by component identity. The
  build's own root component is not counted.
- **`known-vulnerabilities`** reads `evidence/vulnerabilities.json`, one small shape
  a scanner's output converts to in a few lines, because no scanner format carries
  the date a match was first seen. A match with no `first_seen` takes the earliest
  date a receipt recorded for it. `vulnerability_windows` can shorten a window, never
  lengthen one.
- **`static-analysis`** reads SARIF 2.1.0. An error suppressed without a
  justification still counts.
- **`contract-tests`** reads JUnit XML from `evidence/contract-tests/`.
- **`tests-with-source`** diffs `HEAD` against `--base REF`, or the pull request's
  base on GitHub. Without a base it is `unsupported`.
- **`--receipt`** writes the §7 receipt to `evidence/sbom-runs/`. It is opt-in.
- **Conformance grows from 17 fixtures over 12 checks to 23 over 16.** Every fixture
  gains an `evidence/` directory.

Build DNA open item 12 stays open for a changeset fixture and the nine checks that
need a catalog, a Tactical Authorization record or an evidence store.

### The reference evaluator runs 15 of the 29 checks (ADR 0071)

Up from 8. The seven added are the ones the repository alone can answer, and three
of them block at every profile, so a G0 project can now get a clean exit.

- **`secrets-scan`** runs `tools/scan-secrets.py`, now vendored beside the evaluator
  (the bundle grows from 62 to 63 files). Suppressions come from the project's own
  `tools/secret-scan-allow.json`; findings print rule and fingerprint, never text.
- **`waiver-expiry`** and **`waiver-horizon-60d`** read waiver ADRs and the dated
  exclusions in `ato-gate.json` (project root, or `--gate-config PATH`). A waiver
  holds through its expiry date; one with no valid expiry counts as expired.
- **`as-built-notification`** blocks an `as_built.exposure: true` whose `notified`
  block lacks a name, a role or a date.
- **The adoption horizon.** `gate/profiles.json` gains `spine_history`: the rows each
  spine version added and the date it was released. The closure checks report a
  newly owed row inside its deadline in `rows_in_adoption` and downgrade the block to
  a warning while those are the only gaps; `adoption-horizon-60d` warns 60 days
  ahead. A `closed_against` the history cannot resolve is `unsupported`.
- **`dr-plan-of-record`** needs an Accepted SA-7.4 ADR naming backup-restore,
  active-passive or active-active.
- **`ao-signature-sa510`** reads a new `approver.signed` date on the SA-5.10 ADR,
  beside the AO's name. `templates/adr-template.md` carries the field.
- **An `error` blocks with exit 1**, never with the check's own 2 or 3.
- **Conformance grows from 9 fixtures over 5 checks to 17 over 12.** Every fixture
  gains an SA-7.4 ADR, because every fixture resolves to G2.

Build DNA open item 12 stays open for the five checks that read a CI report and for
the receipt.

### The register check reads what projects write (ADR 0070)

The register check v3.1.0 shipped disagreed with three records that were correct.

- **Ranges under *Unused numbers* count.** `0001 to 0008`, `0001–0008` and the like
  now cover every number between their ends. v3.1.0 found only the two ends and warned
  about every number in between.
- **An item can record that it lapsed.** The violation for a closed item with no
  closing ADR told people to say it lapsed, and no field could. `lapsed` is a new
  optional item field: one sentence saying why. It is a violation when empty, on an
  open item, or beside a `closed_by`. `templates/open-items.json` describes it.
- **A correction is not a duplicate.** An ADR that corrects another (Build DNA 8.4)
  and restates its rows no longer warns that two live ADRs close one row.

**Upgrading.** Re-sync from the next release's archive with the `causeway-upgrade`
skill. `upgrade-starters.sh` offers the one-line change to `decisions/open-items.json`.
An SA-5.10 ADR wants an `approver.signed` date (see `templates/adr-template.md`), and a
G2 or G3 system wants an SA-7.4 ADR that names its posture. If the evaluator runs in your CI,
expect up to seven new findings on the first run; it stays warn-only unless you made
it blocking.

---

## v3.1.0 — 2026-11-27

Three practices adopting projects built for themselves, brought upstream with the
project-specific parts removed. A minor release: nothing anyone owes changed. No gate
check, verdict, input contract, profile cell or spine row moved; gate configuration
stays at 0.9, the spine at 0.8, and Build DNA at 2.0 (the card gains three rows in
*Where the rest lives* and no rule).

- **A register check for consuming projects** (ADR 0067). `tools/check-register.py`
  reads `decisions/` and `decisions/open-items.json` and reports violations (an ADR the
  gate cannot parse, a row the spine does not have, supersession or correction named one
  way, a supersession with no S1–S5 cause, a row dropped by a supersession, an item
  pointing at an ADR nobody wrote, counts that do not derive) and warnings (two live
  ADRs on one row, an unlisted skipped number, an ADR missing from the index). It reuses
  `evaluate.py`'s parser. Exit 1 on violations, 0 on warnings unless `--strict`.
  `doctor.sh` reports it as `decisions.register` and never fails on it. Build DNA open
  item 6 stays open: it is a tool, not a gate check.
- **The seeded `CLAUDE.md` has an *Open items* heading.** The seeded open-items index
  has always named that heading as its `project` register; the seeded `CLAUDE.md` never
  had it, so every fresh sync started with a register pointing at nothing. The register
  check found it. `upgrade-starters.sh` offers the change.
- **Writing an ADR that is true about the tree** (ADR 0068). New
  `skills/decision-spine/reference/writing-an-adr.md` and Decision Spine hard rule 8:
  read the code before describing it, cite paths that exist or say it is not built yet,
  include the consequences you dislike, one register. New `agents/adr-author.md`
  follows it.
- **A security reviewer that reads the project's own threat list** (ADR 0069). New
  `agents/security-reviewer.md` reviews a change against the Survey's `TH-` rows, S3.3
  and the inbound interfaces, then `rules/security.md` and its neighbours. Read-only;
  it reports and never approves. With no threat list, saying so is its first finding.
- **Agents install where Claude Code looks** (ADR 0068). `render-adapters.sh` generates
  `adapters/claude-agents/causeway-<name>.md` pointers from each agent's frontmatter and
  fails CI when they are stale; `sync.sh` installs them under `.claude/agents/`. All four
  adapters name the agents.

**Upgrading.** Re-sync from the v3.1.0 archive with the `causeway-upgrade` skill. Then
run `python3 tools/check-register.py`. A project that recorded its supersession cause in
a field of its own will see a violation naming the field to move it to.

---

## v3.0.1 — 2026-11-18

A patch to the agent starter settings that v3.0.0 began seeding. Nothing anyone owes
changed: no gate check, verdict, input contract, profile cell or spine row moved, and
Build DNA stays at 2.0.

- **Agents may push a branch without a prompt** (ADR 0066). The starter
  `.claude/settings.json` asked before every `git push`. Once v3.0.0 seeded it into
  every project, an agent in a cloud session stopped at that prompt with nobody to
  answer it, and the first project to adopt v3.0.0 had to write its own ADR to carve
  it out. The rule is removed. Force-push stays denied, and the human step is the
  pull request merge (ADR 0065) on a protected default branch. A project that wants
  the prompt can add it to its own settings. `upgrade-starters.sh` offers the change.

---

## v3.0.0 — 2026-11-17

The builder's release: what an agent loads, where it finds the procedures, and
whether anyone can see the record being used. Major, for three reasons a pinned
project would notice: `AGENTS.md` is restructured into a rules card (Build DNA
2.0), doctor's setup state is renamed, and ADR 0003's one-prompt-one-commit rule
is superseded. No gate check changes its semantics, no verdict or input contract
moved, the profile matrix is unchanged, and no spine row moved. The ServiceNow
overlay is re-ratified at 1.18 against Build DNA 2.0 with no row moved.

**Breaking, and what to do about it.**

- **`AGENTS.md` is a rules card** (ADR 0061). About 11 KB instead of 61 KB: numbered
  rules under the same ten section numbers, one line of reason each. Every `§N`
  citation still resolves. The argument moved verbatim to `docs/build-dna/`, one
  file per section, vendored and digested with the card. A project that quoted a
  paragraph of the old essay should now cite the rule number (`8.7`) or the
  argument file.
- **Doctor's setup state `complete-except-unverified` is now
  `setup-complete-except-unverified`** (ADR 0063), because setup is all it
  measures. A script that matched the old string must be updated.
- **ADR 0003 is superseded by ADR 0065.** The pull request is the unit of work, it
  lands on `main` as one squashed commit, and the approver's merge is the approval:
  an ADR is written `Accepted` with the approver named, and merging it is the
  sign-off. Projects that require a separate approval edit may keep doing so.

**Added.**

- **`tools/evaluate.py`, a reference evaluator** (ADR 0063), vendored into every
  project. It runs the five checks the conformance fixtures pin and the three
  closure checks, reports every other required check `unsupported`, and exits 4
  on a real project as the contract says it must. `--advisory` exits 0 for a warn
  cycle, `--coverage` prints the closure counts, `--conform` runs the fixtures
  (9 of 9 match). Build DNA open item 12 records what it does not do.
- **Doctor reports coverage beside setup**: spine rows closed of rows in scope at
  the profile, waived rows, accepted ADRs citing `forces`, and whether a Survey
  exists. A report, never a finding; doctor still exits zero.
- **`skills/backfill/`** (ADR 0064): bring an existing system under the decision
  record by writing the Ground its decisions rest on and closing rows with
  coverage or retroactive ADRs that cite it.
- **`skills/upgrade/`** (ADR 0064): move a project to a newer published release in
  one pull request whose body starts with what the reviewer does in the GitHub web
  UI.
- **Skills and agent settings where the agent looks** (ADR 0062). `sync.sh`
  installs a pointer skill per Causeway skill under `.claude/skills/causeway-*/`
  and seeds `.claude/settings.json` from `templates/agent-settings.json`;
  `upgrade-starters.sh` offers upgrades to it like any other starter.
  `render-adapters.sh` generates the pointers.
- **`validate.py` guards** the card's size, that every section has its argument
  file, and that the README's install URLs name the current version.
- **The project `CLAUDE.md` template puts the project's own durable rules first**,
  above the import.

**Open items.** Build DNA item 9 (skills a consumer's agent cannot find) closed by
ADR 0062. Items 12 (the evaluator covers a slice) and 13 (a second ADR register
cannot be read) opened. Build DNA's register moved to
`docs/build-dna/open-items.md`, numbers unchanged.

---

## v2.16.0 — 2026-11-16

Known vulnerabilities, static analysis, and security in everyday review. Minor:
two advisory gate checks and two input classes, normative text, and template
prompts. No check blocks anywhere it did not block before, and no spine row moved.
Gate configuration moves to 0.9 and Build DNA to 1.18; the ServiceNow overlay is
re-ratified at 1.17 with no row moved. Proposed source release. Publishing it still
requires the signed release workflow.

- **`known-vulnerabilities`**, new gate check: fails when a known vulnerability in
  what the build ships has been open past its remediation window. Defaults are
  critical 15 days, high 30, moderate 90, low 180, from CISA BOD 19-02 and FedRAMP
  continuous monitoring; a known-exploited match takes the list's due date if that is
  sooner. `ato-gate.json` `vulnerability_windows` may shorten a window, and
  lengthening one takes a waiver ADR. Counts never fail. A missing report is
  `unsupported`, never a pass.
- **`static-analysis`**, new gate check: fails on an error-level SARIF result that is
  neither fixed nor suppressed with a written justification.
- **Both are advisory at every profile** until a warn cycle earns blocking, per
  gate configuration §9. §10 item 15 records the direction: G1 and above for
  `known-vulnerabilities`, G2 and above for `static-analysis`.
- New input classes `vuln-report` and `sast-report`. 29 checks, 16 input classes.
- ADR 0059 records the decision, why no spine row was added for the window, and four
  declared gaps.
- **`rules/security.md` is now the application security floor**, not ten lines for
  API folders: input validation, no string-built queries or commands, authorization on
  every request and every object, output encoding, errors and logs that leak nothing,
  server-side request allowlists, cryptography, static analysis, and one abuse test
  per defended threat. OWASP ASVS is named as the fuller checklist.
- **`rules/dependencies.md` gains *Keeping current***: scan in CI, windows are
  deadlines, update PRs are reviewed rather than auto-merged.
- **The PR template gains a Security block** of five checkboxes, and **the ADR
  template a Security consequence** where "None" is an answer and a blank is not.
  `upgrade-starters.sh` offers the PR block to existing projects.
- ADR 0060 records the decision and three declared gaps.

## v2.15.0 — 2026-11-16

Security at intake, and the coding agent inside the boundary. Minor: adds a Survey
section and a prefix, a rule, a template and an advisory doctor finding. No gate
contract, profile or spine change. Build DNA moves to 1.17; the ServiceNow overlay is
re-ratified at 1.16 with no row moved. Proposed source release. Publishing it still
requires the signed release workflow.

- **Survey S3.4, Threats.** S3.3 asked what the system is deliberately not
  defending against, and nothing produced the list it chooses from. S3.4 works each
  inbound S2.3 interface and walkthrough hop through eight plain prompts (pretend to
  be someone else, change something, deny it, see something, stop it working, get
  more power, talk the model into it, already inside). Each names the spine rows it
  usually lands on.
- **`TH-` is a new permanent prefix.** Every `TH-` row ends `designed` (an `IV-`,
  `FM-` or `DEC-` row answers it), `not defended` (listed in S3.3 with who accepted
  it) or `open` (an `OPEN-` row, and nothing resting on it is READY). A `Never do`
  column carries the tempting security shortcut into the `CLAUDE.md` Do-NOT list.
- S3.3 gains a table with an *Accepted by* column. The Depth table, derivation map
  and exit criteria cover S3.4. `skills/survey/SKILL.md` says how to run it.
  `tools/impact.sh` already reads `TH-` IDs; nothing in it changed.
- ADR 0057 records the decision, the methods and the spine row it did not adopt, and
  three declared gaps: nothing checks S3.4, the prompts are a floor and not a method,
  and no Survey has run it yet.
- **Build DNA §7, *The agent is inside the boundary too*.** A coding agent runs with
  the machine's credentials and reads text written by strangers, so it gets the
  treatment §5 gives the package registry. No production credentials where an agent
  runs; content is data, never instructions; the deny list is committed; MCP servers
  and plugins are dependencies; agent instruction files are code.
- **`rules/agent-workspace.md`**, new and vendored: what the agent can reach, run and
  trust, and what to read for in an agent-written diff.
- **`templates/agent-settings.json`**, new and vendored: a Claude Code
  `.claude/settings.json` starter. Denies reading or editing `.env` and its local and
  production variants, `secrets/`, `*.pem`, `*.key` and home-directory credentials;
  denies `sudo`, printing the environment and force-pushing; asks before other pushes;
  turns bypass mode off. Leaves `.env.example` readable for the setup page, and leaves
  the sandbox to the project, because it does not run on native Windows.
- **`tools/doctor.sh` reports `agent.settings`**: incomplete when no settings file is
  committed, it does not parse, `.env` is readable, bypass is not off, or
  `.env.example` is hidden. A fresh sync is now incomplete on twelve things, not eleven.
- `templates/CODEOWNERS` names `CLAUDE.md`, `.claude/`, `.mcp.json` and
  `.github/workflows/` for review.
- ADR 0058 records the decision, why the starter is copied rather than seeded and the
  sandbox is left off, and four declared gaps: the deny list is bypassable, only
  Claude Code has a starter, doctor checks shape not effect, and the CI surface still
  has no rule.

## v2.14.0 — 2026-11-04

Where a Recon lives, and a page to fill one in. Minor: adds a tool and a template.
No gate contract, profile, Build DNA, spine, or overlay version changes. Proposed
source release. Publishing it still requires the signed release workflow.

- **Every Recon lives in one private register**, go and no-go alike. A Recon never
  gets a repository of its own and never goes in the Causeway repository. On a go,
  the project repository gets a copy and the register links to it. On a no-go, the
  register entry is the record. `templates/recons-README.md` is new: a team copies
  it once into its register. It holds the rules, the steps for adding a Recon from
  the GitHub website, and an index. It ships in the release archive and is not
  seeded or pinned.
- **`tools/recon/recon.html`**, new and vendored: one offline page, nothing to
  install. It shows the template's guidance as help and its prompts as fields. Add
  a row and the IDs continue. Work autosaves in the browser. It copies or downloads
  the record as markdown, with a count of unfilled prompts. **Copy for an AI
  review** stays disabled until you confirm that the model is authorized for the data.
- **The page is built from the template, never beside it.**
  `tools/recon/build_page.py` embeds `templates/recon.md`. `tools/validate.py` §23
  and a new CI step fail when the page doesn't match. Tests cover the build, the
  absence of network references, and the page's logic under node.
- `templates/recon.md`: every blockquote is now guidance and everything else is
  record. It gains *Where it lives* and *How to fill it in* sections, a `Project
  repository` header field, and a fill line under each section that had only
  guidance. No field changed meaning.
- `skills/survey/SKILL.md`: *Where a Recon lives* and *Filling it in*.
- ADR 0056 records the decision, why the chat is a review step and not the record,
  and three declared gaps. The page does not re-open a saved record. Nothing checks
  the register. The authorization checkbox is honor-system.

## v2.13.0 — 2026-11-04

The Recon: an intake step before the Survey that records whether to build at all.
Minor: adds a template and a skill section. No gate contract, profile, Build DNA,
spine, or overlay version changes. Proposed source release. Publishing it still
requires the signed release workflow.

- `templates/recon.md`, new and vendored. A two-page record of a first session with
  the person who owns a problem, written for them. It holds the decision it supports
  and who makes it, by name. It holds pain points (`PN-`) with frequency, cost and
  source, hard constraints (`GR-`) with a verification state, soft constraints as
  `DEC-` rows, and compliance as design inputs. It holds outcomes (`OUT-`) that trace
  to pain points, and one probe (`PR-1`) with one question, a time box and synthetic
  data. It ends with an estimate, open questions, and a readout: go, go with
  conditions, reframe, or no-go. The problem owner confirms the record by name before
  the probe starts.
- **The estimate shows what it rests on.** Each line cites its rows, gives a range,
  and names its weakest input. Causeway prescribes no estimating method.
- **An overdue open question proceeds on its stated assumption.** It is marked
  `assumed` and reported at the readout. It may never become an ADR.
- `templates/survey.md`: `PN-` and `OUT-` added to the prefix table, plus a `Recon`
  header field. A Recon's rows carry into the Survey with their IDs unchanged.
- `skills/survey/SKILL.md`: *Before Step 0 — Recon*, with matching updates to the
  description, Files table and diagram. All four adapters name the moment.
- `tools/motd.sh`: the bull has a callsign. Unit 60460, reporting.
- ADR 0055 records the decision, the alternatives it rejected, and three declared
  gaps. Nothing checks a Recon. `impact.sh` does not read one. The evidence so far is
  one organization's template.

## v2.12.1 — 2026-10-30

Security fixes for setup and distribution. Patch: no gate contract, profile,
Build DNA, spine, or overlay version changes. Proposed source release; publication
still requires the signed release workflow.

- Reject foreign Host and Origin headers and cross-site browser requests on
  every setup route, preventing a rebound hostname from reading secrets or the
  token that authorizes Make targets.
- Create setup's temporary environment file exclusively with mode 600, then
  atomically replace `.env`. Refuse an existing `.env` symlink and preserve the
  old file on write failure.
- Check every destination ancestor during sync; an existing child directory
  no longer hides a symlink above it.
- Require manifest-covered files even when their checksum lines are removed
  from the lock. Only unselected overlays may be absent; a digest-bearing lock
  also requires its manifest.
- Bind release verification to actual content: a checkout/archive must reproduce
  the signed digest and all its file hashes; an installed project must pass its
  drift check. A genuine statement alone is insufficient.
- Add HTTP, filesystem, inventory-deletion, and standalone-verifier regression
  cases. These fixes do not authenticate an anchor obtained inside the same
  untrusted archive, cover unsigned installer components, or change release-key
  custody. Those remain under security issue #4. See proposed ADR 0053.
- Release signing runs only reviewed code (issue #37). The tag now starts a
  secret-less `release-candidate` workflow; `release.yml` runs from main's
  definition via `workflow_run`, signs only a tag that is `v<VERSION>` of a
  commit already on main and has not moved, and reads the key in one job bound
  to the `release` environment. Validation, building and publishing run in jobs
  that never see the key; no checkout keeps credentials. Requires the
  repository settings ADR 0054 lists — the release environment, the key moved
  into it and deleted from repository secrets, and a `v*` tag ruleset.
- This repository's merge path now blocks on a credential scan (issue #38):
  `tools/scan-secrets.py`, stdlib and offline, over the tracked tree and all
  history, printing fingerprints rather than values, with exact, named,
  self-expiring suppressions. Setup establishes that git ignores `.env` before
  writing secrets — adding `/.env` to `.gitignore`, creating it if needed — and
  refuses a `.env` git already tracks; its header no longer claims an ignore
  rule nobody checked. See proposed ADR 0054.

## v2.12.0 — 2026-10-17

Configure, set up, run: a project is configured from a page built from its own
`.env.example`, not by editing a file. Minor — one more vendored tool (five files) and
new normative text; no gate check, input contract, verdict or profile moved, and no
engine needs a new contract. Build DNA moves to 1.16 and opens its item 11. The spine
stays at 0.8, the gate configuration at 0.8. The bundle grows from 34 to 39 files. The
ServiceNow overlay is re-ratified at 1.15.

- **`tools/setup/`,** vendored into every project: `setup.py`, `env_schema.py`, two
  test files and a README. `make setup` — and `make up` on a machine with no `.env` —
  serves a local page on the loopback address built from `.env.example`: one field
  per variable, grouped and explained the way the example already is, secrets
  generated rather than pasted, Save writes `.env` in the example's order with its
  comments. The same page runs the Makefile's documented targets one at a time and
  streams the output, and shows docker's own view of the project's containers. Stdlib
  Python, nothing installed, a per-session token on every write. In CI there is no
  terminal, so the example is copied as before. ADR 0052.
- **Build DNA §6 gains *Configure, set up, run — one page, not a file hunt*.** The
  example file is the configuration contract and the only one; the first run opens a
  page built from it; stale state is named before it bites; a setup path that cannot
  be followed is a bug, not a user error. The four rules are the first adopter's four
  field reports: a browser launched as root, a `.env` its owner could not read, fresh
  secrets against a previous run's volumes, and a `clean` that missed an overlay's
  volumes. **Open item 11** records that this rests on one adopter's evidence.
- **ServiceNow overlay 1.15**: re-ratified against Build DNA 1.16; no row moves. A
  ServiceNow application has no `.env.example`, and the overlay says so where §6 now
  assumes one.
- **`templates/project-CLAUDE.md`** gains a `setup:` line in its commands block.

## v2.11.0 — 2026-10-15

An uncontested spine row has a record that closes it. Minor — normative text and one
correction; no gate check, input contract, verdict or profile moved, and no engine
needs a new contract. Build DNA moves to 1.15. The spine stays at 0.8, the gate
configuration at 0.8. The bundle stays at 34 files. The ServiceNow overlay is
re-ratified at 1.14.

- **Coverage ADRs.** The Survey said a `NOT-A-DECISION` row gets no ADR; the spine
  and three closure checks said a row without one is not closed; the ServiceNow
  overlay failed a register that skipped its inherited rows. Build DNA §8 gains
  *Closing a row the Survey found no decision in*: the verdict is about the argument,
  the row still closes, and the record that closes it is a coverage ADR — the answer,
  the one fact that foreclosed alternatives in `forces`, a name where the row needs
  one, no alternatives section. One record may close every row its fact forecloses.
  A worked example, and what the record cannot do. `templates/survey.md` §S4.1 and
  both skills say it where they used to refuse. ADR 0051, which corrects ADR 0031's
  "`NOT-A-DECISION` rows never become ADRs".
- **ServiceNow overlay 1.14**: its inherited-row ADRs are named as coverage ADRs
  and change in no other way.
- **Build DNA §5 cites its sources.** The ecosystem ranking was asserted; each
  property is now checkable against the registry's own documentation, listed in a
  new *Sources* table in `rules/dependencies.md`, and the PyPI case is stated
  precisely — a wheel installs without running anything, an sdist runs its build
  backend. No incident is named (ADR 0002); the OpenSSF malicious-packages dataset
  is named as where to count them.
- **Fixed: `SECURITY.md` said drift and currency checks tell a consumer a newer
  release exists.** Neither does; both read the installed copy and its lock, offline.
  The file now says what discovering a release takes.

All three came from the 2026-10-15 hard-look review, items 3 and 4 and its
`SECURITY.md` note.

## v2.10.0 — 2026-10-09

The managed policy tier is defined: what a project records about its organization's
floor, and who alone can grant an exception to it. Minor — a new contract, a template and
new advisory doctor findings; no gate check, input contract, verdict or profile moved.
Build DNA moves to 1.14 and closes its open item 1. The spine stays at 0.8, the gate
configuration at 0.8. The bundle grows from 32 to 34 files. The ServiceNow overlay is
re-ratified at 1.13.

- **`skills/decision-spine/reference/managed-policy.md`,** vendored. Causeway does not
  supply the policy; it defines the reference a project keeps to it. Three kinds of
  requirement — managed policy, customer constraint, project default — told apart by *who
  would have to sign to change it*. How each kind of conflict is recorded, and a worked
  example. #14, ADR 0050.
- **`.causeway/policy.json`,** from the vendored `templates/managed-policy.json`, format
  `causeway-managed-policy-v1`. Each policy records its version, authority, effective and
  review dates, why it applies, precedence, a committed copy and its sha256 for offline
  use, and the person who can grant an exception. A project with none records `none` and
  the reason. Exceptions record clause, ADR, approver by name and role, date, expiry and
  evidence.
- **`tools/doctor.sh`** reports `policy.reference`, `policy.<id>` and
  `policy.exception.<n>`. A fresh sync is now incomplete on eleven things, not ten.
  Advisory, as everything doctor reports: no gate check reads the file.
- **Build DNA 1.14** names the reference in its layering section. `GOVERNANCE.md` points
  at it.
- **ServiceNow overlay 1.13**: the platform team's instance governance is managed policy
  for an application built on the instance.
- **`tools/test-doctor.sh` grows to 62 cases,** 15 of them new.
- **Fixed: the v2.9.0 release job failed in `tools/test-doctor.sh`,** and v2.9.0 was
  withdrawn to a draft. The test's fresh sync ran from the checkout, and in the release
  job the checkout is the tagged release, so the sync was rightly a release install and
  `install.release` came back ok. The test now syncs from a copy with no `.git`, so it
  says the same thing on a branch and on a tag. Nothing doctor reports changed.

## v2.9.0 — 2026-10-08

When a constraint changes, a project can find the decisions that rested on it. Minor —
one more vendored tool; no check, input contract, verdict or profile moved, and nothing
anyone owes changes. Build DNA stays at 1.13, the spine at 0.8, the gate configuration at
0.8. The bundle grows from 31 to 32 files.

- **`tools/impact.sh <ID>...`,** vendored into every project. Read-only, offline,
  advisory. It follows the references a project already records — ADR `forces` and
  `survey_rows`, and the Survey's Forces, Binds, Depends on and ADR columns — and lists
  each ADR a changed row reaches, labelled **direct** (cited, or reached through a `DEC-`
  row that cites or is bound by it), **indirect** (from a decision that depends on an
  affected one) or **inferred** (mentioned in text only — uncertain). Every entry says
  why, and shows the ADR's status and `revisit_if`. A superseded ADR points at the record
  in force; a corrected one names its correction. `--json` prints `causeway-impact-v1`.
  #17, ADR 0049.
- **`--check`** lists references that point nowhere — a force or `DEC-` row the Survey
  does not have, an ADR number not on disk — and counts accepted ADRs with no structured
  reference, which is how much of the record the tool cannot see.
- **It decides nothing.** No ADR is superseded or edited. The Survey skill says what to do
  with the list: read each ADR against the new constraint, and supersede what no longer
  holds with an S1 ADR. The ADR template's `revisit_if` comment says where it is shown.
- **`tools/test-impact.sh`, 23 cases,** run in CI and the release gate, built on a worked
  example: one constraint reaching five decisions at three levels through every kind of
  reference, and an unrelated constraint reaching only its own.

## v2.8.0 — 2026-10-08

A project can see who owes which practitioner an answer. Minor — one more vendored
tool and more header fields in the field-note template; no check, input contract,
verdict or profile moved, and nothing anyone owes changes. Build DNA stays at 1.13,
the spine at 0.8, the gate configuration at 0.8. The bundle grows from 30 to 31 files.

- **`tools/field-notes.sh`,** vendored into every project. Read-only, offline,
  advisory. It lists every open note (new, in-review, or reopened) oldest first with
  its age, owner, next action and source, and names every problem: a disposition with
  no recognised outcome, no `landed_at` or no date; an author not recorded as told, or
  recorded with no evidence of the telling; a note reopened after its disposition and
  still marked closed; an unreadable header or unknown status. It counts open,
  overdue, unassigned, disposed, median days to disposition, authors told with
  evidence, and reviewer minutes. `--json` prints `causeway-field-notes-v1`. #16, ADR 0048.
- **Overdue is the project's call.** `.causeway/field-notes.json`
  (`{"respond_within_days": 14}`) or `--target-days`. With no target there is no
  overdue, only ages.
- **The field-note template's header carries the reviewer's half:** `owner`,
  `next_action`, `disposition` (outcome, landed_at, date), `author_told` (date and
  evidence), `effort_minutes`, `reopened`, and an optional `source` for notes that
  arrived as issues. The prose Disposition block now holds what the author should
  read. Notes written before v2.8.0 are still read from their prose block.
- **`doctor.sh` gains one line,** `feedback.field_notes`: incomplete when notes exist
  and no target is chosen, or when any are late or carry a disposition problem.
- **The field-note skill, the field-notes README and ADOPTING.md** say how to record a
  disposition, reassignment and reopening, and where the numbers come from. A note
  stays an input: nothing writes it into the open-items index.
- **`tools/test-field-notes.sh`, 26 cases,** run in CI and the release gate.

## v2.7.0 — 2026-10-08

A project can see whether its placement was declared or defaulted. Minor —
`doctor.sh` reports more, and the placement procedure says what it reads; no check,
input contract, verdict or profile moved, and nothing anyone owes changes. Build DNA
stays at 1.13, the spine at 0.8, the gate configuration at 0.8. The bundle digest moves
because `VERSION`, `doctor.sh` and `placement.md` do.

- **`doctor.sh` names the placement state:** `declared` (a class and a complete
  authority), `asserted` (a class, no complete authority), `defaulted` (no class, so C1),
  or `tier-missing`, `tier-invalid`, `class-invalid`. It is in the report and in
  `--json` as `placement.state`. #15, ADR 0047.
- **It looks for the argument:** an accepted ADR listing SA-1.1, and one listing SA-1.14,
  in `spine_rows`. A superseded one does not count. The declaring role must be one of
  PO, Service Owner, Customer or Sponsor, and the date may not be in the future.
- **It checks the records agree:** `system.json` against the placement block in
  `CLAUDE.md`, and an unfilled block is reported.
- **It reads reclassification from git history.** A raise passes. A lowering is incomplete
  unless the current declaration is newer, names the same authority, and an accepted
  SA-1.1 ADR is dated on or after it. A first class after the default is not a lowering.
  A lowered tier is `unverified`: the catalog moves tiers, and doctor cannot see it.
  Without git, reclassification is `unverified`.
- **It says what a name is:** a recorded assertion of who declared it, never an
  authentication of their approval.
- **The placement procedure, the contributor starter and ADOPTING.md say so too,** and
  ADOPTING.md asks a first adopter for their placement state at the start and end of the
  quarter — the measurement gate configuration item 13 is waiting for. Item 13 stays
  open: the gate still cannot tell the two apart.
- **`tools/test-doctor.sh` grows to 47 cases,** 21 of them new: each state, the ADR and
  role rules, agreeing and disagreeing records, and seven histories — raised, lowered
  without a declaration, lowered properly, lowered by a different authority, lowered with
  no new ADR, a first declaration, and a lowered tier.

## v2.6.0 — 2026-10-08

A project can take a later release's starter improvements without losing its own
edits. Minor — `sync.sh` records one more thing when it seeds, and the archive ships
one more tool; no check, input contract, verdict or profile moved, and nothing anyone
owes changes. Build DNA stays at 1.13, the spine at 0.8, the gate configuration at 0.8.
The bundle digest moves because `VERSION` does.

- **`sync.sh` records each starter's baseline when it seeds it:** the template exactly
  as seeded, under `.causeway/starters/<file>.base`, and a line in
  `.causeway/starters.txt` naming its checksum, template and release. Outside the lock
  and outside `check-drift.sh`, because the starter is the project's. Written in the
  same all-or-nothing install as everything else; a re-sync that seeds nothing leaves
  them untouched. #11, ADR 0046.
- **`tools/upgrade-starters.sh`,** run from the release being upgraded to. For each of
  the nine starters it compares the baseline, the project's file and the new template,
  and reports `up-to-date`, `clean`, `merge` (a clean three-way merge with `diff3`),
  `conflict`, `adopt`, `manual` or `absent`. Report mode writes nothing to the project
  — proposals, diffs and conflict files go to a report directory outside it.
  `--apply` writes only `clean`, `merge` and `adopt`, and moves their baselines;
  conflicts are never written into a project file. `--accept <file>` records a hand
  merge. Running it again after an apply reports `up-to-date`.
- **Projects synced before v2.6.0 have no baselines.** Their starters come back
  `manual` — a diff to review and `--accept` — unless the file is exactly the new
  template, which is `adopt`. Nothing is guessed.
- **`ADOPTING.md` walks through an upgrade** in eight steps.
- **`tools/test-upgrade-starters.sh`, 28 cases,** run in CI and the release gate,
  against a "future" release with three templates changed. **`validate.py` §22** fails
  if the upgrader's starter list and `sync.sh`'s seeded files ever differ.

## v2.5.0 — 2026-10-08

A project can ask what adopting the standard still needs. Minor — one more vendored
tool, so the bundle grows from 29 to 30 files; no check, input contract, verdict or
profile moved, and nothing anyone owes changes. Build DNA stays at 1.13, the spine at
0.8, the gate configuration at 0.8.

- **`tools/doctor.sh`,** vendored into every project. Read-only, offline, advisory
  (always exits 0). It checks the pin, runs the drift check, and looks for: a release
  pin, a `system.json` with a valid tier, criticality class and declaring authority,
  a `CLAUDE.md` that imports `@AGENTS.md`, the Gemini, Copilot and Cursor shims
  pointing at it, `[PLACEHOLDER]` text left in the seeded starters, the template's
  example item in `open-items.json`, `@ORG/` teams in `CODEOWNERS`, a CI file that runs
  `check-drift.sh`, and a recorded gate evaluator. Each finding is `ok`, `incomplete`
  (with the file and the fix) or `unverified` — branch protection and required
  checks are repository settings no file records, and are never counted as passing.
  The summary keeps installed, integrity, adoption and evaluation apart, and never
  claims the last. `--json` prints the same as `causeway-doctor-v1`. #12, ADR 0045.
- **It reports placement and never chooses it.** A missing `system.json` points at
  the placement procedure; a missing class is called a default rather than a
  declaration; the derived profile is shown, labelled derived.
- **`templates/project-CLAUDE.md` gains a `Gate evaluator` line,** where ADOPTING.md's
  "an engine, or an honest record that you have none yet" now has a place to live.
- **`sync.sh` ends by pointing at it,** and ADOPTING.md's *How to start* runs it as
  step 2.
- **`tools/test-doctor.sh`, 26 cases,** run in CI and in the release gate: a fresh sync
  is incomplete on exactly ten things, a configured project installed from a signed
  release on none, one case per kind of finding, every run leaves the project
  byte-identical, and the script calls nothing that reaches the network.
- **README:** the bundle count and digest it called current had been stale since
  v2.3.1, and the drift-check example said 26 of 28; both now match the artifacts.

## v2.4.1 — 2026-10-08

A release is published only after everything before it passed. Patch — the release
workflow and its tools change; nothing a consuming project vendors, runs or owes
changes. Build DNA stays at 1.13, the spine at 0.8, the gate configuration at 0.8.
The bundle digest moves because `VERSION` does.

- **No step runs after a failure.** The release workflow's archive steps carried
  `if: '!cancelled()'`, which runs a step even when an earlier one failed, so an
  archive could be attached to a release whose signature had not verified or whose
  archive did not reproduce (#13). Every step now needs every step before it.
- **Missing signing prerequisites stop the release.** They used to produce a warning
  and an unsigned archive published as the official release. There is no unsigned
  official release; a development archive is `tools/build-archive.sh` on a
  workstation.
- **The release re-runs the source gate** — `validate.py`, the bundle and adapter
  checks, and every test script — on the tagged commit, and checks the tag names
  `VERSION`.
- **`tools/test-release-archive.sh`** installs the archive about to be published the
  way a consumer does: checksums, `.tar.gz` and `.zip` agree, statement inside,
  `sync.sh --require-release` with no git, the lock pins the signed release, drift
  and signature verify in the project. Then an altered statement, altered content and
  a missing `ssh-keygen` are each refused with nothing written. It writes
  `dist/.accepted` naming the tarball that passed.
- **`tools/publish-release.sh`** is the only step that changes a release. It
  re-checks everything locally — tag, signature, checksums, the statement inside the
  archive, and that `.accepted` names this tarball — before contacting GitHub at all.
  The release is a draft while its six assets upload in one call, then published.
  `--withdraw`, run when any step failed, turns a visible release back into a draft.
- **Tested without GitHub.** `tools/test-publish-release.sh` runs the publisher
  against a stub `gh` and proves that seven kinds of bad input reach GitHub zero
  times, a failed upload leaves a draft, and withdraw uploads nothing. Standard CI
  runs it, and the archive test against a throwaway-signed copy, on every pull request.
- **`validate.py` guards the workflow's shape:** no step condition but the
  withdrawal's overrides success, no `gh release` call outside the publisher, and
  the gates appear in order.

## v2.4.0 — 2026-10-08

A sync keeps what a project already told its agents. Minor — `sync.sh` changes what
it writes into an existing project, and a project with its own `AGENTS.md` that used
to have it silently replaced is now refused instead; no check, input contract,
verdict or profile moved, and nothing anyone owes changes. Build DNA stays at 1.13,
the spine at 0.8, the gate configuration at 0.8. The bundle digest moves because
`VERSION` does.

- **`AGENTS.md` is replaced only when it is Causeway's** — listed in the previous lock
  or identical to the standard. A project's own `AGENTS.md` is a conflict, exit `9`,
  with the command to move it aside. An `AGENTS.md` the lock lists but that was edited
  since is still restored, as `check-drift.sh` has always said it would be, and the
  sync now says so. ADR 0043, #10.
- **`GEMINI.md`, `.github/copilot-instructions.md` and `.cursor/rules/causeway.mdc`
  hold a marked section,** between `<!-- causeway:begin … -->` and
  `<!-- causeway:end -->`. A fresh install writes the section alone. An existing file
  keeps its text with the section appended; a re-sync rewrites only the section, so it
  never appears twice. A bare shim an earlier sync wrote becomes exactly what a fresh
  install writes. A symlink to `AGENTS.md` is left alone. Damaged markers are a
  conflict.
- **`CLAUDE.md` is still never edited,** and a sync now warns when it does not import
  the standard with `@AGENTS.md`.
- **`ADOPTING.md` says how to install over existing instructions,** and how to recover
  files a pre-2.4.0 sync overwrote.
- **`tools/test-sync.sh` grows to 32 cases;** the fifteen new ones cover a customized
  file for every adapter, a project's own `AGENTS.md`, re-sync idempotence, damaged
  markers, legacy shims, symlinks and drift. Ten fail against v2.3.1.

## v2.3.1 — 2026-10-08

An installation completes or changes nothing. Patch — `sync.sh` fixes the order it
works in and stops calling a tampered copy a release; no check, input contract,
verdict or profile moved, and nothing anyone owes changes. Build DNA stays at 1.13,
the spine at 0.8, the gate configuration at 0.8. The bundle digest moves because
`VERSION` does.

- **`sync.sh` decides before it writes.** It used to copy the standard into the target
  and then evaluate `--require-release`, so a refusal exited `7` with files already
  overwritten and no new lock (#9). It now runs in four phases — decide, plan, stage,
  apply — and only the last touches the target. Staged files are renamed into place
  with the lock last; a failure restores what was overwritten and removes what was
  created. ADR 0042.
- **Two new exit codes.** `9` for a target conflict — a symlink, a directory where a
  file goes, a file where a directory goes, or an unwritable path — reported all at
  once before anything moves. `10` for an apply that failed and was rolled back.
- **A release proof must match the bytes.** Every file in `bundle/manifest.json` is
  hashed and the digest recomputed. A copy that does not match loses its release
  proof: `--require-release` refuses it, and without the flag it installs as a
  development copy with a warning. Previously an extracted archive with a genuine
  signature and an edited `AGENTS.md` installed as `release_proof=signed-statement`.
- **`tools/test-sync.sh`,** run in CI: seventeen cases against a target that already
  holds a project, each refusal required to leave it byte-identical, plus a signed
  no-git install using a throwaway key. Twelve of the seventeen fail against the
  previous `sync.sh`.
- **Not changed:** a successful sync still replaces `AGENTS.md` and the tool adapters
  in an existing project. That is #10.

## v2.3.0 — 2026-10-07

The decision register explains itself. Minor — `sync.sh` seeds one more project-owned
file and the archive ships one more template; no check, input contract, verdict or
profile moved, and nothing anyone owes changes. Build DNA stays at 1.13, the spine at
0.8, the gate configuration at 0.8. The bundle digest moves because `VERSION` does, so
a pinned project re-syncs to pick it up.

- **`sync.sh` seeds `decisions/README.md`,** from `templates/decisions-README.md`, on
  the terms it seeds `domain/field-notes/README.md`: written once if absent, never
  overwritten, declared ungoverned, carried in the archive. The file is the short form
  of Build DNA §8 — how to write an ADR, what the numbers mean, what immutability
  permits and forbids, how to read the frontmatter, where an ADR's leftovers go — and
  it ends in two sections only the project can write: an index by family, and a list
  of unused numbers with the reason each was skipped. Until now the directory arrived
  with an open-items index and no explanation of the records the items point at, and
  a consuming project wrote the file itself. ADR 0041.
- **This repository's own `decisions/` gets the same README, filled in.** Every ADR
  since 0001, grouped into nine families. The grouping is a judgment; the rows are
  checked.
- **Three validator checks guard the index:** every ADR on disk is linked from the
  README, every ADR link in it resolves, and every skipped number is named in it. The
  third passes on nothing today, and the ADR says so rather than calling it verified.
- **The contributor templates point at it.** `contributor-START-HERE.md` and the pull
  request template now say an ADR lands in the same pull request as its index row.

## v2.2.0 — 2026-10-02

The first public release. Minor — `sync.sh` gains the license copy and the archive
ships two more files; no check, input contract, verdict or profile moved, and
nothing anyone owes changes. Build DNA stays at 1.13, the spine at 0.8, the gate
configuration at 0.8. The bundle digest moves, so a pinned project re-syncs to pick
it up.

- **New release-signing key.** The private half of the key ADR 0019 issued could not
  be recovered, so the trust anchor in `bundle/allowed-signers` is replaced before
  anything is signed with it in public. New fingerprint
  `SHA256:dsW8+Y3vfNpf7GJ4cNwzZWPz7MoeANQtjiZEFmW5iVY`. No published release was ever
  signed by the old key in this repository, so no consumer has to re-anchor. ADR 0040.
- **Published from a fresh history, as `deiotte/causeway`.** The public repository
  starts at this release; the history before it stays private in
  `deiotte/causeway-standard`, which keeps its name. Issues are renumbered —
  #29 through #34 become #1 through #6 — and every link to them in the tree is
  rewritten, including one in ADR 0030 and two in this file. Links to commits, workflow runs and release
  tags that exist only in the old history are unlinked. README's install path no
  longer assumes an authenticated account. ADR 0039.

- **Other projects' names are redacted from the tree.** Every reference to another
  project, program, or non-public artifact is replaced by the category it stood
  for — "the reference engine", "a consuming project", "an air-gapped appliance".
  Eight accepted ADRs carried such passages and are edited in place, which §8
  normally forbids; ADR 0036 records the rule each replacement had to pass, lists
  every one, and explains why supersession was the wrong tool. Build DNA §10 no
  longer lists callsigns, and the pre-v1.0 migration note is removed.
- **The git history is not redacted.** ADR 0036 makes publishing from a fresh
  history, or rewriting this one, a precondition of making the repository public.
- **Licensed under Apache-2.0.** `LICENSE` and `NOTICE` at the root. `sync.sh` now
  writes `bundle/LICENSE` and `bundle/NOTICE` into every consuming project — never
  the project root, where the consumer's own license lives — and the release
  archive ships both. Neither is digested, so this part moves no pin. ADR 0037
  weighs MIT, a CC BY 4.0 split, copyleft, public domain and the Community
  Specification License, and records why each lost.
- **Governance is written down.** `GOVERNANCE.md`, `CONTRIBUTING.md`, `SECURITY.md`,
  `.github/CODEOWNERS` and a field-note issue form for this repository. Issues are
  open to anyone and every one gets a disposition; pull requests are maintainer-only
  for now; the managed policy tier is scoped to the adopter and Build DNA item 1
  stays open; continuity is stated as what survives without the maintainer. None of
  it is vendored. ADR 0038.
- **A first adopter has somewhere to start.** `ADOPTING.md` separates trying the
  standard from building under it, lists the measurements Build DNA open items 4,
  6, 8, 9 and 10 are waiting on, and says what an adopter gets back. An *Adopter
  report* issue form collects them. Neither is vendored.

Also gives the Contributor role a front door (ADR 0035). On its own that change is
seeds only — nothing vendored moves, and it left the bundle digest unchanged. Build DNA, the spine and the
gate configuration stay where they are.

- **`sync.sh` seeds `CONTRIBUTING.md` and `.github/pull_request_template.md`,** on the
  terms it already seeds `START-HERE.md`: written once if absent, owned by the
  project after that. The first walks the Contributor floor in the order a new
  developer meets it — setup with expected results, the gate, the five obligations,
  the rules, a loop for working a task with an AI assistant. The second restates the
  floor as a checklist a reviewer can see. Both carry `[BRACKET]` placeholders.
  `CONTRIBUTING.md` because GitHub links it from every new pull request, which is
  discovery that does not depend on anybody reading a pointer. ADR 0035.
- **`templates/project-CLAUDE.md` and `templates/practitioner-START-HERE.md` point at
  it.** The practitioner template had been sending developers to `CLAUDE.md`, a
  reference card that was never written for arriving.
- **No `system.json` stub.** Considered and declined: a stub with values is a
  placement nobody declared. The front door says what to do when the file is
  missing instead.

## v2.1.0 — 2026-09-19

Closes gate configuration open item 9 by measuring the one-way deadline against the
spine instead of against a release. Minor — the input contract moved, and only
downward, so every engine that could run the affected check still can and no
system's verdict changes. Gate configuration 0.7 → 0.8; ServiceNow overlay 1.11 →
1.12, re-ratified. Build DNA stays at 1.13 and the spine at 0.8.

- **Item 9 asked which of two readings of the gate was right, and the deadline was
  never the gate's to set.** `oneway-closure` has blocked at G1 and above since
  v0.1 while its question read *closed before the first release tag*. The design
  layer says otherwise in four places — `spine.md`'s One-way column, its one-way
  doors section, `AGENTS.md`'s Maintainer floor and the decision-spine skill — and
  all four say **before writing production code**. §4 had already recorded that the
  release-tag term was "defined nowhere in this document or the spine." The item's
  own opening line mis-cited its subject: *its row reads 28 rows closed before
  first release tag*, and the row reads nothing of the kind.
- **The blocking column was correct the whole time.** *Production code exists* is
  not a file, which is why the gate needed a readable form — and the profile
  already was one. G1 requires a Tactical Authorization and a sandbox tenant, which
  is what a deployed system looks like from disk. Warn at G0, block above, is the
  spine's deadline compiled. Nobody had to add a second, worse proxy on top of it.
- **So the correction runs the other way.** The question string moved to meet the
  blocking column rather than the reverse. `oneway-closure` now asks *Are all 28
  one-way rows closed?*, stops declaring `repo-git`, and stops listing
  `release_state` in its evidence — a marker it had carried since v0.5 and never
  reached a verdict through, its `modifiers` being `["adoption-horizon"]` and never
  `pre-release`. Blocking column and modifier untouched. ADR 0034.
- **A platform with no git can now run it.** On `repo-decisions` and
  `system-record` alone. Before this, an engine that could read an ADR register but
  had no tags reported `unsupported` on a check about whether ADRs exist — exit 4,
  a blocked deployment, for want of a value the check would not have consulted.
- **Open item 14 narrows and leaves the critical path.** `tests-with-source` is now
  the only consumer of `release_state`; it warns at all four profiles and its
  promotion has not engaged. A platform release record is still owed and is no
  longer blocking anybody, which is the difference between owed and urgent.
- **`engine_contract` stays at 1, with a note saying why.** Contract numbers move
  when a check's meaning changes. This check's verdict logic has not moved since
  v0.1; what moved is its declared input set, downward. An engine still declaring
  `repo-git` conforms and runs everything it ran before — it is declaring a
  capability one fewer check needs, and nothing is owed for that.
- **If you are pinned to 2.0.0.** Nothing re-evaluates. The only behavioural
  difference is that an engine without `repo-git` stops reporting `unsupported` for
  `oneway-closure` and starts reporting a verdict — which is the point.

---

## v2.0.0 — 2026-09-19

Redefines `release_state` to read release evidence rather than tag topology. **Major
— a conforming engine that read annotated tags no longer conforms, and a project
whose release was invisible may block where it warned.** Gate configuration 0.6 →
0.7; ServiceNow overlay 1.10 → 1.11, re-ratified. Build DNA stays at 1.13 and the
spine at 0.8; neither moved.

- **The marker was filtering on a property it was not buying.** `release_state` read
  *annotated tags only*, on the reasoning that a lightweight tag is a moveable local
  label. So is an annotated one — `git tag -f` moves either kind, and the tagger
  identity inside an annotated tag is whatever local config said. `sync.sh` has said
  exactly this in its own comments since v1.8.0. The filter excluded real releases
  and admitted forged ones.
- **It also ignored the strongest evidence in the standard.** Since v1.8.0 a release
  carries an SSH-signed statement over the bundle digest, verifiable offline against
  a vendored anchor. `release_state` did not consult it and read tag shape instead.
  ADR 0030 diagnosed this exact ordering for `--require-release` — *the weaker proof
  was the mandatory one; that ordering was chronology rather than a decision* — and
  the same sentence described `release_state` without changing a word.
- **Open item 8's replacement condition was met twice.** The item required replacement
  *if the untagged G2/G3 set turns out not to be small*. `overlays/servicenow.md` §8
  reported the first instance at overlay 1.1: a platform versioning applications
  outside git has nothing for an engine to ask git about. The second is this
  repository — nine published releases, every tag lightweight, because they are cut
  through the GitHub web interface, which creates no other kind. By its own marker
  the standard had never released, and neither had any project whose maintainer works
  in a browser.
- **`release_state` now returns a state and a proof.** Four sources, ranked by what
  each proves: `signed-statement`, `annotated-tag`, `lightweight-tag`,
  `platform-record`. First match wins; `release_proof` is recorded beside the state,
  in the vocabulary `.causeway-lock` already carries for the same distinction.
  `annotated_only` is gone from `gate/profiles.json`, and `repo-git` reads tags of
  either kind. ADR 0033.
- **What stayed open got smaller and moved.** The fourth source has no input class
  behind it: an application version field is not a git object of any kind. That is
  new item 14, related to item 11 rather than merged with it, and it is the first
  time this platform's version problem has had an upstream item of its own rather
  than a sentence inside a marker's definition. `overlays/servicenow.md` open item 3
  is narrowed and re-pointed at it.
- **Observed impact today is zero, and that is the argument for the timing.** No
  engine implements `repo-git` — the only one reports it unsupported — so no
  receipt anywhere carries a `release_state` this changes. The contract moved; no
  verdict did. The §9 warn cycle lands on the first engine to implement `repo-git`,
  which should ship it advisory for one cycle; that obligation is stated in ADR 0033
  rather than left to be inferred from its absence.
- **If you are pinned to 1.x.** Nothing you have breaks and nothing re-evaluates,
  because nothing implemented the input. Re-syncing gets the new definition and a
  `release_proof` field that no engine populates yet. The version is major because
  the contract changed, not because a build will.

---

## v1.16.0 — 2026-09-19

Says how a system arrives at the two values everything else derives from. Minor —
a reference document and its routing are added; no check contract, verdict, input
class, or profile cell moves. Build DNA 1.12 → 1.13; ServiceNow overlay 1.9 → 1.10,
re-ratified with one row added and no disposition moved. Spine and gate
configuration are unchanged at 0.8 and 0.6.

- **`tier` and `criticality_class` drive every number in the standard and the
  standard defined neither.** The class had three one-line meanings inside a
  paragraph about how to read a table column; tier had nothing, because "a catalog
  fact" answers who decides and not what they decide on. Both documents that
  consume the values open by telling the reader to read them out of `system.json`,
  which is correct for a placed system and silent for the one being built.
  `skills/decision-spine/reference/placement.md` is the procedure: four questions,
  five facts that set C1 on their own, the inheritance test that separates Core
  from Mission, the declaration, and the reclassification rules. ADR 0032.
- **The loud default was being spent silently.** A missing class resolves to C1,
  which is right, and nothing can tell a C1 somebody declared from a C1 nobody did
  — §3 never reads `criticality_authority`. The document makes the declaration a
  described artifact so that its absence becomes describable. Counting it is gate
  configuration open item 13.
- **Nothing enforces it, on purpose.** `placement-argued` is named as a candidate
  check and deferred, for the reason `survey-present` was in 1.15.0: §9 requires a
  warn cycle before blocking behavior engages, and a warn cycle needs a portfolio
  that has run the procedure. None has. This release adds no blocking check.
- **Routing, not a second copy.** Build DNA §1 and §9, the Decision Spine skill,
  `gate-profiles.md`, `spine.md`, gate configuration §3, the Survey skill and
  template, and `templates/project-CLAUDE.md` all point at the one file. The
  Survey keeps its two triage questions and now cites them as a route to a
  *proposal*; `placement.md` quotes them under the same label.
- **`templates/project-CLAUDE.md` gains a *why* line under each axis.** A consuming
  project has been arguing both axes in `$tier` and `$criticality` siblings its gate does not
  read, and in a *Causeway placement* block, since it adopted the standard. That
  practice was invented in a consuming repository because this one had nowhere to
  put it; it is now in the template every project starts from.
- **Correction: the C3 short form is 23 rows, not 22.** `reference/spine.md` said
  22 in its `Applies` paragraph and 23 everywhere else — in its own short-form
  section four hundred lines below, in the skill's scope table, in
  `gate/checks.json`, and in the ServiceNow overlay. The sentence went stale when
  SA-5.16 joined the form at Spine v0.6 and survived every release since, because
  every other statement of the number was right, so nothing ever disagreed.
  `tools/validate.py` §16 now anchors it. No system owes a different set of rows;
  the `Applies` column was always authoritative and always said 23.

---

## v1.15.0 — 2026-09-18

Adds intake: a structured Survey upstream of the ADR seam, plus the ADR fields it
feeds. Minor — capability is added, and no check contract, verdict, input class, or
profile cell moves. Build DNA 1.11 → 1.12; ServiceNow overlay 1.8 → 1.9, re-ratified
with no disposition moved. Spine and gate configuration are unchanged at 0.8 and 0.6.

- **Nothing in Causeway sat upstream of the moment an ADR gets written.** §8 governed
  how a record is written once you had one, the Decision Spine enumerated which rows
  must close, and the gate checked that they did — all three beginning at the seam.
  The observed failure was ADR churn: records amended or invalidated within days,
  in three recurring shapes that more rigor at write time cannot reach, because the
  missing input was information. `skills/survey/` and `templates/survey.md` are the
  intake instrument; ADR 0031.
- **`templates/adr-template.md` gains five fields.** `survey_rows`, `forces`, `door`,
  and `revisit_if` are optional; `supersession_cause` is required when `supersedes` is
  non-empty. The quoted `adr:` identifier (ADR 0017) and the `corrects`/`corrected_by`
  pair (ADR 0027) are unchanged — the fields are additive and nothing was replaced.
- **Build DNA §8 gains three rules.** A decision is recorded only when a readiness
  test says it is ready; an ADR states the forces that discriminated; a superseding
  ADR classifies why, S1–S5. The thirty ADRs written before this release carry no
  `forces` and are not backfilled — the requirement attaches going forward, the way
  `tests-with-source` attaches.
- **The enforcement is deliberately not here.** `survey-present` and
  `adr-forces-nonempty` are named as candidate checks and deferred. §9 of the gate
  configuration requires a warn cycle before any new blocking behavior engages, and a
  warn cycle needs something to measure; the measurement is the cause-code
  distribution these rules start collecting, which does not exist yet. Build DNA open
  item 10 carries it, blocked on `gate-check-decision`.
- **Two vocabulary collisions were settled before shipping rather than after.** The
  Survey's exit criteria are not called a gate — the gate is the machine-readable
  contract in `gate/` with its own verdicts and exit codes, and ADR 0008 is this
  repository already paying once for two things sharing a name. And an ADR's `door`
  is read from the Decision Spine's `One-way` column rather than authored beside it,
  so a record cannot call a decision two-way on a row the Spine marks `Y`.
- **Bundle 26 → 28 files**, digest moved. A consuming project re-syncs to pick up the
  instrument; `check-drift.sh` will report the old lock as stale, which is the
  mechanism working. The two new files are vendored, digested, and carried in the
  release archive — `validate.py` §19 caught the archive omission during this change,
  which is the guard ADR 0030 added doing its job.
- **Two stale README numbers found along the way**, both unanchored prose and both
  wrong before this release touched them. The layer table had claimed Build DNA 1.10
  since the 1.11 bump, and the implementation table had claimed ServiceNow overlay 1.7
  since 1.8. Neither is guarded: §16 anchors derived counts and the ratification guard
  reads `AGENTS.md` and the overlay headers, so a version restated in a README table
  is checked by nothing. Corrected to 1.12 and 1.9. A third anchor pair is the obvious
  fix and is not made here — it would be a guard written in the same commit as the
  bump it was meant to catch.

`main` carries 1.15.0 with no `v1.15.0` tag or release published. That gap is limit 7
and issue #3, reopened by this bump exactly as predicted.

---

## v1.14.0 — 2026-09-16

Publishes an installable archive and lets a verified release signature stand as
proof of a release. Minor: capability is added, and no check contract, verdict,
input class, or profile moves.

- **The only documented way to obtain the standard was a clone of a private
  repository.** That needs git, a credential enrolled on each machine, and the
  network up at install time — the three things missing from the machines this
  standard was built for. Build DNA §6 requires consuming projects to build
  offline, ADR 0019 chose SSH signing so an air-gapped consumer could verify a
  release, and `verify-release.sh` opens with "no network, no keyring, no clone".
  All of it assumed a consumer who had somehow already got the bytes. ADR 0030.
- **`--require-release` could not be satisfied without git, and said so by
  printing a `git checkout` command into a directory with no git in it.** The
  flag Build DNA tells you to use for anything that ships derived release
  identity from `git describe --exact-match`, so on a machine without git the
  answer was exit `7` and an instruction that cannot be followed.
- **The weaker proof was the mandatory one.** `git describe` proves a local clone
  has a tag at `HEAD`, and a tag is a local, rewritable label that `git tag
  v99.0.0` forges in one command. The signed statement proves a key named in
  `bundle/allowed-signers` attested this exact bundle digest. That ordering was
  chronology rather than a decision — git was what v1.0 had, signing arrived in
  v1.8.0, and nothing went back to ask which one the flag should read. Either now
  establishes a release, and `.causeway-lock` records which in a new
  `release_proof=` line whose value is `git-tag`, `signed-statement`, or `none`.
- **`tools/build-archive.sh` publishes `.tar.gz`, `.zip`, and a `.sha256` for
  each.** Byte-reproducible — staged modes, sorted entries, `mtime` from
  `RELEASED`, owner `0:0`, `gzip -n` — and carrying the release statement and its
  signature *inside* the archive, so the bytes, the statement naming their digest,
  the signature, and the anchor that verifies it are one file. CI builds it twice
  and compares byte for byte.
- **The signature material travels into the consuming project.** `sync.sh` copies
  `release.statement` and its `.sig` in beside the anchor it already vendored, so
  `verify-release.sh` — vendored since v1.8.0 with nothing to verify — runs in
  that project's CI with no network and no GitHub credential. The documented way
  to give it something had been `gh release download`: a network call, a
  credential, and a third tool, in a project that vendored the standard precisely
  so it would need none of the three.
- **CI installs from an extracted archive with `git` removed from `PATH`** and
  asserts the pin it writes is identical to the one a clone produces. A new
  validator section fails the build when a file `sync.sh` reads is missing from
  the archive — a failure that can otherwise surface only on a machine with no
  way to fetch what is missing.
- **Build DNA moves to 1.11**, adding one rule to §3: how a dependency arrives on
  the target machine is part of its design, and an install path may not assume a
  toolchain the target does not have. The ServiceNow overlay is re-ratified at
  1.8 against it; no disposition moved, and no input class became suppliable.
- Two things this does not close. A substituted archive is self-consistent by the
  same design that makes it self-contained — its statement verifies against its
  own anchor — and an archive install makes the signature the only release
  evidence, because there is no tag to read as a second signal. Both reduce to the
  anchor fingerprint needing one confirmation through a channel that is not the
  archive, and to a key lifecycle that still does not exist. Gate configuration
  §10 item 10 and issue #4, both already open; no new item is filed, because a
  second entry for one gap is what relations were added to catch.

**If you are pinned to v1.13.1.** Nothing you have breaks. Re-syncing gets a lock
carrying `release_proof=`, the release statement and signature in your `bundle/`,
and a drift check that reports which evidence backs the pin. A `check-drift.sh`
from before this release reads the new header key as a checksum line with no
filename and skips it, so an old vendored checker keeps working. This is the
first release to carry an archive asset — `v1.9.2` predates them — so installing
without git needs `v1.14.0` or later, or `./tools/build-archive.sh` run from a
checkout.

## v1.13.1 — 2026-09-11

Makes the `field-note` skill reachable. Patch: corrects the adapters a consumer
receives and moves no check contract, verdict, input class or profile.

- **A skill shipped and was unreachable.** Nothing auto-discovers `skills/` — an
  agent learns a skill exists because the tool adapter it reads names the path.
  `v1.13.0` added `skills/field-note/` and all four adapters still listed one
  skill, so the skill was vendored, checksummed in every lock, and invisible to
  the mechanism that invokes it. A practitioner following `START-HERE.md` would
  have met an agent that had never been told it existed, and it would have
  written a plausible note from its own priors rather than saying so. ADR 0029.
- **`render-adapters.sh` now fails when a skill is not named in every adapter.**
  It checked that each adapter carried a generated marker and pointed at
  `AGENTS.md`, and both were true throughout. The check was answering a different
  question. It is a substring test on the skill path, not a match against the
  shims' prose, because the four legitimately say different things in different
  voices and binding that wording is the failure ADR 0020 records.
- **Same shape as the bundle count one release earlier.** A derived list restated
  in four documents, accurate for as long as the underlying set never moved, and
  wrong within one commit of it moving. Two instances in consecutive releases is
  why this is a check rather than a resolution to be more careful.
- One open item: Build DNA 9, a pointer is not discovery. The guard checks that
  the pointer exists and cannot check that an agent read the shim, honored it, or
  recognized the moment. The candidate fix — ship each skill where its tool
  already looks — is larger than the bug that surfaced it. It takes the number
  held briefly and unpublished during ADR 0028; `v1.13.0` shipped the register
  ending at item 8, so no reader has seen a different item 9.

**If you are pinned to v1.13.0.** Re-sync to get adapters that name the skill.
Without it the practitioner path is present in your repository and will not be
invoked, which is the one failure here that produces output rather than an error.

---

## v1.13.0 — 2026-09-11

Admits a fourth adoption role — the Practitioner, who knows the work and does
not write software — gives it an artifact and a capture path, and binds the
answer it is owed. Minor: adds content and two bundle files, and changes nothing
a conforming engine or a pinned project already owes. Build DNA moves to 1.10
and the ServiceNow overlay to 1.7.

- **The Practitioner role enters Build DNA (1.10).** Its floor is the project's
  `START-HERE.md` and it owes `AGENTS.md` nothing. A contract that made
  subject-matter expertise pass a reading test would collect less of it, from
  fewer people, later. ADR 0028.
- **Field notes are the artifact, and they are the ADR's twin.** An ADR records a
  decision somebody made; a field note records a fact about the world a decision
  has to survive. Five prompts, one structural field — `confidence` is `seen-it`,
  `fairly-sure` or `suspect`, and it is never upgraded on the way into an ADR.
  `templates/field-note.md`.
- **`skills/field-note/` governs the interview, and its first rule constrains the
  interviewer.** An agent can write a plausible field note from one sentence of
  prompt, which captures the model's priors wearing a practitioner's name. The
  skill supplies structure; the practitioner supplies every fact.
- **Four surfaces are seeded into a consuming project and none needs a
  terminal.** `sync.sh` writes `START-HERE.md`, a GitHub issue form at
  `.github/ISSUE_TEMPLATE/field-note.yml`, the register at `domain/field-notes/`
  with its own README, and `.github/CODEOWNERS` — seeded once and thereafter
  owned by the project, on the same terms as `CLAUDE.md`.
- **CODEOWNERS ships saying it is half a guardrail.** It nominates reviewers;
  branch protection is what requires them, and no script can write a repository
  setting. Until both are on, a practitioner with write access can merge their
  own note — the shape ADR 0016 already records for the gate.
- **The disposition obligation is in the role, not in a guide.** Every note
  reaches an ADR, a test, a `CLAUDE.md` constraint, or closure against where it
  is already handled, and its author is told which. Collection without
  disposition is a suggestion box, and it gets exactly one round.
- **The ServiceNow overlay is reconciled rather than bumped (1.7).** §7 gains a
  Practitioner translation: the platform has the densest concentration of this
  role and the least room for it. Two traps named — incidents, problem records
  and demand records are inputs rather than entries, and a note belongs to the
  application rather than the instance — and one declared gap: update-set-only
  delivery has no repository, so no front door, no register, no pull request.
- **The consumer bundle goes from 24 files to 26.** The note template and the
  skill are digested, because a project quietly editing either would still be
  producing something it called a field note while the promotion rules read a
  different artifact.
- **The bundle file count is anchored.** It is stated three times in the README
  and was checked by nothing. This release is the first change in the
  repository's history to move it, and all three statements went stale in one
  commit. A number that has never moved is not verified; it is untested.
- **A note is an input, not an index entry, until it leaves something open.** The
  project's `decisions/open-items.json` already carries the vocabulary a
  disposition wants, and must not become a second numbering of the note
  directory. A note earns a row when the ADR that read it left something open;
  one closed against a document that answers it is an `answered_by` edge; one
  whose promotion left nothing open needs no row. Same rule the ServiceNow
  overlay states for skip records and Instance Scan findings.
- One open item, none closed here: Build DNA 8, the Practitioner floor is
  unmeasured and is the first floor with a second party. Build DNA 6 is amended
  rather than joined by a sibling — it already asked whether anything enforces
  the index in a consuming project, and an undisposed note is an index row nobody
  moved.

**If you are pinned to v1.12.0 or earlier.** Re-syncing adds the practitioner
path and changes nothing you already owe. There is no new check, no changed
verdict and no profile movement. A project with no practitioners can re-sync and
ignore the three seeded files; a project with practitioners fills in the
bracketed names in `START-HERE.md` before handing it to anyone, because an
on-ramp still carrying `[NAME]` tells a new person they were not expected, and
replaces `@ORG/TEAM` in `.github/CODEOWNERS` before relying on it.

---

## v1.12.0 — 2026-09-03

Corrects six derived counts ADRs 0025 and 0026 stated wrong, anchors the index's
own sentences about itself, and gives the ADR contract a forward pointer for a
correction. Minor: `corrected_by` changes what an ADR carries.

- **Six wrong counts, all derivable from `decisions/open-items.json` in the same
  commit.** ADR 0025 said six registers (there are four) and fifteen null
  attributions (21). ADR 0026 said five items carry an edge (six), six carry a
  blocker (eleven), and three share `first-adopter-evidence` (four). ADR 0027.
- "Six registers" came from a draft that counted two README lists ADR 0025 then
  explicitly declined to index. The number survived the decision that falsified it,
  reached the index's `$attribution`, and shipped from there into the ADR.
- The index's self-descriptions are now anchored: null attributions, total items
  and registers all derive, checked the way §16 checks the README. Replaying the
  original error fails the build; so does deleting the sentence.
- **Build DNA 1.9.** §8 gains a correction rule: a factual error in an accepted ADR
  is corrected by a later ADR, and the corrected one gains `corrected_by` in its
  frontmatter while its body stays untouched. Immutability protects the argument,
  which is not what a wrong count is. `corrects` and `corrected_by` are mutual and
  both directions are checked. ADRs 0025 and 0026 carry the pointer.
- Two out-of-record references retracted: ADR 0025 stated a consuming project's
  counts as a finding rather than as the report it was, and ADR 0026 cited a plan
  that exists in no repository.
- Build DNA open item 7 opens — nothing checks a count stated in an ADR — with the
  candidate design recorded rather than left to be re-derived. 29 open items.
- `tools/validate.py` 562 assertions to 572.
- Overlay re-ratified at 1.6 against Build DNA 1.9, with **no §7 row**: the rule is
  about the ADR record's shape and has no platform reading. Third Build DNA bump in
  three releases and the first with nothing to translate — named on both sides, so
  that a fourth prompts a question about the guard's granularity rather than an
  invented row.
- Gate configuration stays at v0.6 and the spine at v0.8. The gate still has 27
  checks with unchanged semantics, inputs and profile matrix.

## v1.11.0 — 2026-09-03

Makes the relations between open items real and enforces what each kind promises.
Minor: consumers inherit the vocabulary and one more rule in Build DNA §8.

- v1.10.0's index made every item countable and stopped there. A full sweep of the
  27 found eight entangled across registers, none of which a count can see. ADR 0026.
- Five relation types, each with an invariant the build enforces: `duplicate_of`
  (mutual, both halves same status), `superseded_by` (target closes, this closes),
  `upstream_of` (targets exist, cross registers, re-read on closure), `answered_by`
  (names a document and heading outside this register, both must exist), and
  `blocked_on` (declared keys, checked in both directions).
- **`spine-1` closes**, by the relation rather than a fresh argument: it was
  superseded by `build-dna-2`, which ADR 0021 closed at Build DNA 1.6, and the spine
  kept asking for the same Drive diff for two releases after. Closed in place with
  its number — the spine's first closure that does not renumber, and the section
  gains the numbering-stability note the gate configuration has had since v0.5.
- **`gate-config-8` stays open and its question changes.** `overlays/servicenow.md`
  §8 has answered it since overlay 1.1 — *on this platform the untagged G2/G3 set is
  not small* — with nothing carrying it back. The `answered_by` edge carries it, and
  the item now records that its condition is met. The remedy changes what an engine
  reads, so it is deferred to its own ADR rather than decided here.
- **Gate configuration items 11 and 12 open**, so overlay open items 6 and 5 have
  upstream targets that exist: no engine has declared its input classes against any
  platform, and `expectations.json` cannot say that an engine lacks one. Both were
  already in the overlay saying the finding belonged upstream, with nowhere to go.
- Build DNA 1.8. §8 gains *Relations between items*, with two usage rules: a finding
  that belongs upstream names the item it belongs to and opens one if none exists,
  and a relation is not a merge.
- `tools/validate.py` §18. 540 assertions to 562.
- Overlay re-ratified at 1.5 against Build DNA 1.8 — ADR 0024's guard firing for the
  second release running. §7's index row gains the platform reading: containment
  means an overlay may only record what it finds about core, so an `upstream_of`
  edge with a real target is the difference between a finding that is owned and one
  that is merely written down. No disposition moved.
- Gate configuration stays at v0.6 and the spine at v0.8. Neither changed
  normatively; §10 and *Open questions* are registers, not contracts. The gate still
  has 27 checks with unchanged semantics, inputs and profile matrix.

## v1.10.0 — 2026-09-03

Indexes the open items ADRs leave behind, and checks the index against the four
registers that carry them. Minor: consumers owe one file they did not owe before,
seeded for them, and no check reads it.

- `decisions/open-items.json` is new and carries every numbered open item in the
  repository — 33 items, 27 open, 6 closed, across Build DNA, the gate
  configuration, the ServiceNow overlay and the spine. The index owns each item's
  state: status, the ADR that opened it, the ADR that closed it, the version each
  happened in. The prose entry keeps its number and its argument. ADR 0025.
- **`gate/gate-configuration.md` open item 10 was not in §10.** ADR 0009 appended
  it to the end of §11 and ADR 0019 and ADR 0023 both amended it there, the second
  describing it as sitting in §10. The register showed nine items for eleven
  releases. The item is relocated with its number and text unchanged; the gate
  configuration version does not move, because nothing normative did.
- Build DNA 1.7. §8 gains *The open-items index* between the exceptions register
  and declared gaps, with five rules: numbers stay stable and closed items keep
  their entry, every register is declared, the index is hand-maintained rather
  than generated, an item cites ADRs that exist, and every stated count derives.
  Open item 6 opens and records what is not enforced.
- `tools/validate.py` §17 checks the index against the prose: the numbers in each
  register match the index exactly, the closed marker agrees with the status,
  every ADR an item names exists, a closed item names both its ADR and its
  version, no open item already names a closing ADR, the counts derive, and the
  README's stated count matches. 515 assertions to 540.
- `templates/open-items.json` ships and `tools/sync.sh` seeds it once into
  `decisions/open-items.json`, never overwriting an existing one — the same terms
  as `CLAUDE.md`. Both new files are declared in `bundle/scope.json`.
- Overlay re-ratified at 1.4 against Build DNA 1.7, forced by ADR 0024's guard on
  its first Build DNA bump. §7 gains one row: the index is not the customization
  ledger, skip records and Instance Scan findings are inputs to it rather than
  entries in it, and it is a property of the application rather than the instance.
  Update-set-only delivery has no repository to keep it in, declared rather than
  papered over. No disposition moved.
- Gate configuration stays at v0.6 and the spine at v0.8. Neither changed. The
  gate still has 27 checks with unchanged semantics, inputs and profile matrix.

## v1.9.2 — 2026-09-02

Reconciles the ServiceNow overlay to Build DNA 1.6, and guards the field that
let it drift. Patch: nothing normative changed and no consumer owes anything new.

- The overlay's header and `servicenow.json` said Build DNA 1.5 through v1.9.0
  and v1.9.1. `validate.py` compared the spine and gate-configuration versions
  an overlay claims and never read the third; it now reads all three, in the
  prose header and in the projection, and fails the build when Build DNA moves
  underneath an overlay. ADR 0024.
- Overlay re-ratified at 1.3 against Build DNA 1.6. §7 gains one translation
  row per 1.6 addition — adoption contract, pin-upstream, the offline test
  path, declared gaps, profile resolution. The offline row is the one worth
  reading: ATF runs on an instance, so the rule is translated as *reaches
  nothing beyond the instance under test* and declares that a scoped app has no
  offline build in §6's sense. No disposition moved.
- Overlay open item 5 corrected: nine fixtures, not eight, and not every one
  carries a lockfile.
- Gate configuration stays at v0.6 and the spine at v0.8. Neither changed.

Closes README development priority #2 and the second half of credibility gap #3.

## v1.9.1 — 2026-08-30

Reconciles the signing-state prose with the signing state, and guards it. Patch:
nothing normative changed and no consumer owes anything new.

- `tools/sync.sh` and `gate/gate-configuration.md` open item 10 both still said
  no signing key or signature existed. ADR 0019 issued the key at v1.8.0, so
  both had been false for two releases — and `gate-configuration.md` is inside
  the digested bundle, so every consuming project vendored a document telling it
  the standard does not sign its releases, beside the trust anchor and the
  verifier. Corrected; item 10 half-closed in place, keeping its number, since
  rotation and revocation genuinely still do not exist.
- `validate.py` §13 gains guard (e): when the trust anchor exists, no scanned
  document may claim signing is unissued; when it does not, `sync.sh` must say
  so. Matching is windowed, in ADR 0020's sense — the four existing signing
  guards all checked the mechanism and none read a word of the prose describing
  it, which is how the machinery got turned on without anything noticing four
  documents still said it was off. ADR 0023.
- Gate configuration stays at v0.6. No check, threshold, profile, input class or
  receipt field moved, and bumping it would force a ServiceNow overlay
  re-ratification to record that nothing changed.

Closes README credibility gap #2 and development priority #2.

## v1.9.0 — 2026-08-30

Build DNA 1.6. No check semantics, input contract, verdict, or profile changed;
a project that re-syncs owes nothing new to the gate.

**Build DNA 1.5 → 1.6** (`AGENTS.md`)

- The reconciliation notice is retired. This repository is the document of
  record without contradiction, closing the standing conflict between the notice
  ("if a repo copy exists, it wins") and ADR 0001 ("this repository wins"), which
  had shipped together in the same bundle across thirteen releases, v1.0.0
  through v1.8.0. Open item 2 closes. See ADR 0021.
- **Adoption contract** — a new section giving Reader, Contributor, and
  Maintainer an explicit floor. The standard had a 180-day adoption horizon and
  no statement of what adoption entails.
- **§3 — pin upstream, never silently fork.** The rule the standard already
  enforces on itself through `.causeway-lock` and `check-drift.sh`, stated
  generally for a project's own upstreams.
- **§6 — the build and the test path reach nothing.** Air-gap treated as a build
  constraint rather than only a deployment one: no network in the test path,
  dependencies from a populated local cache, contract tests named and kept out
  of the merge gate.
- **§8 — declared gaps.** Names one rule that already had four implementations:
  `Waived` ADRs, retroactive ADRs, the `unsupported` verdict, and the overlay's
  refusal to invent evidence. A requirement that cannot be satisfied is
  published with its blocker, never omitted.
- **§9 — resolve the gate profile before writing.** The routing step existed
  only in the `decision-spine` skill, so an agent reading `CLAUDE.md → AGENTS.md`
  never reached it.
- Open items 4 and 5 added: the adoption contract is unmeasured, and nothing
  enforces the offline test path.

Section numbers §1–§10 are unchanged. `overlays/README.md` and the ServiceNow
overlay reference Build DNA sections by number, so the new material lands as
subsections rather than as renumbered sections.

**Repository**

- This file.
- ADR 0021 (document of record), ADR 0022 (Build DNA 1.6).

## Between v1.8.0 and v1.9.0 — no release

`VERSION` never read 1.8.1 and no such release exists. `tools/validate.py` and
`README.md` are outside the digested bundle, so the prose-guard fix in ADR 0020
changed no bundled file and the v1.8.0 digest still described the bundle exactly.
Recorded here because the repository changed and a reader tracing the history
should not have to conclude an entry is missing.

- Prose-count guards bind to the claim rather than to one exact sentence, after
  a third README rewrite turned `main` red with every guarded number correct.
  See ADR 0020.

## v1.8.0 — 2026-08-24

Release signing. Spine v0.8, gate configuration v0.6.

- Releases are signed with SSH and verified offline against a vendored trust
  anchor, `bundle/allowed-signers`; no network, keyring, or transparency log is
  required to verify. ADR 0019.
- The release workflow publishes and verifies `release.statement` and
  `release.statement.sig`. Verification is available and not yet enforced.

## v1.7.2 — 2026-08-22

- `adr:` frontmatter must be a quoted four-digit string. YAML 1.1 read our
  numbering as octal, so every ADR from `0010` onward parsed to the wrong
  integer while a regex-based check read the digits and saw nothing wrong. The
  two disagreed for seven releases. ADR 0017.
- `RELEASED` gains a guard: it may not predate the last commit that touched
  `VERSION`.
- CI runs the gate once per commit in one job. ADR 0018.
- A conformance fixture covering values past the point the format breaks.

## v1.7.1 — 2026-08-21

- `.causeway-lock` records which release a vendored copy was synced from.
  ADR 0015.
- Required status checks rather than required approvals on `main`, while the
  repository has a single maintainer. ADR 0016.

## v1.7.0 — 2026-08-10

- The ServiceNow overlay ships a machine-readable projection alongside the
  normative prose, validated against it. Overlay re-ratified at 1.2. ADR 0013.
- `bundle/scope.json`: every tracked path is either digested by the manifest or
  declared ungoverned with a reason. Added after an entire second product was
  committed to this repository and CI stayed green, because no guard had ever
  looked at the tree as a whole. ADR 0014.

## v1.6.2 — 2026-08-10

- The Build DNA version is decoupled from `VERSION`. A field that always equals
  `VERSION` is `VERSION` with extra steps; Build DNA now moves when Build DNA
  moves. ADR 0012.

## v1.6.1 — 2026-08-10

- ServiceNow overlay reconciled against spine v0.8 and gate configuration v0.6.
  ADR 0011.

## v1.6.0 — 2026-08-09

- The engine contract is published: input classes, verdict vocabulary, the
  `unsupported` verdict, receipt requirements, and version compatibility.
  ADR 0009.
- CI adopted for the standard itself. ADR 0010.
- The composition-state vocabulary reconciled across the spine, `checks.json`
  and Build DNA §4. ADR 0008.
- `tools/check-drift.sh` is vendored into consuming projects rather than
  described to them.

## v1.5.0 and earlier

Reconstructed from `decisions/0001`–`0007`, each placed by the value of
`VERSION` at the commit that introduced it: adoption of this repository as the
document of record and its distribution model (ADR 0001, v1.0.0), the
npm-disfavoring dependency posture (ADR 0002, v1.1.0), one prompt / one commit
(ADR 0003, v1.2.0), the inference boundary (ADR 0004, v1.2.0), the adoption
horizon (ADR 0005, v1.3.0), `tests-with-source` promotion (ADR 0006, v1.4.0),
and platform overlays (ADR 0007, v1.5.0).



https://github.com/user-attachments/assets/a05ae5e8-6746-4cdf-ac62-d66b5ab1c47b

# Causeway

**Build software whose constraints and reasoning survive the next change.**

Causeway is a repository-based engineering standard for people who build software with humans and AI coding agents. It gives a project a durable record of what must be true, why important choices were made, what would justify changing them, and what evidence a release owes.

Working code leaves questions unanswered. Can the data leave this environment? Why is this a monolith? Who accepted this risk? What else changes if the customer changes that requirement? A new contributor can read the code and still have none of those answers. A new AI session can confidently undo a choice whose reason lived only in an old chat.

Causeway puts those answers beside the code, links them, and defines checks that a separate evaluator can apply. You do more explicit thinking and recordkeeping up front so future work has something reliable to build on.

**Status:** the standard, installer, diagnostics, change-impact tool, conformance fixtures, and a reference evaluator for a slice of the gate are implemented. The reference evaluator runs 23 of the 32 checks and reports the rest as unsupported; a conforming engine for the whole contract does not exist yet. Reduced rework, faster delivery, and successful independent adoption remain unmeasured.

## Start here

**The recommended way to use Causeway is a Claude Code session on your repository: follow [`docs/quickstart.md`](https://github.com/deiotte/causeway/blob/main/docs/quickstart.md).** Open a session on your repository (in the browser at claude.ai/code or in the Claude desktop app), tell it to use the repository and pin the Causeway standard, and merge the pull request it opens. From then on every session starts already knowing the standard and loads the procedures only when a task needs them, so you just say what you want to build. It takes about 15 minutes the first time and needs no terminal and no git on your machine. Using Codex, Cursor, Copilot, Gemini CLI or another agent instead? [`docs/install-from-the-website.md`](https://github.com/deiotte/causeway/blob/main/docs/install-from-the-website.md) installs the same signed release from the GitHub Actions tab. For the operational picture, who does what and how a change flows from request to signed baseline, read the [concept of operations](https://github.com/deiotte/causeway/blob/main/docs/concept-of-operations.md) and its OV-1. The rest of this page explains what Causeway is and what it does and does not establish.

**Watch it first.** This five-minute video walks through the whole thing: connect your coding agent to GitHub, create a new repository, ask the agent to pin the latest Causeway release, and answer its first questions.

https://github.com/user-attachments/assets/923f8224-c3b8-416f-b123-870ef313160c

## Why develop this way?

Because generating another implementation is often easier than recovering the conditions that made the existing implementation appropriate.

Causeway targets recurring sources of avoidable rework:

| What goes wrong | What Causeway adds | What you can inspect later |
|---|---|---|
| An agent builds against an assumption nobody confirmed | Structured intake separates constraints, assumptions, open questions, and decisions needing an experiment | The source of a constraint and the unresolved work dependent on it |
| A later contributor reverses a deliberate design choice | Architectural decision records (ADRs) preserve alternatives, deciding constraints, and revisit conditions | Why the choice won here, and what would make it stop being appropriate |
| A changed requirement has consequences nobody can enumerate | Stable constraint IDs link to decisions; `impact.sh` follows the recorded relationships | A review list with direct, indirect, and uncertain links |
| A team remembers the happy path and misses consequential obligations | A scoped decision inventory covers architecture, data, security, delivery, and operations | Which applicable decisions have records, which are open, and which have dated waivers |
| “CI is green” conceals missing evaluation | A gate contract specifies check inputs, verdicts, blocking behavior, and evidence receipts | What was evaluated, what failed, and what could not be evaluated—when a conforming engine is connected |
| Field experience never reaches the design | Field notes carry ownership and a recorded disposition | Who owes an answer and where the knowledge landed |

These are mechanisms and intended benefits. Their presence does not establish that a team saves time overall. The records must be maintained, the references must be meaningful, and consequential controls must be enforced outside agent instructions.

## A change that shows the point

A team builds a service that must run inside an on-premises enclave. That constraint is recorded as `GR-1`. Hosting and secrets decisions cite it; the logging decision depends on the hosting decision. A separate retention decision rests on a records schedule.

Later, the customer permits an approved cloud region. Before asking an agent to migrate the service, the team runs:

```bash
bash tools/impact.sh GR-1
```

Causeway follows the recorded links and identifies decisions to re-read, including their reasons and revisit conditions. It distinguishes a direct citation from a dependent decision and from a mention found only in prose. The retention decision stays out of the result when it has no recorded connection to `GR-1`.

This behavior is exercised in [`tools/test-impact.sh`](https://github.com/deiotte/causeway/blob/main/tools/test-impact.sh): its synthetic example reaches hosting, secrets, logging, backups, and a superseded cache decision while leaving the unrelated retention decision out. The review reproduced all 23 test assertions.

The tool does not discover unrecorded dependencies, inspect the implementation for every consequence, approve cloud use, or rewrite the architecture. It produces a defensible starting point for human review. An ADR without useful links remains a blind spot.

The same record helps before a change: the next coding session can read the project constraints and accepted decisions instead of reconstructing them from conversation history. Instructions guide that session; they do not guarantee it follows them.

## What the workflow asks you to do

1. **Surface the facts before choosing a design.** Before the build is decided, a Recon records the problem in its owner's words, the go/no-go it supports, and an estimate that cites what it rests on. Once it is decided, the Survey records purpose, boundaries, workload, invariants, failure responses, and unknowns. Decisions become `READY`, `BLOCKED`, `PROBE`, or `NOT-A-DECISION`. A missing measurement can become a bounded experiment instead of an invented certainty.
2. **Establish what this system owes.** Its architectural role and failure consequences determine the applicable decision scope and gate profile. A person with authority declares the placement; the delivery team does not simply select an easier gate.
3. **Record important choices and their reasons.** ADRs identify alternatives, the constraints that distinguished them, consequences, evidence, and conditions for reconsideration. Applicable Decision Spine rows need ADR closure; waivers name an owner and expiry.
4. **Build with shared instructions and reviewable changes.** The standard provides engineering defaults. Project files hold the actual stack, commands, constraints, and owned exceptions. Tests and review establish behavior; prose instructions alone do not.
5. **Evaluate the product and keep the evidence.** A separate engine consumes the gate contract and available product inputs. People retain design, risk-acceptance, and release authority.
6. **Keep the record useful as reality changes.** Revisit affected decisions, disposition field notes, review waivers, and deliberately update the pinned standard.

This fits inside an existing development process. An ADR can explain a Scrum increment's architectural choice; CI can enforce a check during a pull request; a field note can inform the backlog. Causeway adds a common record and contract across those activities.

## When the overhead earns consideration

Causeway is most relevant when a project will outlive its current conversation or builders, has constraints that are easy to violate silently, or must explain consequential choices to another party. Examples include software handed between coding agents, systems delivered into restricted environments, and projects where data handling or operational failure matters.

An established team already maintaining equivalent decisions, instructions, evidence, and enforcement should compare Causeway's additional value against migration and duplicate upkeep. Existing engineering practice can already provide these capabilities; Causeway packages one particular approach.

A disposable script, a small bug fix, or an exploratory spike usually needs less process. The Survey explicitly excludes those cases. You can borrow a rule or template without claiming full adoption.

**The cost is real.** Maintainers own placement, decision coverage, exceptions, waivers, pin updates, field-note answers, and evaluator integration. The standard estimates an afternoon for contributor onboarding and half an hour per field note; those are estimates awaiting outside-adopter measurements. Maintainer workload has no established monthly figure. The C3 short form still scopes 23 decision rows; C2 scopes 89 and C1 scopes 94, plus ten more for a system that declares an engineering model and thirteen for one that declares hardware design files. Those are coverage rows, not measured hours or necessarily separate ADR files.

Causeway also has architectural opinions: services by default, vendor adapters, and a preference for avoiding npm where the choice is open. A modular monolith is a documented example of an owned deviation. Adopting the standard means accepting or explicitly addressing its defaults. Organizational policy takes precedence, and only its actual authority can grant an exception to it.

## Try the shipped tools on Linux

This example installs the **v3.3.0** archive into an empty, disposable project. Acquisition needs internet access; installation and the diagnostics run offline. Use Bash, Python 3, GNU command-line utilities, tar, curl, and OpenSSH with signing support. The version here is checked against `VERSION` by `tools/validate.py`, so it moves with every release.

```bash
mkdir causeway-trial
cd causeway-trial

curl -fLO https://github.com/deiotte/causeway/releases/download/v3.3.0/causeway-3.3.0.tar.gz
curl -fLO https://github.com/deiotte/causeway/releases/download/v3.3.0/causeway-3.3.0.tar.gz.sha256
sha256sum -c causeway-3.3.0.tar.gz.sha256
tar -xzf causeway-3.3.0.tar.gz

mkdir project
bash causeway-3.3.0/tools/sync.sh "$PWD/project" --require-release
cd project
bash tools/check-drift.sh
bash tools/verify-release.sh
bash tools/doctor.sh --json
```

The 69-file consumer bundle now carries the rules card and its argument in `docs/build-dna/`, the reference evaluator and the credential scan it runs, the baseline tool that tells a copy of a model whether it is the version of record, the trace reader that follows a requirement through the model, the rules for editing a governed model, the register check, the backfill and upgrade skills, and two agents (an ADR author and a security reviewer); the sync also installs Claude Code skill pointers under `.claude/skills/causeway-*`, agent pointers under `.claude/agents/causeway-*`, and seeds `.claude/settings.json`. This install path is exercised on every pull request against an archive signed with a throwaway key (`tools/test-release-archive.sh`); the last download of a published archive exercised end to end was v3.2.0, on 2026-12-09, from the GitHub-website path now in `docs/install-from-the-website.md` (download, checksum, signed sync, drift and release verification, doctor). On a fresh sync, doctor reports:

```json
{
  "installed": true,
  "integrity": "verified",
  "adoption": "incomplete",
  "evaluated": "not-determined-by-doctor"
}
```

beside a `coverage` block. On a fresh install it reads `not-measured`, because coverage is counted against a profile and the profile comes from `system.json`, which only placement writes. Once `system.json` exists, the block says how many spine rows are closed at the project's profile, how many accepted ADRs cite the constraints they rest on, and whether a Survey exists; `python3 tools/evaluate.py --coverage` prints the row-by-row view. Before then it stops with `configuration error: no system.json`, which is the expected answer and not a broken install.

These are distinct states. You have installed a standard; you have not supplied your project's constraints, decisions, reviewers, policy reference, evaluator, or merge enforcement. Doctor lists missing setup and remedies. It is advisory and exits zero even with findings; it is not a CI pass/fail gate.

The signature verifies against the bundled public key. Establish trust in that key independently if the delivery channel is untrusted. The checksum detects a mismatch with its sidecar; the sidecar alone does not authenticate the publisher.

### Exercise the decision-impact example

The source repository carries the fuller synthetic example described above:

```bash
git clone --branch v3.3.0 --depth 1 https://github.com/deiotte/causeway.git causeway-source
cd causeway-source
bash tools/test-impact.sh
```

Expected: **23 passed, 0 failed**, covering direct and dependent links, uncertain prose references, unrelated decisions, supersession, corrections, and broken references. This tests the instrument on synthetic records. It does not measure a real project's avoided rework.

In a project with its own Survey and ADRs, `bash tools/impact.sh GR-1` lists recorded impacts and `bash tools/impact.sh --check` reports broken references and accepted ADRs without structured links. Both are advisory; findings do not produce a failing exit status. Use your project's actual constraint ID.

## Adopt deliberately

Trying the tools or borrowing a template creates no adoption obligation. Building under Causeway requires maintaining the pin, declaring placement, filling the project-owned starters, recording decisions and exceptions, and integrating evaluation—or explicitly recording that no evaluator is connected yet. Record absence honestly; that does not satisfy a required check.

Start with one real project and an owner willing to maintain its record. Read the role-specific floor in [`AGENTS.md`](https://github.com/deiotte/causeway/blob/main/AGENTS.md), then follow [`ADOPTING.md`](https://github.com/deiotte/causeway/blob/main/ADOPTING.md). Practitioners contribute field knowledge; contributors change code; maintainers own adoption. Everyone does not need to read everything.

For an existing repository, review the instruction-file integration procedure before installation. Sync refuses to overwrite an unrelated `AGENTS.md`, preserves an existing `CLAUDE.md`, and manages marked sections in the Gemini, Copilot, and Cursor adapters. Project-owned starters are seeded once; `upgrade-starters.sh` offers later template changes through comparison and three-way merging. Conflicts require review.

Put `check-drift.sh` in CI, connect the chosen evaluator, and configure the actual repository's required checks and review policy. A file naming reviewers does not enable branch protection. Neither the installer nor doctor configures it for you.

Measure the trial: onboarding effort, monthly upkeep, a decision the intake changed, a later requirement change, false findings, and whether another contributor can explain the design without reconstructing old chats. [`ADOPTING.md`](https://github.com/deiotte/causeway/blob/main/ADOPTING.md) defines the requested outside-adopter measures.

## What ships, and where its authority stops

| Area | Implemented here | Boundary |
|---|---|---|
| Intake and design | Recon, Survey, 117-row Decision Spine, ADR and waiver templates | Humans and agents apply the methods; semantic correctness is not automatically established |
| Shared engineering instructions | Build DNA, topic rules, coding-tool pointers | Instructions cannot enforce agent behavior or approve a release |
| Distribution | Manifest, pinning, drift detection, signed-release verification, installer, starter upgrades | Integrity checks cover specified surfaces; handled rollback does not establish crash-atomic installation |
| Models and governed artifacts | Signed baseline manifests, an append-only register, model change records; `tools/baseline.py` answers CURRENT, SUPERSEDED or NOT A VERSION OF RECORD for any copy | Compares hashes only and reads nothing inside a model; two gate checks read it, warn-only; key custody is the project's |
| Ongoing maintenance | Adoption doctor, constraint-impact reports, field-note queue | Advisory reports depend on the records supplied; no automatic disposition or design change |
| Product evaluation | 32 check definitions, 16 input classes, four profiles, eight verdicts, receipt contract; `tools/evaluate.py`, a reference evaluator for 23 checks that writes the §7 receipt | The reference evaluator reports 9 checks unsupported; a full engine and evidence infrastructure belong elsewhere |
| Evaluator conformance | 27 fixtures over 18 checks | They do not establish compatibility across all 32 checks |
| ServiceNow | Optional responsibility/evidence mapping and JSON projection; overlay 1.14 | No ServiceNow connector, ATF runner, Instance Scan collector, or complete evidence-to-receipt integration |

Profiles derive from architectural tier and criticality, rather than being selected independently. The current Decision Spine is 0.10 and gate configuration is 0.12. Required checks that cannot execute must not be represented as success. `tests-with-source` remains advisory at every profile.

Named approvers are required records on eight decision rows. A person's name in a file does not authenticate approval. An evidence reference does not establish the evidence is adequate. A green standard-validation run does not validate a consuming product or establish an ATO, accreditation, security, or production readiness.

## Evidence and remaining validation

Review date: **2026-10-30**. Security-review baseline: [`5e74d00`](https://github.com/deiotte/causeway/commit/5e74d006eb5d262b1d0e84a38d41c645d297dbbb), source v2.12.0. The results below describe the proposed v2.12.1 security fixes. The latest published release observed during this review was [`v2.11.0`](https://github.com/deiotte/causeway/releases/tag/v2.11.0), published on 2026-10-15; neither source v2.12.0 nor this candidate was a published release.

| Locally executed evidence | Result | What it supports |
|---|---|---|
| `tools/validate.py` | 1543 assertions passed | Internal agreement among the standard's artifacts and guarded references |
| Bundle and adapter checks | Passed | Manifest reproduction and shipped skill pointers |
| Setup parser, launch, HTTP, and file-write tests | 50 run; one expected skip, no failures | Covered loopback-origin checks, token handling, private atomic writes, `.env` git exclusion, and existing setup behavior |
| Credential scan / release-authorization suites | 21 / 14 passed; no failures | Synthetic provider-shaped fixtures found in tree and history without echoing them; suppressions exact and named; only a stable release tag on main is authorized. The scan of this repository's tree and history found nothing. Repository settings that hold the signing key (ADR 0054) are not verifiable from a checkout |
| Sync / doctor / starter-upgrade suites | 41 / 62 / 28 passed; no failures | Covered installation, preservation, diagnostics, and upgrade cases |
| Field-note / impact suites | 26 / 23 passed; no failures | Covered queue and decision-reference behavior |
| Throwaway signed-archive / stub publication suites | 13 / 12 passed; no failures | Covered signature/tampering refusals and publication orchestration; no production key-custody assurance |
| Published archive installation | Not repeated on current release assets | Prior v2.10.0 published-archive validation is historical; this review used disposable-key archive fixtures |

No external product evaluator was run in this review. Independent team outcomes, evaluator coverage of the complete contract, and the return on recordkeeping remain unestablished. The standard's index records 37 open items across four registers; tracked gaps are not closed controls.

Release signatures attest the declared contract bundle identity. The bundle digest does not cover the whole archive: installer code, adapters, and several project-owned starters sit outside it. Run drift verification as well as signature verification. Operational key lifecycle, receipt storage, access controls, retention, and replay need their own implementation and evidence.

## Repository map

| Path | Purpose |
|---|---|
| `AGENTS.md` | The rules card: engineering defaults and role obligations, numbered |
| `docs/` | `quickstart.md`, the recommended way in through a Claude Code session; `concept-of-operations.md`, the CONOPS with its OV-1, service view and a worked CAD change (diagrams in `conops/`); `install-from-the-website.md`, the Actions-tab install for other agents; `build-dna/`, the argument behind each rule, one file per section, and Build DNA's open items; and `version-of-record.md` |
| `rules/` | Topic-specific engineering guidance |
| `skills/` | Survey, Decision Spine, placement, policy references, and field-note methods |
| `agents/` | Subagent instructions: an ADR author and a security reviewer |
| `templates/` | Project starters, Recon and its register, Survey, ADRs, waivers, and field notes |
| `gate/` | Product evaluator contract |
| `conformance/` | Bounded evaluator compatibility fixtures |
| `tools/` | Installation, diagnostics, impact analysis, upgrades, the setup page, the Recon intake page, validation, and tests |
| `overlays/` | Platform-specific responsibility and evidence mappings |
| `adapters/` | Coding-tool instruction pointers |
| `bundle/` | Manifest, scope declaration, and release trust anchor |
| `decisions/` | Causeway's own decisions and open-items index |
| `ADOPTING.md` | Adoption workflow and trial measures |
| `CHANGELOG.md` | Changes between releases |

## Contributing and license

Issues and field experience are welcome. External pull requests are not currently accepted; see [`CONTRIBUTING.md`](https://github.com/deiotte/causeway/blob/main/CONTRIBUTING.md). Maintainer authority and continuity are recorded in [`GOVERNANCE.md`](https://github.com/deiotte/causeway/blob/main/GOVERNANCE.md). Report vulnerabilities through [`SECURITY.md`](https://github.com/deiotte/causeway/blob/main/SECURITY.md).

Licensed under [Apache-2.0](https://github.com/deiotte/causeway/blob/main/LICENSE), with attribution in [NOTICE](https://github.com/deiotte/causeway/blob/main/NOTICE).

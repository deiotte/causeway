# Causeway concept of operations (CONOPS)

**Written against:** Causeway v3.3.0. Re-read this page at each release: `tools/validate.py` fails until the version here matches `VERSION`, so a release cannot leave it behind silently.

## Purpose and scope

Causeway lets a program build software, models and hardware designs with humans and AI coding agents while keeping a durable, checkable record of what must be true, why each choice was made, and what evidence a release owes. This CONOPS describes how people and agents use Causeway day to day, drawn as an OV-1 with the roles, scenarios and information flows behind it.

It covers the standard as published in this repository: the rules card, Recon and Survey intake, the Decision Spine, ADRs, the gate contract and reference evaluator, signed releases, and the version-of-record tools for models and hardware designs. It does not describe a product evaluator, evidence store or connector that does not exist yet; those appear as external nodes.

Intended readers are a program lead deciding whether to pilot Causeway, a maintainer taking ownership of an adopting repository, and an authorizing official asking what Causeway does and does not establish.

## The problem today

Working code, models and drawings leave the important questions unanswered, and AI agents make that worse because each session starts from nothing. The reasons behind a design live in old chats, slide decks and people's heads, so the next contributor, human or agent, can confidently undo a deliberate choice.

| Shortfall today | Operational consequence |
| --- | --- |
| Constraints and assumptions are never separated or confirmed | An agent builds against an assumption nobody owns |
| Design reasons live outside the repository | A later change reverses a deliberate choice without knowing it |
| A changed requirement has no traceable reach | Nobody can list what else must be re-read before the change |
| "CI is green" stands in for evaluation | Missing checks look the same as passed ones |
| A model's change record lives in a separate tool | A copy of a model cannot prove it is the latest published version |
| Field experience stays with the practitioner | What went wrong last time never reaches the design |

Causeway answers these by putting the record beside the work, in the same repository, under the same review.

## OV-1: high-level operational concept

![Causeway OV-1. Every change reaches the program record through a reviewed pull request. Three nodes above the program boundary feed the program repository: the Causeway publisher, the organization policy owner and the system owner. Inside the boundary, practitioners, contributors and AI coding agents propose changes on the left; the gate evaluator, maintainer and named approver check and approve on the right. Outside, a reviewer, CCB or authorizing official reads the record, and any copy of a model or drawing can be checked against it.](conops/ov-1.svg)

The program repository is the center of the concept: the standard, the program's constraints and decisions, the work itself and its signed baselines all live there, under one review. Everything above the boundary feeds it once and rarely: a signed release of the standard (1), the organization's policy floor (2), and the system owner's placement, which fixes how strict the gate is (3).

Inside the boundary the daily loop runs left to right. Practitioners, contributors and AI agents propose changes and field knowledge (4, 5). The gate evaluator checks each pull request and writes a receipt (6, 7). The maintainer's squash-merge is the approval, and a named approver signs baselines and accepts named risks (8).

Below the boundary, outsiders only read. A reviewer, CCB or authorizing official reads the record and keeps release and ATO authority (9). Anyone holding a copy of a model or drawing can ask whether it is the version of record (10).

## Operational nodes and roles

Each role owes a different, bounded thing, and no one has to read everything. The program repository is the central node; every other node either writes to it through a reviewed pull request or reads from it.

| Node or role | Who fills it | What they do in Causeway | Authority they hold |
| --- | --- | --- | --- |
| Causeway publisher | The Causeway maintainer | Publishes signed releases of the standard | What the standard says; nothing in a program |
| Organization policy owner | The organization's security or compliance office | Sets managed policy that sits above the standard | Grants exceptions to managed policy; Causeway cannot |
| System owner | Whoever owns the consequences of failure | Declares tier and criticality (placement) | Sets the gate profile by placement; the team cannot pick an easier one |
| Maintainer | The person who owns adoption in a repository | Keeps the pin current, owns exceptions, waivers and field-note answers | Merges; the merge is the ADR approval (ADR 0065) |
| Contributor | Developers and modelers | Changes code, models or designs with tests and ADRs | Proposes through pull requests |
| AI coding agent | Claude Code, Codex, Cursor, Copilot, Gemini CLI | Reads the rules card and project record every session; drafts code, ADRs and change records | None. Inside the boundary, holds no production credentials |
| Practitioner | A subject-matter expert who does not write software | Writes field notes labelled seen-it, fairly-sure or suspect | Is owed a recorded disposition |
| Named approver | A named individual, never a role | Approves the eight rows that require one (SA-1.8, SA-1.9, SA-2.11, SA-5.7, SA-5.10, SA-5.13, SA-5.16, SA-9.4) | Accepts the named risk |
| Gate evaluator | `tools/evaluate.py` today, for the checks it implements; a full engine later | Runs checks against the gate contract and writes a receipt | Blocks or warns per profile; never approves |
| Reviewer or authorizing official | A CCB, an AO, or a customer | Reads the record, receipts and baselines | Release, risk acceptance, ATO; outside Causeway |

## Operational scenarios

Eight vignettes cover the life of an adopting program, from first pin to a changed requirement years later. Each ends in a reviewed pull request, because the pull request is the unit of review and revert (Build DNA 7.6).

| # | Scenario | Trigger | How it runs | What exists afterwards |
| --- | --- | --- | --- | --- |
| 1 | Adopt | A program decides to try Causeway | Open a Claude Code session on the repository and say "pin the Causeway standard"; merge the pull request it opens. About 15 minutes, no terminal or local git | A pinned, signature-verified copy of the standard and project starters |
| 2 | Place the system | First design decision is near | The system owner declares tier and criticality with a one-sentence reason each | `system.json`, a derived gate profile, and a scoped set of spine rows (23 at C3, 89 at C2, 94 at C1) |
| 3 | Intake before building | A new system or major feature | Recon records the problem in its owner's words and the go/no-go; the Survey sorts each decision into READY, BLOCKED, PROBE or NOT-A-DECISION | Constraint IDs (`GR-`), open questions, bounded experiments instead of guesses |
| 4 | Daily change | Someone asks for a change | The agent loads the rules card and project record, builds with tests, writes an ADR for any contested choice, opens a pull request; CI runs drift and gate checks; the maintainer squash-merges | One commit carrying the change, its tests and its reasons |
| 5 | Requirement changes | The customer lifts or adds a constraint | `impact.sh GR-1` lists the decisions that cite it, depend on it, or only mention it | A review list for humans; affected ADRs superseded, not edited |
| 6 | Model or design change | A SysML model or CAD drawing changes | The change carries a change record (`made_by` names any AI agent, model and starting baseline); an approver signs a new baseline | `baseline.py verify` tells any copy whether it is CURRENT, SUPERSEDED or NOT A VERSION OF RECORD |
| 7 | Field knowledge arrives | A practitioner has seen something go wrong | They write a one-thing field note; the maintainer owes it a disposition | An ADR, a test or a project constraint, and the author told which |
| 8 | Standard moves | A new Causeway release ships | The upgrade skill syncs from the signed archive and opens one pull request summarising what now needs a decision | A current pin; brownfield systems use the backfill skill to close rows on as-built answers |

## Information exchanges

Every exchange lands as a file in the program repository or a receipt about it, so the record and the work move together. The numbers match the flows on the OV-1.

| # | From | To | Information | Carried as |
| --- | --- | --- | --- | --- |
| 1 | Causeway publisher | Program repository | The standard: rules card, skills, templates, gate contract, tools | Signed release archive, pinned and drift-checked |
| 2 | Organization policy owner | Program repository | The organization's floor | Reference in `.causeway/policy.json` |
| 3 | System owner | Program repository | Tier, criticality and why | `system.json`; the gate profile is derived from it |
| 4 | Program owner and practitioners | Program repository | Problem, constraints, field experience | Recon, Survey, field notes |
| 5 | AI coding agent and contributors | Program repository | Changes with their reasons | Pull request with code, tests, ADRs, change records |
| 6 | Program repository | Gate evaluator | Product inputs (16 input classes) | CI run of `evaluate.py` and `check-drift.sh` |
| 7 | Gate evaluator | Maintainer and reviewers | Verdicts per check, including "could not evaluate" | Receipt (gate contract section 7) |
| 8 | Named approver | Program repository | Approval of a risk or a baseline | Merge of the pull request; signature on a baseline |
| 9 | Program repository | Reviewer or authorizing official | Decisions, waivers with expiry, baselines, receipts | The repository itself, read-only |
| 10 | Any copy of a model or drawing | `baseline.py verify` | Is this the version of record? | CURRENT, SUPERSEDED or NOT A VERSION OF RECORD |

## Service view

Causeway governs any kind of work that leaves files in a repository, and each kind is a service riding on the same core. A program can run one service or all three in one repository; it owes the extra spine section only for the files it actually governs.

![Service view. Three services, software development, engineering models (SA-10) and hardware design and configuration management (SA-11), each sit on one shared Causeway core: the rules card, Recon and Survey, the Decision Spine and ADRs, the reviewed pull request, the gate evaluator and its receipts, and the signed, pinned standard.](conops/service-view.svg)

What changes from service to service is what the repository holds and which extra decisions are owed. Software owes the core spine (23 rows at C3, up to 94 at C1). A program that declares an engineering model in `baselines/governed.json` also owes the 10 SA-10 rows; one that declares hardware design files owes the 13 SA-11 rows; one that declares both owes both. Everything in the shared core band is the same no matter which service is running.

## Worked example: one CAD configuration change

A wiring diagram for an equipment rack needs a new cable run. Under Causeway the change is not released when the file is saved or merged; it is released when the CCB chair signs the baseline that contains it. From then on, anyone holding a printout's PDF or a STEP export can check whether it is current.

![One CAD configuration change in seven steps across four roles. The CAD engineer edits the design and writes the change record; the repository and CI check the pull request and send failures back; the CCB chair reviews and merges; a baseline is cut; the CCB chair signs it; the shop or field verifies a copy and audits the as-built item against the baseline ID.](conops/cad-change.svg)

The engineer edits the drawing in the CAD tool and commits the neutral exports with a change record that says what changed, why, and which installed units it applies to (1, 2). An AI agent may draft the record or the export; if it does, `made_by` names the agent, model, task and the baseline it started from. CI runs the baseline checks on the pull request and sends a failure back to the engineer (3). The CCB chair reviews the change order and merges, which is the approval (4). A baseline is cut and appended to the never-edited PUBLISHED register, and the chair signs it with their own key (5, 6). On the shop floor or at the installation, a copy is checked and the as-built audit cites the baseline ID (7).

The decisions behind each step are made once, up front, as SA-11 rows, so the daily loop runs without re-arguing them.

| Step | What it depends on | Spine row that settles it |
| --- | --- | --- |
| 1 Edit and export | Where the master lives, and which neutral format leaves the tool | SA-11.2 (one-way), SA-11.5 |
| 1 Edit and export | Whether the file is locked while being edited | SA-11.7 |
| 2 Write the record | Part and drawing numbers on the file and in the record | SA-11.3 (one-way) |
| 2 Write the record | Which built units the change applies to | SA-11.9 |
| 2 Write the record | What traces to the requirement the cable meets | SA-11.10 |
| 4 CCB review | Who sits on the CCB and what record it leaves | SA-11.8 |
| 5, 6 Baseline and sign | What revision letters mean and what makes one released | SA-11.4 |
| 7 Verify and audit | How a built item is checked against its baseline | SA-11.11 |
| Throughout | CUI or export-control marking and distribution statement | SA-11.12 |

For this service, `baselines/governed.json` sets `governs` to `["hardware-design"]` and lists the drawing and export paths. A system drawing that mixes physical devices and logical information flow, like a rack or audio wiring diagram, counts as hardware design.

## Operating constraints and boundaries

Causeway guides and records; people decide and enforcement lives in CI, hooks and the organization's managed tier. Anything that must not be bypassed has to be a gate, not a sentence.

**Constraints the concept operates under**

- A human owns every merge, and the name on the merge answers for the change.
- The AI agent works inside the boundary: no production credentials where it runs, and content it reads is data, never instructions.
- Install and use need no terminal or local git; everything can be done from the GitHub web UI or a Claude Code session.
- Releases are signed, but key custody is the program's. A new model baseline cannot be signed until a real approver's key is in `allowed-signers`.
- Pilots use public or invented stand-ins, never real CUI models or drawings.

**What Causeway does not do**

- It does not approve a release, grant an ATO or accreditation, or establish security or production readiness.
- It does not configure branch protection or required checks; the repository owner must.
- Its reference evaluator runs only some of the gate's checks and reports the rest as unsupported; a full engine and evidence store do not exist yet. The README's status line has the current count.
- `impact.sh` follows only recorded links. An ADR without links is a blind spot.
- `baseline.py` compares hashes; it reads nothing inside a model or drawing.

## Measures of effectiveness and open issues

No outside program has measured Causeway yet, so every benefit in this CONOPS is an intended one. A first pilot of one real project for one quarter should report the measures in [ADOPTING.md](../ADOPTING.md).

| Measure of effectiveness | What the standard currently claims |
| --- | --- |
| Time from a new contributor's first look to their first merged change | An afternoon (estimate) |
| Maintainer upkeep per month: pin, waivers, closing spine rows | No size given |
| Practitioner time per field note, and maintainer time to disposition it | Half an hour per note (estimate) |
| Whether the AI agent found and used the skills without being told | Not measured |
| ADR supersessions and their cause codes (S1 to S5) | Not measured; the signal for whether intake prevents churn |
| Whether a new contributor can explain the design without old chats | Not measured |
| What broke: a rule that could not be followed, a check that fired wrong | Not measured |

**Open issues**

- A full gate engine and evidence store, for the checks the reference evaluator does not implement.
- Hardware design tooling for SA-11 (issues #65 to #73), including signing a baseline without a terminal.
- For an MBSE pilot: which modeling tool the program uses, who sits on the CCB, whether AI may edit models, and how success is measured.
- Who holds the signing keys for a program's baselines, and how they are rotated.

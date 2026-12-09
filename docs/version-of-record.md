# Version of record for models and other governed artifacts

A copy of a model cannot say whether it is the published version. Its change
history usually sits in another tool, and nothing in the file points back to it.
This page sets up a project so that any copy, wherever it came from, can be
checked from its own bytes: **CURRENT**, **SUPERSEDED**, or **NOT A VERSION OF
RECORD**. ADR 0073 records the decision.

It works for any file: SysML v2 text, a proprietary binary model, a CAD export, an
interface spreadsheet. The check compares SHA-256 hashes, so it never opens the
file.

What the files *are* decides which design questions the project owes. An
engineering model of the system (SysML, UAF, a modeling tool's repository) owes
spine section SA-10. Hardware design files are not an engineering model in that sense, and owe SA-11
instead. That covers parts, assemblies and their drawings, and system drawings
such as wiring, interconnect, rack, signal-flow and network diagrams, along with
their neutral exports.
A project that governs both owes both. `governed.json` says which in its `governs`
field. ADR 0079.

## The pieces

| File | What it is | Who writes it |
|---|---|---|
| `baselines/governed.json` | Which files are governed, and where the model's source of truth lives | The maintainer, once (copy `templates/baselines-governed.json`) |
| `baselines/allowed-signers` | The SSH public keys allowed to sign a baseline | The maintainer, when an approver joins or leaves |
| `changes/MCR-NNNN-<slug>.md` | A model change record: what changed, why, who approved | The author, in the same pull request as the change (copy `templates/model-change-record.md`) |
| `baselines/<ID>.json` | A baseline manifest: every governed file with its SHA-256, the change records it holds, and the approver | `tools/baseline.py cut` |
| `baselines/<ID>.json.sig` | The approver's signature over that manifest | `tools/baseline.py sign`, by the approver |
| `baselines/PUBLISHED` | The register: one line per published baseline, oldest first, never edited | `tools/baseline.py cut` appends to it |

## Set up once

1. Copy `templates/baselines-governed.json` to `baselines/governed.json`.
2. In it, set `source_of_truth.kind`. Use `git-text` when the files in the
   repository are the model and are edited in pull requests. Use `tool-export`
   when a modeling tool or model repository is authoritative and the repository
   holds its exports. Name the tool either way.
3. Set `artifacts` to globs that match the governed files, such as
   `models/**/*.sysml`, `exports/**/*.mdzip` or `cad/**/*.step`.
4. Set `governs` to what those files are: `["system-model"]`,
   `["hardware-design"]`, or both. The gate reads it to decide whether the project
   owes SA-10, SA-11 or both. Leaving it out means `system-model`, which is what
   every `governed.json` written before ADR 0079 meant. A value the gate cannot read
   owes both sections, so a typo never shrinks what is owed.
5. Create `baselines/allowed-signers`. Each line holds a principal (usually an
   email), `namespaces="causeway-baseline"`, and that person's SSH public key:

   ```
   pat@example.org namespaces="causeway-baseline" ssh-ed25519 AAAAC3Nza...
   ```

   This is the list of people whose signature makes a baseline published. A
   change to it is reviewed like any other.
6. If anything is generated from the model (an export, a report, a document),
   list it under `derived` with the command that rebuilds it, as a list of
   arguments rather than a shell string:

   ```json
   "derived": [
     { "output": "exports/vehicle.mdzip",
       "command": ["python3", "scripts/make-export.py"],
       "inputs": ["models/vehicle.sysml"] }
   ]
   ```

   `python3 tools/baseline.py reproduce` runs each command and compares the
   result with the committed bytes, then puts the committed file back. Run it in
   CI. A derived file nobody can rebuild is a claim, not an output.

## Change a model

1. Make the change on a branch.
2. In the same pull request, add `changes/MCR-NNNN-<slug>.md` from
   `templates/model-change-record.md`. List every governed file it touches under
   `artifacts`, name the approver, and fill in `made_by`: `person`, `tool` or
   `ai`. An AI edit names the agent, the model version, the task it was given,
   and `started_from`, the latest published baseline it began from. Check that
   first with `baseline.py verify`. `rules/modeling.md` is the rest of what an
   edit owes.
3. The approver reviews and merges. The merge is the approval, as it is for an
   ADR. The change and its record land in one commit.

## Publish a baseline

1. On a branch, run:

   ```
   python3 tools/baseline.py cut PRP-B7 \
     --approver-name "Pat Doe" --approver-role "CCB chair" \
     --principal pat@example.org \
     --change-record changes/MCR-0012-tank-capacity.md
   ```

   It writes `baselines/PRP-B7.json` and appends a line to `baselines/PUBLISHED`.
   The new baseline supersedes the latest one automatically.
2. The approver signs the manifest with their own key:

   ```
   python3 tools/baseline.py sign PRP-B7 --key ~/.ssh/id_ed25519
   ```

   That writes `baselines/PRP-B7.json.sig`. An approver who does not use a
   terminal can have someone else run `cut`, then run only the `sign` step, or
   upload a `.sig` they made elsewhere through the forge's web page.
3. `python3 tools/baseline.py check` must pass before the merge. CI can run it
   with `--base` set to the target branch, which also proves the register was
   appended to and not edited.
4. The approver merges.

## Check a copy

Hand `verify` any copy, from email, a share drive or a tool export, and run it
from a checkout of the project:

```
$ python3 tools/baseline.py verify ~/Downloads/propulsion.sysml
propulsion.sysml  sha256 3f9a6c1e0b2d…
  matches baseline PRP-B7, published 2026-11-20, approved by Pat Doe (CCB chair)
  latest published baseline: PRP-B7   -> CURRENT

$ python3 tools/baseline.py verify old-copy.sysml
  matches baseline PRP-B5, published 2026-09-02, approved by Pat Doe (CCB chair)
  -> SUPERSEDED by PRP-B6, PRP-B7

$ python3 tools/baseline.py verify my-edit.sysml
  matches no published baseline   -> NOT A VERSION OF RECORD
```

`--repo DIR` points at a checkout somewhere else, and `--json` gives a result a
script can read. Exit codes: 0 current and signed, 5 current but no signature
could be checked, 6 superseded, 7 not a version of record, 8 a signature or the
register does not verify.

## What this does not do

- It does not read inside a model. Whether a requirement has a verification, or
  an element is traced, is `tools/trace.py` and the gate's `trace-closure` check
  (ADR 0075).
- It does not make an AI edit deterministic. It makes everything around the edit
  deterministic: the baseline it started from, the agent, model and task that
  made it, the derived outputs that must rebuild from it, who approved it, and
  which signed baseline it landed in (ADR 0077).
- It does not check that a model is valid SysML, or put it in one canonical text
  layout. Both wait on knowing which tool a program uses (ADR 0077).
- It does not prove a key was kept safe. Who holds each key in
  `allowed-signers`, and what happens when one is lost, is the project's to
  decide and write down.
- The gate checks it, but only as a warning for now. `model-change-record` files
  a finding when a governed file changes without a change record that lists it,
  or whose record does not say what made the edit, and `baseline-signed` when a
  published baseline does not verify. Both block nowhere until a warn cycle in a real project shows what they fire on (ADR 0074).

Standards behind it: EIA-649C (configuration management: identification,
change control, status accounting, audit), DoDI 5000.97 (digital engineering:
an authoritative source of truth), ISO/IEC/IEEE 15288 (configuration management
process), and NIST SP 800-53 CM-2, CM-3 and SI-7.

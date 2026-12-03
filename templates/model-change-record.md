---
mcr: "0000"             # changes/MCR-0000-<slug>.md, numbered in order, never reused
title: <what changed in the model, in one line>
status: Accepted        # Accepted when the approver's merge of this PR is the approval, as for an ADR
date: YYYY-MM-DD
change_request:         # the external ECR/ticket number, if one exists. Optional; this file is the record.
artifacts: [models/<file>]   # every governed file this change touches, deleted ones too,
                             # as paths from the repository root: [a.sysml, b.sysml]
decisions: []           # ADRs this change carries out or rests on (0042, ...). Optional.
approver:               # the person whose merge approves this change: a name, not a role
  name:
  role:
made_by:                # what made the edit. ADR 0077; the gate's model-change-record reads it
  kind:                 # person | tool | ai
  agent:                # tool or ai: the tool or AI agent, with its version
  model:                # ai: the model version, exactly as the tool reports it
  task:                 # ai: what it was asked to do, in one line, or a link to the prompt
  started_from:         # ai: the published baseline the edit began from (the latest); optional otherwise
---

## Change

What changed in the model, element by element where that is readable. Name the
elements, not only the files.

## Reason

Why. The requirement, finding, test result or decision that made it necessary.

## Effect

What else this touches: interfaces, verifications, documents generated from the
model, other models that read this one. "None found" is an answer; a blank is not.

## How it was made

Anything `made_by` cannot hold: the prompt in full or where it is kept, what the
reviewer checked by hand, what was regenerated (`baseline.py reproduce`). Enough
that someone could make the edit again from the same baseline and compare.

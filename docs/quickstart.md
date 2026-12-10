# Quickstart: use Causeway through a Claude Code session

**The recommended way to use Causeway is a Claude Code session opened on your
repository.** You tell it to use the repository and pin the Causeway standard, and
it does the install. After that, every session on that repository starts already
knowing the standard, and you just say what you want to build.

**Who this is for:** anyone with a GitHub repository and a Claude account that
includes Claude Code. **You do not need a terminal, git on your machine, or
anything installed.** You click in the GitHub website and type in Claude Code.

**How long:** about 15 minutes the first time. Every session after that starts in
seconds.

**Why this way and not a plain chat:** a Claude Code session clones your
repository and reads files only when a task needs them. The rules card loads at
the start; the Survey, the Decision Spine and the other procedures load only when
you ask for them. Pasting the standard into an ordinary chat makes it read
everything up front, which is slow and fills the conversation before any work
starts.

> Nothing here commits you to anything, and you can delete it all again. Using a
> different coding agent, or no agent at all? See
> [Other ways in](#other-ways-in) at the bottom.

---

## Part 1: One-time setup (about 5 minutes)

### Step 1. Have a GitHub repository

Use an existing one, or make a fresh one to practice on:

1. On github.com, click **+** (top right) and then **New repository**.
2. Give it a name, for example `causeway-trial`.
3. Tick **Add a README file**. (Claude Code needs at least one commit to clone.)
4. Click **Create repository**.

### Step 2. Let Claude Code reach the repository

1. Go to [claude.ai/code](https://claude.ai/code) in your browser, or open the
   **Code** tab in the Claude desktop app. Both start the same kind of session,
   running in the cloud, so nothing runs on your machine.
2. If it asks you to connect GitHub, click through and allow it.
3. If GitHub asks where to install the **Claude** app, choose your account (or
   organization) and either **All repositories** or just the repository from
   Step 1. Click **Install**.
4. Leave the environment as **Default**. Its network setting already reaches
   github.com, which is where the signed Causeway release is downloaded from.

---

## Part 2: Pin the standard (one session, about 10 minutes)

### Step 3. Open a session on your repository

1. In Claude Code, pick your repository from Step 1 in the repository selector.
2. Start a new session.

### Step 4. Tell it to use the repository and pin Causeway

Paste this prompt exactly as it is:

```text
Use this repository. Pin the Causeway engineering standard, version 3.2.0, from
the signed release at https://github.com/deiotte/causeway/releases/tag/v3.2.0.

1. Download causeway-3.2.0.tar.gz and causeway-3.2.0.tar.gz.sha256 from that
   release into a scratch folder outside this repository, and check the checksum.
2. Install it into this repository by running the archive's own
   tools/sync.sh with --require-release, so the signature is verified. If it
   says ssh-keygen is missing, install the openssh-client package and run it
   again. Never copy the files by hand.
3. Save https://raw.githubusercontent.com/deiotte/causeway/main/templates/causeway-workflow.yml
   as .github/workflows/causeway.yml, unchanged, so every pull request checks
   that the standard is intact.
4. Run bash tools/check-drift.sh, bash tools/verify-release.sh and
   bash tools/doctor.sh, and tell me in plain words what they found.
5. Commit everything on a new branch and open one pull request. If GitHub
   refuses the workflow file, leave that file out and tell me.
```

It takes a few minutes. When it is done, it gives you a link to the pull request.

### Step 5. Review and merge the pull request on GitHub

1. Click the pull request link Claude gave you.
2. Click the **Files changed** tab. You will see about 100 new files. The ones
   worth a glance:
   - `AGENTS.md`: the rules card every agent reads.
   - `CLAUDE.md`: what Claude Code reads at the start of every session. It imports
     `AGENTS.md`.
   - `.claude/skills/` and `.claude/agents/`: the Survey, Decision Spine and other
     procedures, where Claude Code finds them on its own.
   - `CONTRIBUTING.md`, `START-HERE.md`, `decisions/`: starter files that are now
     yours. They still have `[BRACKETED]` blanks; Step 6 fills them.
   - `.causeway-lock`: the pin. It records exactly which release you installed.
   - `.github/workflows/causeway.yml`: the check that runs on every pull request.
3. Go back to the **Conversation** tab and wait for the check named
   **Causeway standard is intact** to go green.
4. Click **Merge pull request** and then **Confirm merge**.

If Claude said GitHub refused the workflow file, add it yourself after the merge.
It takes two minutes: follow Step 2 of
[Install from the GitHub website](install-from-the-website.md#step-2-add-the-causeway-workflow-file).

Causeway is pinned. From here on it is part of the repository.

---

## Part 3: Every session after this

This is the everyday part. Start every session the same way: open a session on
your repository and say what you want. You do not need to mention Causeway again;
`CLAUDE.md` tells Claude about it.

### Step 6. First session: finish the setup

Open a new session on the repository and paste:

```text
This repository uses the Causeway standard (see CLAUDE.md).

1. Run bash tools/doctor.sh.
2. Fix every INCOMPLETE item you can fill in from what is already in this
   repository.
3. Some items only I can decide: the system's tier and criticality class
   (skills/decision-spine/reference/placement.md), who approves changes, and
   whether an organization's policy applies. Do not guess those. Ask me one
   question at a time, and explain each one in plain words before you ask.
4. Put every change in one pull request, and list what you could not finish.
```

Answer its questions. When the pull request comes back, review and merge it the
way you did in Step 5. Ask for doctor again any time you want to know what is
still missing; it never changes anything, it only reports.

### Step 7. Start each new feature with a Survey

The point of Causeway is that the reasons behind your design live in the
repository, not in an old chat. So when you want something built, start like
this instead of asking for code:

```text
I want to build <one or two sentences about the feature>.
Before writing any code, run the Causeway Survey on it.
Ask me what you need to know, then tell me which decisions are ready, which are
blocked, and what each is waiting on.
```

Claude asks you about limits, failure cases and what must never happen, and
writes your answers down as constraints with IDs like `GR-1`. Each design choice
it then makes becomes an ADR in `decisions/` that cites those IDs.

### Step 8. See the payoff later

Weeks from now, when a requirement changes, open a session and ask:

```text
GR-1 has changed: <what changed>. Run bash tools/impact.sh GR-1 and tell me
which decisions I need to re-read before we change anything.
```

That list is the thing a codebase alone cannot tell you.

---

## When something goes wrong

| What you see | What to do |
|---|---|
| Claude says the download was blocked or refused | The session's network setting does not reach github.com. Open the environment's settings (the gear beside its name in Claude Code), set **Network access** to **Limited** with **Allow package managers** ticked, and start a new session. Or install from the website instead: [Install from the GitHub website](install-from-the-website.md). |
| Claude says the checksum or the signature failed | Stop. Do not let it copy files by hand to get around it. Open an issue on [deiotte/causeway](https://github.com/deiotte/causeway/issues) with what it said. |
| GitHub refused the workflow file | Merge the rest, then add the file yourself: Step 2 of [Install from the GitHub website](install-from-the-website.md#step-2-add-the-causeway-workflow-file). |
| Doctor says `adoption: incomplete` | Expected on a fresh install. Step 6 is what fills it in. |
| **Causeway standard is intact** goes red on a later pull request | Someone edited a file the standard owns. The check names the file. Undo that edit; put project-specific rules in `CLAUDE.md` instead. |

## Upgrading later

Open a session on the repository and say:

```text
Upgrade the pinned Causeway standard to version <new version> with the
causeway-upgrade skill, and open one pull request.
```

Review and merge it the same way as Step 5. The skill merges your edits to the
starter files rather than skipping them.

## Other ways in

- **Another coding agent** (Codex, Cursor, GitHub Copilot, Gemini CLI or
  another), or **no agent yet**: install from the Actions tab with
  [Install from the GitHub website](install-from-the-website.md). The install puts
  a pointer where each agent looks, and Steps 6 to 8 above work as prompts in any
  of them.
- **A terminal**: the same install is a few commands under *Try the shipped tools
  on Linux* in the [README](../README.md#try-the-shipped-tools-on-linux).
- **A plain chat** (no repository attached): it works for reading about Causeway,
  but it is the slow way to use it, for the reason at the top of this page. Use
  it only when you cannot open a Claude Code session.

## Tell us how it went

You just did the thing the standard most needs evidence about: someone other
than its author adopting it. How long each part took, and anything that confused
you, is worth an issue. [ADOPTING.md](../ADOPTING.md) says what we are asking
for, and every report gets an answer.

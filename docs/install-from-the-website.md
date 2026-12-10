# Install Causeway from the GitHub website

**Use this page when you are not using Claude Code.** The recommended way in is a
Claude Code session on your repository: [quickstart.md](quickstart.md). This page
is the other route: it installs the same signed release from the **Actions** tab,
then hands the repository to whichever coding agent you use (Codex, Cursor, GitHub
Copilot, Gemini CLI or another).

**You do not need a terminal, git on your machine, or anything installed.** Every
step below happens in the GitHub website, and then in your agent.

**How long:** about 10 minutes, Part 1 and Part 2 together.

---

## Part 1: Install it (GitHub website, about 5 minutes)

### Step 1. Pick a repository

Use an existing one, or make a fresh one to practice on:

1. On github.com, click **+** (top right) and then **New repository**.
2. Give it a name, for example `causeway-trial`.
3. Tick **Add a README file**. (The repository needs at least one file before
   the next step works.)
4. Click **Create repository**.

### Step 2. Add the Causeway workflow file

This one file does the install for you, and afterwards it runs the check on every
pull request.

1. Open the workflow file in a new tab:
   [templates/causeway-workflow.yml](../templates/causeway-workflow.yml).
2. Click the **Copy raw file** button (two overlapping squares, top right of the
   file). The whole file is now on your clipboard.
3. Go back to your repository. Click **Add file** and then **Create new file**.
4. In the name box, type exactly:

   ```
   .github/workflows/causeway.yml
   ```

   GitHub turns each `/` into a folder as you type. That is expected.
5. Click in the big editing area and paste.
6. Click **Commit changes...**, leave **Commit directly to the main branch**
   selected, and click **Commit changes**.

### Step 3. Run the install

1. Click the **Actions** tab at the top of your repository.
   - If GitHub asks you to enable workflows, click the green button to enable
     them.
2. In the left-hand list, click **causeway**.
3. On the right, click **Run workflow**. Leave the version as it is, and click the
   green **Run workflow** button.
4. Wait about a minute. Refresh the page if nothing appears. When the run shows a
   **green check**, click on it.
5. The run's summary says **Causeway v3.3.0 is on the branch `causeway-v3.3.0`**,
   with a link that says **open the pull request**.

If it shows a **red X** instead, click into it. Every failure the workflow knows
about says what to do in plain words: a version number that does not exist, a
branch left over from an earlier run, and so on.

### Step 4. Review and merge the pull request

1. Click **open the pull request** in the run summary. (Or go to the **Code** tab,
   where a yellow banner offers **Compare & pull request** for `causeway-v3.3.0`.)
2. Click **Create pull request**.
3. Look at **Files changed**. You will see about 100 new files. The ones worth a glance:
   - `AGENTS.md`: the rules card every agent reads.
   - `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`,
     `.cursor/rules/causeway.mdc`: one pointer per coding agent, all leading back
     to `AGENTS.md`.
   - `.claude/skills/` and `.claude/agents/`: the Survey, Decision Spine and other
     procedures, where Claude Code finds them on its own.
   - `CONTRIBUTING.md`, `START-HERE.md`, `decisions/`: starter files that are now
     yours. They still have `[BRACKETED]` blanks; Part 2 fills them.
   - `.causeway-lock`: the pin. It records exactly which release you installed.
4. Wait for the check named **Causeway standard is intact** to go green.
5. Click **Merge pull request** and then **Confirm merge**.

Causeway is installed. Everything after this point is your coding agent's job,
with you answering its questions.

---

## Part 2: Hand it to your coding agent (about 5 minutes)

### Step 5. Know which file your agent reads

Nothing to set up. The install already put a pointer where each agent looks:

| Your agent | What it reads first | Where the procedures are |
|---|---|---|
| Claude Code | `CLAUDE.md`, which imports `AGENTS.md` | `.claude/skills/causeway-*` (found automatically) |
| Codex | `AGENTS.md` | `skills/` (the rules card points to them) |
| Cursor | `.cursor/rules/causeway.mdc`, which points to `AGENTS.md` | `skills/` |
| GitHub Copilot | `.github/copilot-instructions.md`, which points to `AGENTS.md` | `skills/` |
| Gemini CLI | `GEMINI.md`, which points to `AGENTS.md` | `skills/` |
| Anything else | Tell it once: "Read AGENTS.md before every task." | `skills/` |

Use your agent however you normally do: in the browser, in an editor, or in a
terminal. If it can open a pull request on your repository, it will work.

### Step 6. Ask your agent to finish the setup

Open your agent on this repository and paste this prompt as it is:

```text
This repository just adopted the Causeway engineering standard.

1. Read AGENTS.md, then CLAUDE.md.
2. Run `bash tools/doctor.sh`. If you cannot run commands, read the output of the
   "What adopting it still needs" step in the latest run of the "causeway"
   workflow instead.
3. Fix every INCOMPLETE item you can fill in from what is already in this
   repository.
4. Some items only I can decide: the system's tier and criticality class
   (skills/decision-spine/reference/placement.md), who approves changes, and
   whether an organization's policy applies. Do not guess those. Ask me one
   question at a time, and explain each one in plain words before you ask.
5. Put every change in one pull request, and list what you could not finish.
```

Answer its questions. When the pull request comes back, read it the way you read
the install, and merge it. Run the prompt again any time you want to know what is
still missing; doctor never changes anything, it only reports.

---

After this, carry on from
[Step 7 of the quickstart](quickstart.md#step-7-start-each-new-feature-with-a-survey):
the Survey and `impact.sh` prompts work the same way in any agent.

---

## When something goes wrong

| What you see | What to do |
|---|---|
| No **causeway** in the Actions list | The file name in Step 2 is wrong. It must be exactly `.github/workflows/causeway.yml`. Rename it from the file's page (pencil icon). |
| "is not a release number" | Type the version like `3.3.0`: three numbers, no `v`, no words. |
| "Could not download" | That version is not published. Check the list at [Releases](https://github.com/deiotte/causeway/releases). |
| "A branch named causeway-v... already exists" | An earlier run left it. Merge its pull request, or delete the branch under **Code**, **Branches**, then run again. |
| "already installed. Nothing to push." | That version is already in the repository. Nothing to do. |
| **Causeway standard is intact** goes red on a later pull request | Someone edited a file the standard owns. The check names the file. Undo that edit; put project-specific rules in `CLAUDE.md` instead. |
| The push step fails with a permission error | Your organization limits what workflows may write. Ask an owner to allow **Read and write permissions** under **Settings**, **Actions**, **General**, **Workflow permissions**, or install from a terminal instead. |

## Upgrading later

Run the same workflow again with the newer version number, and merge the pull
request it offers. If you edited the starter files (`CLAUDE.md`,
`CONTRIBUTING.md` and the others), ask your agent to run the
`causeway-upgrade` skill instead, so your edits are merged rather than skipped.

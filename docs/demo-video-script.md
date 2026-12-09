# Demo video script: "Causeway in five minutes, from the browser"

**What it shows:** a brand-new repository, Causeway installed from the GitHub
website, a coding agent picking it up, and the agent asking the right questions
instead of guessing. It follows [quickstart.md](quickstart.md) step for step, so
the video and the document never disagree.

**Length:** about 5 minutes. **Who records:** you, in one take per scene.
**Tools:** OBS Studio (free) or Loom, a browser, and your coding agent.

---

## Before you hit record (do this the day before)

1. **Do a full dry run on a throwaway repository.** Follow the quickstart start to
   finish. This is the real test of the workflow; if anything is off, it is a bug
   to fix before the video, not something to talk around on camera.
2. **Delete the dry-run repository** (Settings, bottom of the page, Delete this
   repository), so the recording starts clean.
3. **Pick the repository name** you will create on camera, for example
   `causeway-demo-app`.
4. **Set up the browser:**
   - Zoom to 125% (Ctrl and +, or Cmd and + on a Mac), so text reads on a phone.
   - Hide the bookmarks bar (Ctrl+Shift+B, or Cmd+Shift+B).
   - Close every other tab. Turn on Do Not Disturb.
   - Have these two tabs ready: your GitHub profile, and
     [templates/causeway-workflow.yml](../templates/causeway-workflow.yml).
5. **Set up your agent** signed in and ready to open the new repository, with
   nothing else in its history.
6. **Put the Step 6 prompt in a text file** you can copy from (it is below, in
   Scene 5). Typing it live is slow and invites typos.
7. **Set up the recorder:**
   - OBS: Sources, add **Display Capture** (or **Window Capture** for just the
     browser), and **Audio Input Capture** for your microphone. Settings, Output,
     Recording Format **mp4**. Canvas 1920x1080.
   - Loom: choose **Screen and Camera** or **Screen only**, pick the browser
     window, check the mic level bar moves when you talk.
8. **Record 10 seconds of test** and play it back. Check the sound, and that the
   text is readable.

**Recording tips**

- Record scene by scene. Pause between scenes; a cut is invisible, a fumble is not.
- Say less than you think. The screen does most of the talking.
- When you wait for GitHub (Scenes 3 and 4), keep recording and cut the wait out
  afterwards, or say the line that covers it.
- Move the mouse slowly, and rest it on what you are talking about.

---

## The script

Times are where each scene should end, so you know if you are running long.
"Say" lines are written to be read out loud; change any word that does not sound
like you.

### Scene 1. The hook (0:00 to 0:30)

| On screen | Say |
|---|---|
| The Causeway README on GitHub, scrolled to the top. | "Someone asked me the best question you can ask about a tool like this: what are the literal first steps? So here they are. A brand-new repository, the GitHub website, and whatever coding agent you already use. No terminal. Five minutes." |
| Scroll slowly to the **Start here** section and point at the quickstart link. | "Everything I do here is written down in the quickstart, linked right here, so you can follow along." |

### Scene 2. Make a repository (0:30 to 1:00)

| On screen | Say |
|---|---|
| Click **+**, then **New repository**. Type `causeway-demo-app`. | "I'll start from nothing, so you can see there's no trick." |
| Tick **Add a README file**. Click **Create repository**. | "One README, so the repository isn't empty. That's it." |

### Scene 3. Add the one file (1:00 to 1:45)

| On screen | Say |
|---|---|
| Switch to the `causeway-workflow.yml` tab. Point at the **Copy raw file** button and click it. | "Causeway installs through one GitHub Actions file. I copy it from the Causeway repository..." |
| Back in your repository: **Add file**, **Create new file**. Type `.github/workflows/causeway.yml` slowly. | "...and paste it into mine, at this exact path. GitHub makes the folders as I type." |
| Paste. Scroll the top comment into view for a second. | "The top of the file says what it does: install on a branch, and check every pull request after that." |
| **Commit changes...**, then **Commit changes**. | "Commit it straight to main." |

### Scene 4. Run the install and merge it (1:45 to 3:00)

| On screen | Say |
|---|---|
| **Actions** tab. Click **causeway** on the left. **Run workflow**, leave `3.2.0`, click the green button. | "Now the Actions tab. Run workflow, version 3.2.0." |
| The run appears and spins. (Cut the wait in editing.) | "It downloads a signed Causeway release, checks the checksum and the signature, and installs it. Nothing gets installed if the signature doesn't check out." |
| Green check. Click into the run. Show the summary: the branch name and the doctor report. | "Green. It didn't touch main. It put everything on a branch, and gave me a link to the pull request." |
| Scroll the doctor report slowly, pause on a couple of **INCOMPLETE** lines. | "And this is the to-do list. It's honest about what's still missing: who owns this system, how critical it is, who approves changes. Those are human decisions, and we'll hand them to the agent in a minute." |
| Click **open the pull request**, then **Create pull request**. Open **Files changed** and scroll a little. | "Here's what arrived. AGENTS.md is the rules card. And there's a small pointer for every agent: CLAUDE.md, the Copilot file, the Cursor rule, GEMINI.md. Whatever you use, it finds the same rules." |
| **Conversation** tab. Wait for **Causeway standard is intact** to go green. | "And from now on, this check runs on every pull request. If anyone hand-edits the standard, it fails." |
| **Merge pull request**, **Confirm merge**. | "I read it, I merge it. A person owns every merge." |

### Scene 5. Hand it to the agent (3:00 to 4:15)

| On screen | Say |
|---|---|
| Open your coding agent on `causeway-demo-app`. | "Now my coding agent. I'm using [name your agent], but this works the same in Codex, Cursor, Copilot or Gemini, because they all read AGENTS.md." |
| Paste the prompt below and send it. | "One prompt. Read the rules, run the doctor, fix what you can, and ask me about anything only I can decide." |
| The agent reads `AGENTS.md` and runs doctor. Let it run; cut the waiting in editing. | "It's reading the rules card and running the same doctor we saw in the browser." |
| The agent asks its first question, most likely about tier or criticality. Pause on it. | "And this is the part I care about. It didn't guess how critical my system is. It asked me, and it explained what the answer changes." |
| Answer one or two questions out loud as you type. | Answer for real. For the demo app: "It's a demo, nothing depends on it, and it holds no real data." |
| Show the pull request the agent opens. | "It comes back as a pull request, like everything else. I review it, I merge it." |

The prompt for Scene 5 (the same one as quickstart Step 6):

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

### Scene 6. What happens next, and the close (4:15 to 5:00)

| On screen | Say |
|---|---|
| Back to the quickstart, scroll to **Part 3**. | "From here, every new feature starts with a Survey instead of code. The agent asks about your limits and failure cases, writes them down with IDs, and every design decision it makes after that cites them." |
| Scroll to Step 8, the `impact.sh` prompt. | "So months from now, when a requirement changes, you ask what it touches, and you get a list of decisions to re-read, instead of a guess." |
| Back to the top of the README. | "That's it. One file, one button, one prompt. The quickstart is linked under the video. If you try it, tell me how long it took and where you got stuck. That's the feedback this project needs most." |

**End card (optional, 5 seconds):** the repository URL, `github.com/deiotte/causeway`,
and "Quickstart: docs/quickstart.md".

---

## Optional second cut: "Same thing, different agent" (about 90 seconds)

Proves Causeway is not tied to one tool. Reuse Scenes 1 to 4 from the main video,
or say "I've already installed Causeway, exactly like in the main video."

| On screen | Say |
|---|---|
| A second agent open on the same repository (if the first video used Claude Code, use Codex, Cursor or Copilot here). | "Same repository, different agent." |
| Paste: `Before writing any code: what rules does this repository want you to follow, and where did you read them?` | "First I just ask what it thinks the rules are." |
| The agent names `AGENTS.md` and a few rules. | "It found AGENTS.md on its own. Nothing to configure." |
| Paste the Step 7 Survey prompt from the quickstart, with a one-line feature. | "And it runs the same Survey, the same way." |
| Show its first one or two questions. | "Different tool, same questions. The rules live in the repository, not in the agent." |

---

## After recording

1. Trim the waits, and the first and last two seconds of each scene.
2. Add captions. Loom does this on its own; for OBS recordings, YouTube's
   automatic captions are fine once you fix the word "Causeway".
3. Title idea: **"Causeway: from empty repository to governed coding agent in 5
   minutes"**.
4. Description: one line on what Causeway is, the quickstart link, and "no
   terminal needed".
5. Delete the `causeway-demo-app` repository afterwards, or keep it public as the
   finished example and link it in the description.

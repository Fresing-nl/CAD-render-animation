# 0659 – Study: our own test machine (a self-hosted runner with a real graphics chip)

**Who:** worker · **Status:** running (12 Dec) · **Branch:** `claude/task-0659-test-machine-fmj8y7`
**Started by:** lead, 12 Dec 2026 (owner 15:0x) · **Model:** Opus · effort High · **Findings only** – `[skip ci]`
on every push; push the report, `tasks/0659/` and this task's TASKS.md row to `main`; no app code, nothing in
`.github/` on any branch.
**Area:** `tasks/0659-study-own-test-machine.md`, `tasks/0659/` (drafts, scripts, tables) – nothing else.

## Goal

A plan the owner can follow to turn a spare desktop at home into a test machine that GitHub Actions uses for the tests
GitHub's own machines cannot run (no graphics card there): real GPU renders, EEVEE on a real driver, the PC check's
Stress / Heavy timings on fixed hardware every night, the 100k ship, a real install from the release download – set up
so that a public repository cannot be used to run strangers' code on it. Ends with **"Choices for the owner"** (★ =
recommended) and proposed build tasks.

## The owner's words (12 Dec 15:0x)

"We could maybe setup a stronger setup machine with the 11600k 32gb pc and optionaly use something else for heavier
tests. That might be to much for GitHub machines and it would give some variability. And optionally I could get a
cheaper amd gpu or Intel for the 11600k machine to test with."

## Background

- **The hardware he has spare (describe it this way in the repository – no other detail of his home):** a desktop
  board with an Intel 11th-gen 6-core (built-in graphics if it is not a "KF" – the report asks him to confirm) and
  32 GB, no graphics card, still needs a power supply and a case; an older desktop CPU without built-in graphics; an
  older server with an older NVIDIA card (offline); a laptop with an entry-level NVIDIA laptop GPU (the "modest PC"
  for checks by hand – not a runner). His main PC (high-end NVIDIA) stays his work PC – never a runner.
- **Today:** every test runs on GitHub-hosted runners (`ubuntu-24.04`, two `windows-2025` jobs in
  `.github/workflows/tests.yml`; `stress.yml`). No GPU anywhere; the PC check's GPU lines, real render timings and the
  Stress / Heavy numbers come only from the owner running PC check by hand (CLAUDE.md, `fresing_render/pccheck/`).
  The 500-job layout: tasks 0583 / 0583a–d / 0583s.
- **The organization** `Fresing-nl` is on GitHub Enterprise Cloud (enterprise account "Fresing"). Self-hosted
  runners and runner groups are available there.
- **The repository is public** and has been forked by an outside account (27 Nov). GitHub's docs recommend
  self-hosted runners only for private repositories, because a fork's pull request can run its code on the machine.
  **Workers (AI sessions) push to `main` with permission many times a day** – a bad push must not be able to harm the
  machine or the owner's network either.

## Do

1. **What moves to the box** – go through `fresing_render/pccheck/` (Quick, Full, Heavy, Stress, Tour lines),
   `tests.yml`, `stress.yml` and the real-app tests: a table of every check that is skipped, faked (software GL,
   no GPU) or too slow on GitHub today, what it would prove on the box, its time on the box (estimate from the owner's
   numbers in task reports), and nightly / weekly / by hand. Include: Cycles on the GPU, EEVEE, the render queue, the
   100k ship (0465's generator), a fresh install from the newest release download, Stress / Heavy timings compared
   night to night. Say what stays on GitHub (everything that gates a merge).
2. **Not a merge gate (check this ★):** one box runs one job at a time – show why its results should be nightly /
   manual reports and never block the version claim (`tasks/MERGING.md`, `tasks/QUEUE.md`), or argue otherwise with
   numbers.
3. **Safety for a public repository** – read GitHub's current docs (quote the page and date) and design:
   runner group with **selected repositories** (this one) and **selected workflows** pinned to `main`; triggers only
   `schedule` and `workflow_dispatch` (never `pull_request` / `pull_request_target`); the organization's setting for
   approving fork workflows; no secrets / tokens on the box beyond the runner's own; a plain Windows user without admin
   rights for the runner service; a fresh work folder per run (or ephemeral / just-in-time runners – say what each needs
   and whether it is worth it for one box); the box on its own network segment if the owner's router can (plain words);
   disk / time limits so a runaway test cannot fill it. List what could still go wrong and how he would notice.
4. **Windows 11 or Linux on the box** – the users are on Windows; compare driver support (Intel built-in graphics,
   AMD, Intel Arc in Blender 5.2 LTS: Cycles HIP / oneAPI, EEVEE), set-up effort, and what the app's own tests need.
   Recommend one.
5. **A graphics card for it** – from blender.org's current requirements: the cheapest AMD and Intel Arc cards that
   Blender 5.2 LTS supports for Cycles GPU and EEVEE; what each adds for testing (a second / third GPU maker; the
   built-in graphics as the "office PC without a card" case); power supply and case needed (plain numbers). No shop
   links, no prices as facts – rough ranges with the date.
6. **The other spare machines** – when a second box is worth it (the older NVIDIA server as an "older NVIDIA" check),
   and the laptop: a short list of PC-check lines the owner runs there by hand now and then.
7. **On / off** – runner as a service, power plan, wake at night (Windows wake timers / Wake-on-LAN – what works
   without anything exposed to the internet), what a run does when the box is off (the job must not wait for days:
   `timeout-minutes`, a check that skips cleanly), power use per night (estimate).
8. **Results back** – how a night's numbers reach the lead and the owner: artifacts with the PC-check dump, a
   comparison against the last nights (a draft `tools/box_compare.py` in `tasks/0659/` – not in `tools/`), what counts
   as a slowdown worth a task, where a red night shows (the lead reads it at the status check through the API).
9. **A set-up guide for the owner** (`tasks/0659/SETUP.md`, his words: plain, numbered, ≤ ~1 hour): install, the
   runner, the runner group settings (which clicks), labels (e.g. `fresing-box`, `gpu-intel`), the first manual run,
   how to switch it off or remove it. Mark every step he must do himself.
10. **Draft workflow** `tasks/0659/box.yml` (**never** in `.github/workflows/` on any branch – a self-hosted job there
    would queue or run): the nightly run with the safety settings of step 3.
11. **Report:** "In short" (≤ 10 lines), the tables, "Choices for the owner" (★ first; at least: Windows vs Linux,
    which card if any, nightly vs by hand, ephemeral or not, which tests move), proposed build tasks (one owner per
    file; the Quality & delivery lane), open points. CLAUDE.md lesson if you found one.

## Done when

- [ ] steps 1–11 in the report and `tasks/0659/`; every GitHub / blender.org fact with its page and date
- [ ] nothing in `.github/`, no app code, every push `[skip ci]`
- [ ] TASKS.md: this row "done – findings (waits for the owner's picks)"

## Not in this task

Setting up the machine (the owner does it after his picks); any change to `tests.yml` / `stress.yml` / `tools/`; the
merge flow; buying advice beyond plain ranges; the owner's main PC as a runner.

## Running beside it

0604b–e, 0621b–e, 0622b–c, 0579b1–b3 (all app code) – no shared file. Findings only: no claim, no version.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**In short:**

**What was found:**

**Choices for the owner:**

**Proposed build tasks:**

**Open points:**

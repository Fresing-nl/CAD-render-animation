# 0659 – Study: our own test machine (a self-hosted runner with a real graphics chip)

**Who:** worker · **Status:** done – findings (waits for the owner's picks) · **Branch:** `claude/task-0659-test-machine-fmj8y7`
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

- [x] steps 1–11 in the report and `tasks/0659/`; every GitHub / blender.org fact with its page and date
- [x] nothing in `.github/`, no app code, every push `[skip ci]`
- [x] TASKS.md: this row "done – findings (waits for the owner's picks)"

## Not in this task

Setting up the machine (the owner does it after his picks); any change to `tests.yml` / `stress.yml` / `tools/`; the
merge flow; buying advice beyond plain ranges; the owner's main PC as a runner.

## Running beside it

0604b–e, 0621b–e, 0622b–c, 0579b1–b3 (all app code) – no shared file. Findings only: no claim, no version.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 12 Dec 2026, branch `claude/task-0659-test-machine-fmj8y7` (the session's
branch; the brief's `task/0659-…` was not made). Findings only: every push `[skip ci]`, 0 GitHub runs, nothing in
`.github/`, no app code, no claim, no version. One subagent read GitHub's and Blender's docs (below, "Sources"); I wrote
everything in `tasks/0659/` and checked its facts against the files it quoted.

**Files:** `tasks/0659/SETUP.md` (the owner's guide, ~1 h) · `tasks/0659/box.yml` (draft caller: schedule, dispatch,
watchdog) · `tasks/0659/box-job.yml` (draft: the box's own job, a reusable workflow pinned by commit) ·
`tasks/0659/box_compare.py` (draft night-to-night comparison, `--selftest` passes) · `tasks/0659/SOURCES.md` (every
GitHub / Blender quote with its file and date).

### In short

1. **Yes, worth doing – as a nightly reporter, never a merge gate.** The box tests the **released** Windows app every
   night with a real graphics chip: a fresh install from the published zip, the self-test, PC check Full and Stress on
   fixed hardware (night-to-night timings), Saturday Heavy at full size, Sunday the 100k ship. Nothing leaves GitHub.
2. **Safe for a public repository with three locks:** (a) triggers only `schedule` / `workflow_dispatch`; (b) a runner
   group for this repository only, with **"Selected workflows" pinned to one commit of a reusable `box-job.yml`** – a
   push to `main` (a worker's, or a mistake) cannot change what runs on the box; only the owner moves the pin;
   (c) the box runs no repository code: only that pinned file and the released zip (sha256 checked). Plus a plain
   Windows user, no secrets, its own corner of the network, disk / time limits.
3. **Windows 11** ★ (the users' system; GitHub already tests Linux in full).
4. **The 11600K's built-in graphics (UHD 750) cannot render Cycles** (Blender 5.2: Cycles needs NVIDIA, AMD RDNA1+ or
   Intel **Arc**). It still tests EEVEE, the window and the Stress view on a real Intel driver – the "office PC without
   a card". **Update 12 Dec (owner's answers):** the server's **RTX 2070 Super** (8 GB, Turing) can move into the box ★ –
   Cycles on the GPU from the first weeks for €0, and an older NVIDIA generation than the owner's RTX 3090. An AMD or
   Intel Arc card (RX 7600 class, Arc A380 / B570) stays an option later for a second maker.
5. **Still to buy:** power supply 550–650 W Gold, 1 TB NVMe SSD, a CPU cooler (K chips come without), and your case.
6. **Cost to run** (estimate): ~0.4 kWh a night, ~€3–5 a month, sleeping in between (a wake timer at 01:15).
7. Six build tasks (B1 = you, B2–B6 workers), all in the Quality & delivery lane.

### 1. What moves to the box (adds – nothing leaves GitHub)

How the times were found: GitHub's numbers from `tools/ci_layout_times.json` (Linux runner, the slowest of the last 3
runs per line: PC check Full = 267 lines ≈ 45 min summed, Heavy scaled down ≈ 10 min, the 187 tour stops ≈ 33 min);
the owner's PC (Ryzen 9 9900X, RTX 3090): Heavy 7 lines in 12 min (0.2.31, task 0033), today's 28 Heavy lines `expected`
sum ≈ 90 min, Stress 25 Nov (0.2.257, task 0465). The box has half the owner's cores and Cycles on the processor until a
card is in, so its times are **expectations**: CPU-bound lines ~1.5–2 x the owner's PC.

| What | GitHub today | What the box proves | Box time (expected) | When |
| --- | --- | --- | --- | --- |
| **Fresh install from the newest release download** (Install.bat from the published zip, sha256 checked) | Windows u / i parts install the run's own build on a fresh VM; the release jobs test the in-app update | exactly what a user downloads, on a real PC and driver, every night; install time | 3–5 min | nightly |
| **Self-test** (2 GPU lines) | "skipped: no graphics card" | real driver | < 1 min | nightly |
| **PC check Full, whole, in one Blender on one PC** | Linux in ~45 pieces on fresh VMs; Windows only the Windows lines (`WINDOWS_SKIPS` leaves out 14 long renders) | all 267 lines in one session like the owner's run – leaks and line-order effects; Windows renders at full size | ~45–75 min | nightly |
| **EEVEE** (`render.eevee`, `queue.eevee`, `heavy.stills_eevee`, `heavy.video_eevee`, `own.time_eevee`) | Linux: software GL (pictures "not judged"); Windows: "skipped (EEVEE could not start here)" | real shader compile and times on an Intel driver (then AMD / Arc); pictures judged | in Full / Heavy | nightly |
| **Window / view on a GPU** (`pc.gpu`, `stress.solid`, `stress.orbit`, `stress.live`) | skipped or software GL, 10 pictures, "not judged" | real pictures per second; with a card: built-in graphics + card, the case `gpu_choice` (task 0296) is for | in Stress | nightly |
| **Cycles on a GPU** (`gpu.device`, `render.gpu`, Heavy Cycles lines, `stress.render`) | skipped | **only with a card** (AMD HIP / Intel oneAPI – a second and third maker beside the owner's NVIDIA) | 1–3 min in Full | nightly, after a card |
| **Render queue** (`queue.video`, `queue.time_test`, `queue.schemes`, `scene.turntable`, `video.*`) | Linux small frames (`tools/ui_queue_small.py`); several left out on Windows | Windows' background Blender at full size, real times | in Full | nightly |
| **Stress timings** (29 lines, 11,228 parts) | by hand only (`stress.yml`, ~1 h); a shared VM's times vary 2 x (CLAUDE.md: 194–407 s for one test) | the same hardware every night: 15 % slower is real, not the runner | ~45–75 min | nightly |
| **Heavy at full size** (28 lines, 4K) | scaled down only (`FRESING_PCCHECK_HEAVY_SMALL`) | real sizes and peak memory | 3–5 h on built-in graphics; ~1.5–2.5 h with a card | Saturday |
| **The 100k ship** (0465's generator) | never; a 16 GB web machine ran out of memory at its model update (93 min run) | fits 32 GB: 0465's walls measured each week | ~1–1.5 h | Sunday (after B5) |
| **Learning hub tour** (mode tour) | Linux, in pieces | Windows, real pictures | ~30–45 min | Sunday |

**Stays on GitHub – everything that gates a merge:** precheck, every pytest piece, the 98 real-app tests, the PC check
and tour pieces, the Windows install parts, the release jobs, the release check. The box only adds a morning report.

**A night:** install 5 + self-test 1 + Full ~60 + Stress ~60 ≈ **2–2.5 h**; Saturday ≈ 3–5 h; Sunday ≈ 2–2.5 h. The
job stops after 7 h whatever happens.

### 2. Not a merge gate ★

- **Speed:** `main` took **11–19 releases a day** on 9–12 Dec (CHANGELOG headings). A full GitHub run is ~11 min on
  ~125 jobs at once; the box runs **one job at a time** and a night takes 2–2.5 h. As a gate, even Quick + install
  (~15 min) for 18 merges is 4.5 h a day in a row, and every task would wait behind it in `tasks/QUEUE.md`.
- **One box = one point of failure:** asleep, a Windows update restart, a power cut or a hung driver would stop every
  merge (the claim's run-out rule, task 0438, would hand claims on while nothing merges).
- **It tests the release, which exists only after the merge.** The box's question is "does what users get work on real
  hardware", not "may this change go in".
- **What a red night costs:** the release that broke reached users who pressed Update now that day; the lead sees it
  the next morning and starts a fix task. The owner himself installs every 4–10 updates (task 0386), so the box sees
  each release before he does. **Not a gate, and not a hold on "Offer the release to the apps" either** (that would
  delay every release to the next night).

### 3. Safety for a public repository

**What GitHub says** (all read 12 Dec 2026 from GitHub's docs source, `github/docs` on GitHub – `docs.github.com`
itself is blocked for web sessions; paths in `tasks/0659/SOURCES.md`):
- "We recommend that you only use self-hosted runners with private repositories. This is because forks of your public
  repository can potentially run dangerous code on your self-hosted runner machine by creating a pull request that
  executes the code in a workflow." – and "self-hosted runners should almost never be used for public repositories on
  GitHub, because any user can open pull requests against the repository and compromise the environment."
- "By default, only private repositories can access runners in a runner group, but you can override this."
- Selected workflows (Enterprise Cloud): "Pin non-reusable workflows to a branch. Pin reusable workflows to a branch,
  tag, or full SHA." … "Only jobs directly defined within the selected workflows will have access to the runner group."
- "Scheduled workflows will only run on the default branch."
- Push rulesets ("Restrict file paths") exist only for **private or internal** repositories – not ours.

**The design** (drafts `box.yml`, `box-job.yml`):

| Lock | How | What it stops |
| --- | --- | --- |
| Triggers | `schedule` + `workflow_dispatch` only; never `push`, `pull_request`, `pull_request_target` | a fork's pull request or a branch push starting anything on the box |
| Runner group "Test box" | Repository access: **Selected repositories** = this one; **Allow public repositories** ticked (off by default – needed for ours) | other repositories of the organization |
| **Selected workflow, pinned to a commit** ★ | the box's job lives in a **reusable** `box-job.yml`; the group allows `…/box-job.yml@<full SHA>` only; `box.yml` on `main` calls exactly that SHA | **any push to `main` changing what runs on the box** – a worker's mistake, a bad merge, a copied job in another workflow: GitHub refuses before the box sees it. Only the owner moves the pin (SETUP.md H). With a plain `box.yml` the pin can only be a branch (`@refs/heads/main`): then every push to `main` could change the box's job |
| No repository code on the box | no checkout; the box downloads the newest release's Windows zip and checks it against the sha256 GitHub stores for each asset (`digest`, seen on v0.2.488); the comparison ships inside the app (B4) | unreleased code. What runs is what every user runs |
| Fork approval | org (and repo) Settings → Actions → General → **Require approval for all external contributors** (default today: first-time contributors only; GitHub warns one merged typo fix is enough to skip that) | strangers' pull-request runs on GitHub's own machines – a second fence, the box is not reachable from them anyway |
| No secrets | `permissions: contents: read` on the box's job; no `secrets.*`; only the runner's own registration on the box | stealing anything from the box |
| A plain user | the runner service runs as a **Standard** Windows user `boxrunner` (the runner's default is NetworkService) | a bad release changing Windows, installing drivers or services |
| Fresh work folder | `C:\box\run` emptied at the start of every run (processes started from it killed first); only `C:\box\keep` (numbers) stays | one night's leftovers in the next |
| Limits | job 7 h (`timeout-minutes: 420`); ≥ 60 GB free or the run stops; watchdog on GitHub's machine cancels after 45 min unanswered (else a job waits up to 24 h) | a runaway run filling the disk or the night |
| Its own network corner | if the router can: a guest network / isolated port; else Windows' firewall with no inbound rules, no shared folders, no saved passwords of yours | a compromised box reaching your PCs or the old server's shares |

**Ephemeral / just-in-time runners – not worth it for one box ★ (no).** A JIT runner takes at most one job and is
removed; it needs a fresh configuration per job from the REST API (`generate-jitconfig`), which needs **admin rights
on the organization** – a token far stronger than the runner's own, stored on the box or on a second always-on
machine. GitHub's own note: "Re-using hardware to host JIT runners can risk exposing information from the environment".
For one machine the same cleanliness comes cheaper from the fresh folder + plain user, and the real lock is the pinned
job. Worth it only with several boxes or a disk image reset per run (Windows Sandbox / a VM – which hides the real GPU,
the thing we want to test).

**What could still go wrong, and how he would notice**

| Risk | Odds | Notice | Fix |
| --- | --- | --- | --- |
| A released version does something bad (it would do it on every user's PC too) | low | the night runs long, CPU busy at noon in Task Manager, router traffic | pull the cable; wipe; tell the lead |
| The pin and the caller do not match (after a change) | normal | run red: "not allowed to use the runner group" – the box untouched | owner moves the pin (H) |
| The box asleep / off / Windows restarted for an update | normal | morning summary "Test box: offline – night skipped" (watchdog) | look at the wake task; active hours 00–08 |
| GitHub drops or delays a scheduled run at busy times (docs) | occasional | no run that night | none needed; `:23` past the hour avoids the busiest minute |
| Box offline > 14 days → GitHub removes the runner (docs) | holidays | the run waits, watchdog cancels | SETUP.md steps 11 + 14 again |
| Runner too old (63 days without an update – docs; it updates itself by default) | low | runs stop being picked up | leave auto-update on |
| Disk fills (logs, caches) | low | run stops at the 60 GB check with a plain line | empty `C:\box\run`; B2 adds a monthly cleanup of the runner's `_diag` |
| A process the job started keeps running | low | CPU busy during the day | the next run kills everything started from `C:\box\run` |
| Someone gets the runner's registration file | very low | an unknown runner name in Settings → Actions → Runners | remove the runner, register again; nothing secret was on it |

### 4. Windows 11 or Linux – ★ Windows 11

| | Windows 11 ★ | Linux |
| --- | --- | --- |
| What it adds to testing | the users' system: Install.bat, the Tools shortcuts, the queue's background Blender, `gpu_choice`'s Windows graphics preference, real Windows drivers – none of it testable on GitHub with a GPU | Linux is already tested in full on GitHub (only the GPU is missing) |
| Cycles (Blender 5.2 manual) | CUDA/OptiX, HIP, oneAPI all "Windows and Linux"; AMD GPU denoise on Windows needs RX 7000+ (Linux: RX 6000+) | same backends; driver set-up harder (ROCm, Intel level-zero packages) |
| Intel built-in graphics | Intel's Windows driver (11th–14th gen now legacy: quarterly fixes only – Intel support page, search result only, not opened) | Mesa, works well |
| Set-up | ~1 h with SETUP.md, all by clicking | more typing; isolation easier (containers) |
| Isolation | plain user, folder rights, firewall | plain user, containers, read-only system – stronger, but not what users run |

### 5. A graphics card (later; phase 1 runs on the built-in graphics)

From the **Blender 5.2 LTS manual**, GPU Rendering (docs.blender.org, read 12 Dec 2026, "Last updated 2026-12-12"):
HIP "requires a AMD graphics card with the RDNA1 architecture or newer" (RX 5000 / 6000 / 7000 / 9000), Windows driver
Radeon Software 24.9.1+; hardware ray-tracing RX 6000+; GPU denoise on Windows RX 7000+. oneAPI "requires an Intel® Arc™
graphics card with the Xe HPG architecture" – Arc A- and B-Series, Windows driver …101.5518+. **The 11600K's UHD 750 is
not on either list: Cycles renders on the processor there** (my reading of the lists; the page does not name built-in
graphics). The manual also says a GPU that both shows the desktop and renders hits Windows' time limit, and advises
separate GPUs – on the box: **monitor on the motherboard (built-in graphics), the card only renders** – which is also
the office-PC-with-a-card case the app's `gpu_choice` handles.

| Card (rough ranges, 12 Dec 2026, not checked in shops) | Memory | Power | Adds for testing |
| --- | --- | --- | --- |
| **AMD Radeon RX 7600 class** ★ (~€250–300) | 8 GB | ~165 W, one 8-pin | AMD for the window, EEVEE **and** Cycles (HIP, hardware ray-tracing, GPU denoise on Windows) – the whole AMD path, a common card in users' PCs |
| AMD Radeon RX 6600 (~€180–230) | 8 GB | ~130 W | the same but denoising on the processor (Windows) |
| Intel Arc A380 (~€110–150) | 6 GB | ~75 W | Intel Arc in Cycles (oneAPI) – the cheapest Cycles card; needs Resizable BAR on (11th gen supports it) |
| Intel Arc B570 (~€200–240) | 10 GB | ~150 W | the same, newer generation |
| **NVIDIA RTX 2070 Super, from the server** ★ (owner's answer 12 Dec; €0) | 8 GB | ~215 W, 8-pin + 6-pin → **650 W** supply | Cycles OptiX / CUDA with RT cores at once (compute capability 7.5, in the manual's range); an NVIDIA generation older than the owner's RTX 3090 – no second maker, but the "older NVIDIA" check without a second box |
| none (phase 1) | – | – | the "office PC without a card": EEVEE, window, Stress view, install on Intel's built-in graphics |

8 GB matters for the big tests: 0465 measured the 100k ship's EEVEE at +5 GB of drawing data. A 4 GB card (RX 6400,
Arc A310) would only cover the small lines.

**Power supply:** the 11600K draws up to ~250 W in short bursts, board / SSD / fans ~50 W, a card 75–190 W:
**550 W Gold** for any card above, **650 W** for headroom. **Still to buy:** that power supply, a **1 TB NVMe SSD**
(500 GB minimum), a **CPU cooler** (K processors come without one; a tower cooler for ~150–250 W), the case. **Please
check the chip's name: i5-11600K has built-in graphics, i5-11600KF has none** (then a card is needed from day one).

### Your own case for both machines (metal, 3D print, wood)

Both boards are ATX. The design is yours; these are the limits it has to meet (standard sizes – measure your own parts):
- **Two ATX boards** (305 × 244 mm each, the standard ATX mounting holes), each with its rear I/O opening (158.75 ×
  44.45 mm) and **7 expansion-slot openings** at 20.32 mm pitch – the box's card needs 2–3 of them and 200–270 mm length.
- **Two power supplies, two power buttons** (ATX PSU 150 × 86 × 140 mm): each machine sleeps, wakes and fails on its own.
- **Heat:** the box up to ~450 W with a card for hours, the server its own share – give **each machine its own air path**
  (a divider), front/bottom in, back/top out, ~2 × 140 mm fans per side (fan holes: 120 mm → 105 mm apart, 140 mm →
  124.5 mm), dust filters on the intakes, PSU intakes free.
- **3D-printed parts near warm air:** PLA softens from ~55–60 °C – fine for brackets and covers away from hot air;
  **PETG** (~80 °C) or **ASA** (~95–100 °C) around the PSUs, the card's exhaust and the CPU cooler.
- **Wood:** looks and panels, not round the PSUs and the card's exhaust, never closing the air paths.
- **A welded steel frame: earth it** – both boards' mounting points and the PSUs' housings screwed to bare metal (no
  paint under the screws), so the frame is earthed through the PSUs' mains earth.
- **Network:** two cable ports (or one small switch inside); reach for the power buttons, a USB port and the box's
  monitor port (built-in graphics on the motherboard).

### 6. The other spare machines

- **The server (owner's answer 12 Dec: a 9th-gen 6-core on a Z390 board, an NVIDIA RTX 2070 Super, a NAS system;
  offline now) – never a runner** ★. A NAS holds files; test code never runs beside them, and it stays off the box's
  network corner (in the shared case: its own power supply, its own network cable). **Its card is the useful part:**
  moved into the box it gives Cycles on the GPU at once (section 5) – unless the NAS needs it for its own apps. A second
  test box is then not needed.
- **The laptop (entry NVIDIA laptop GPU) – by hand, not a runner.** It is the "built-in graphics + NVIDIA" laptop
  (Optimus) that `gpu_choice` was made for. Now and then (after a graphics task, or every ~10 updates), plugged in:
  1. PC check **Quick** (7 lines: `app.start`, `gpu.device`, `pc.gpu`, `import.crane`, `joints.rotate`, `render.gpu`,
     `queue.eevee`) – `pc.gpu` must say the card draws and renders;
  2. once a quarter PC check **Stress** (the view's pictures per second on a modest card);
  3. Help > Render this view and a Make output's video, timed by stopwatch.

### 7. On / off

- **Runner as a Windows service** (`config.cmd … --runasservice --windowslogonaccount .\boxrunner`): it starts with
  Windows, no login needed. Needs only **outbound HTTPS (port 443)** – nothing open to the internet (docs).
- **Sleep, wake at night** ★: sleep after 30 min idle; a Task Scheduler task "Wake the computer to run this task" at
  01:15 with **Allow wake timers: Enable** (works from sleep; not from a full shutdown). The run itself keeps the box
  awake while it works (`SetThreadExecutionState`, no admin rights needed), then it sleeps again. Wake-on-LAN would need
  another always-on device in your network – not needed. Windows Update: active hours 00:00–08:00.
- **When the box is off:** the watchdog on GitHub's machine cancels the run after 45 minutes with "offline – night
  skipped" (else GitHub keeps a job waiting 24 h); `concurrency` keeps at most one run waiting.
- **Power (estimates, not measured):** ~130 W average for ~2.5 h + ~3 W asleep the rest = **~0.4 kWh a night,
  ~12 kWh a month, ~€3–5** at €0.25–0.35/kWh; Saturday's longer run a little more. Always on instead: +~1 kWh a day
  (~€8–10 a month more).

### 8. Results back

- **Where:** each night is a normal run of the workflow "Test box (nightly)": its **summary** (the release tested,
  install time, each step's minutes, failed lines, the comparison table), its **log** (the same table) and
  **annotations** (`::warning::` for a newly failing line or a confirmed slowdown, `::error::` for a failed line).
- **The lead** reads it at the status check through the API, like any run (runs, jobs, logs, annotations – chats
  **cannot download artifacts**, CLAUDE.md section 5, so everything the lead needs is in the log). B6 adds
  `tools/ci_status.py --box` (the last 7 nights in one table).
- **The owner** gets the artifact (`C:\box\run\out`: the PC check's HTML report, text block, stress table, install log,
  `compare.json`) on the run page, 30 days.
- **The comparison** (`tasks/0659/box_compare.py`, draft): the box keeps one record per night and kind in
  `C:\box\keep\nights` (the PC check's own `history.json` keeps only 5 runs a kind); reference = median of the last 5
  nights; slower = the PC check's own rules (> 1.25 x and ≥ 1 s; Stress 1.15 x; metrics in ms ≥ 2 ms; a rate
  (pictures/s) lower); **a slowdown worth a task = slower two nights in a row** (one slow night is a Windows update or a
  virus scan), or a Stress line over its limit; newly failing / fixed / new / gone lines listed. One gap found: the
  history keeps metric values **without their units** (`core.run_record`), so the draft guesses times from names – B4
  keeps the units.
- **A red night** = install failed, self-test failed, or any PC-check line FAILED (the PC check itself always exits 0, so
  the job reads `history.json` and turns red itself). Slower is never red – it is a warning.

### Choices for the owner

1. **Operating system:** ★ Windows 11 (Home is enough; Pro gives more say over updates) · Linux.
2. **Card:** ★ a week on the built-in graphics, then **★ the server's RTX 2070 Super** (€0) · a new AMD RX 7600 class 8 GB
   (a second maker; RX 6600 cheaper) · Intel Arc A380 / B570 · no card ever.
3. **When it runs:** ★ every night Mon–Fri (Full + Stress) + Saturday Heavy + Sunday 100k ship and tour · nights only ·
   by hand only.
4. **The lock on what runs:** ★ reusable job pinned to a commit (you move the pin a few times a year) · pinned to `main`
   (simpler; any push to `main` changes the box's job).
5. **Ephemeral / just-in-time runner:** ★ no (one persistent runner, fresh folder per run) · yes (needs an
   organization-admin token on an always-on machine).
6. **Merge gate:** ★ no – a morning report · yes (not recommended: one box, 2 h nights, 11–19 merges a day).
7. **Which tests move:** ★ the table in section 1 (all additions; nothing leaves GitHub).
8. **Network:** ★ its own corner (guest network / isolated port) if your router can · firewall basics only.
9. **The server:** ★ never a runner (it is a NAS); its card moves to the box · keeps its card.
10. **Sleep:** ★ sleep + wake at 01:15 · always on.

### Proposed build tasks (Quality & delivery lane, one owner per file)

| Task | Who · model | Files | What |
| --- | --- | --- | --- |
| **B1** box hardware + Windows | **owner** | – | parts, build, Windows, SETUP.md A–E (~1 h after the build) |
| **B2** the box workflow | worker · Opus · Medium (Windows-only code: independent review) | `.github/workflows/box.yml`, `box-job.yml`, CLAUDE.md section 5 (a paragraph) | from the drafts; actions pinned by full SHA; first run with the owner (`quick`); **proves the lock**: a run whose caller names another commit must be refused (the docs do not say how a called reusable workflow is matched – test it); the watchdog; `_diag` cleanup; owner moves the pin |
| **B3** "built-in graphics only" in the PC check | worker · Sonnet · Medium | `pccheck/runner.py`, `pccheck/lines/app.py` | `gpu.device` / `render.gpu` say "skipped: built-in graphics only (Cycles cannot use it)" when Cycles finds no device but the window is drawn by a real GPU – instead of failing with "update the NVIDIA driver" or needing `FRESING_SELFTEST_NO_GPU`; then `BOX_CYCLES_GPU` goes away |
| **B4** nights archive in the app | worker · Sonnet · Medium | new `pccheck/nights.py` (from `tasks/0659/box_compare.py`), `pccheck/core.py` (`run_record` keeps units, `HISTORY_FORMAT` 2) | ships with the release, so the box runs no unreleased code; tests from the draft's self-test |
| **B5** the 100k ship in the PC check | worker · Opus · Medium | new `pccheck/stress_ship.py` (0465's `ship_scene.py` from branch `claude/study-whole-ship-cad-hwl39x`), `pccheck/stress.py` (a size choice) | Stress with the ship (`--ship 100k`), for the box's Sunday; scaled down on GitHub |
| **B6** lead's view of the nights | worker · Sonnet · Low | `tools/ci_status.py` (`--box`) | the last 7 nights: release, result, failed lines, confirmed slowdowns – from the logs |
| later **B7** the card | owner + a short worker task | – | card in, driver, `BOX_CYCLES_GPU=yes` (or B3's automatic), labels |

Order: B1 ‖ B3, B4, B5 (no shared file) → B2 (needs B4's `nights.py` in a release) → B6.

### Open points

- **Owner's answers 12 Dec:** the box's chip is an **i5-11600K** (built-in graphics: yes) on an **MSI MAG** board,
  exact model to check (it must be LGA1200: a Z490 / Z590 / B560 …; update its BIOS once – Resizable BAR, needed only
  for an Arc card). The Z390 belongs to the server: a 9th-gen 6-core, an **RTX 2070 Super**, a NAS system, offline now.
  Open: may the 2070 Super move into the box (does the NAS need it)?
- How GitHub matches a reusable workflow called from a caller against "Selected workflows" is not written in the docs
  read – B2's first job is to prove the refusal (else fall back to choice 4's second option and say so).
- The exact label of the "Allow public repositories" box on the **organization's** group page (the docs name it on the
  enterprise page; the API field `allows_public_repositories` is false by default).
- The box's times are expectations until its first nights; the first week sets the reference.
- Not checked today: Blender's own requirements page (blocked; search snippets: OpenGL 4.3, 2 GB video memory – the UHD
  750 offers OpenGL 4.5 per Intel's spec page, snippet), the 5.0–5.2 release notes, NVIDIA's driver plans for old
  cards, card prices.

### Lesson for CLAUDE.md (for the lead)

- `docs.github.com` is blocked for web sessions, but GitHub's docs source is public at
  `raw.githubusercontent.com/github/docs/main/content/…` (Markdown with Liquid; `data/reusables/…` hold the shared
  text): read GitHub's docs there and quote the file path (task 0659).
- A self-hosted runner group's "Selected workflows" can pin a **plain** workflow only to a branch; a pin to a commit
  needs the jobs in a reusable workflow (task 0659) – relevant to any future runner on this public repository.

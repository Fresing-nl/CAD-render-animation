# Automatic tests on GitHub: how a run works

For work on the CI tools, or a run you do not understand. The rules every task follows are in `CLAUDE.md` section 2 ("Working
efficiently with the automatic tests"), the commands in its section 5. The merge train: `merge-train.md`. "Section N" here
= `CLAUDE.md`'s.

`.github/workflows/tests.yml` runs at every push (any branch) and pull request – except a push that
changes only the task list (`TASKS.md`, `tasks/`): that starts no run, and `ci_status.py` says so –, on GitHub's
free runners (4 cores, no graphics card). A newer push to the same branch cancels the older
run; runs on `main` always finish. **Since task 0583d (10 Dec 2026) a full run is ~125 short jobs ("pieces") that
all start at once** – GitHub Enterprise gives the organization 500 jobs at a time – and takes about 11 minutes (10.7–10.8 measured, ~8 planned): as
long as its longest piece plus the precheck (~1 min) and the verdict, on whatever runner that piece draws. The planner `tools/ci_layout.py` (run inside the precheck) packs
every piece up to `TARGET_MIN` (8.0 with its set-up since task 1022; before that 8.8 without it; `ci_layout.fitting` adds 0.2 minutes at a time until both the job count and the longest piece fit. The search allows 20% above the greater of the target, the longest Linux piece and the Linux minutes per available job) minutes of plan from `tools/ci_times.json` and `tools/ci_layout_times.json`: pytest
files (each in a process of its own, four at a time, `tools/test_reach.py each`; files too long for that, over ~3 min
alone, two at a time and filled up with short ones, task 1004; a file too long for that too is cut by test with the
`ci_shard` plugin; a file that compares a clock with a limit runs alone, `tools/ci_timed.py`), real-app tests, the PC check Full and Heavy and the test tour cut into pieces of lines / stops (each tour piece
builds only the sets its stops use; a line that `requires=` another runs with it), and the Windows parts. Every matrix
starts with its longest piece; every job's timeout is 15 minutes (20 in task 0583a; or 1.5 x a longer piece's plan; a real-app test 10; a Windows part
also holds its wait for the build, up to 60 + 26 minutes, while its own work keeps a limit of 15; + 4 minutes in every job for a
checkout that hangs – task 0956). `python3
tools/ci_layout.py --table` shows the plan at several targets; `python3 tools/ci_precheck.py` lists the jobs.
The same job takes ~1.4 x longer on an AMD EPYC 7763 runner than on an Intel Xeon 6975P: the planner allows 1.5 x for
that in the timeouts. **The runner sets the wall
time** (task 0583d): the same real-app test took 194–407 s and ui1 173–293 s on different runs, so among ~125 jobs a
few always draw a slow runner; the times file keeps each item's last 3 runs and **the planner takes the middle of the 3**
(`ci_layout.usual`, task 1004; since task 1022 for the real app and Windows too). **How many jobs a run may have:** 178 (`ci_precheck.layout_too_big`); the precheck of every branch says how
many are left ("Room for new tests"). A target below 5 planned
no shorter run (7.3 min planned at 5, 4.5 and 4: the Windows install part and single tests of ~5 min set it).
**A run has more than 100 jobs:** read its jobs page by page, 50 a page (`ci_precheck.run_jobs`; 100 a page gave
"HTTP 502" for such a run). **A test longer than the
target sets the run's length:** split it (by test file; or as the old demo's clash check did: windows of frames in 4
processes at once – `tests/clash_windows_child.py`, proved in `tests/test_clash_windows.py`; tasks 0583c / 0583d). The
first job, `precheck`, picks the **mode** of the run (`ci_status.py` prints it):

- **full** – every job below.
- **docs** – the push changes only `docs/`, `site/`, `tools/build_site.py`, `tests/test_site.py`, `CHANGELOG.md`,
  `CLAUDE.md`, `README.md`, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `SECURITY.md`, `CONTRIBUTING.md`,
  `.github/ISSUE_TEMPLATE/`, `TASKS.md`, `tasks/` and at most the version line of the two version files, compared with
  a commit whose run is proven green (build + verdict green; a reuse run proves nothing by itself): only precheck,
  build, tooltip check, guide build and their tests (`test_user_guide.py`, `test_updates.py`, `test_ci_tools.py`,
  `test_site.py`). The commits looked at (task 0170): every commit the push brings, all parents (so a branch's green
  commit under "merge main + report"), then the old head and its first parents; a docs run of such a commit still
  going is waited for up to 6 min, a full one is not. `python3 tools/ci_replay_mode.py <run id>` replays the
  decision of a past run.
- **reuse** – a push to `main` whose git tree already has a green run (the fast-forward of section 2): no tests;
  the release jobs take that run's installer files after `release_tools.py verify-run` checked it again.
- **lane** (task 0171) – a branch push whose version equals the version where it left `main` (still being built),
  without `[full run]` / `[release rehearsal]` in its commit message: `tools/ci_groups.py` `lane_plan` maps the files
  changed since `main` to the tests that name them (a test file or real-app script naming the module's file name as a
  word; `ops_x` / `ui_x` also pick the tests of `x`), packed by the same planner; the build + Windows parts u / i / p
  only for Windows code (`WINDOWS_FILES`, `ctypes`, `sys.platform` …), the packaged self-test only for `selftest.py`.
  The PC check and the test tour never run in a lane run. Shared files (`FULL_FILES`, `FULL_PREFIXES`) or a file no
  test names → full. The verdict job is called "Tests - verdict (lane run - not a release check)", and such a run is
  never the green basis of a docs or reuse run. Try a mapping: `python3 tools/ci_groups.py --lane <file> …`.
- **catchup** (task 0383) – a branch push (not `[full run]`) whose nearest branch commit G with a proven run (full,
  or a catch-up / docs run on one) is followed only by a merge of `main` + version lines / stamps / documents:
  `git merge-tree G main` equals the pushed tree apart from those (conflicts only in documents allowed – and,
  task 0792, in the lists of `tools/shared_lists.py` when they hold what both sides have: their own tests then run too). Runs
  `ci_groups.catchup_plan`: the lane plan of what `main` brought since `merge-base(G, main)` (less its own version
  lines and stamps; `ci_groups.CATCHUP_REGISTRY`: the function list → `test_functions.py`, `tour.py` → the tour tests +
  the real-app tour, `pccheck/` → `test_pccheck.py` + the real-app PC check (heavy: pccheckheavy),
  `tools/ci_*` / `.github/` → `test_ci_tools.py`; any other shared file → full), plus the test files and real-app
  tests the branch changed, plus the build
  with the documentation checks and `test_tour_versions.py`, **plus always the PC check and the test tour (all their
  pieces)** on the merged code (task 0386, `ci_groups.CATCHUP_ALWAYS`, looked up by test name: the owner often
  installs only every 4–10 updates); Windows parts u / i / p only when `main` brought Windows code. The
  verdict is "Tests - verdict (catch-up)"; such a run **proves its tree** (docs and reuse runs may stand on it), so
  `main`'s fast-forward is a reuse. What it can miss: a test that reaches a module `main` changed only indirectly
  (it does not name it) and fails only with the branch's change – the same blind spot as lane runs, accepted because
  both sides ran every test green on their own (G's full run, and `main`'s own full or catch-up run). The PC check
  Heavy (scaled down) runs with the PC check's pieces; the Windows PC check runs on the combination only when `main`
  brought Windows code.
- **stale** (task 0383) – a branch run whose branch on GitHub has moved on to a commit that changes more than the task
  list (that push has its own run): the precheck cancels its own run (`actions: write` on that job only) before any test
  job starts. Measured over 300 runs (24–28 Nov): `cancel-in-progress` already stopped every older branch run once the
  newer one existed; this closes the gap of the first seconds. `main` is never stopped (a main run publishes its
  version).

**Width (task 0400; 500 slots since task 0583a):** the precheck also gives each matrix its `max-parallel` (output
`par`): the merge path (`main`, the claim holder's catch-up or full run (task 0466), a run started by hand) runs every
job at once; a work-in-progress run too when its jobs fit in the slots free beyond a reserve (`MERGE_RESERVE` 55 while a
claim is held – one merge run plus main's chain –, else `IDLE_RESERVE` 30), else what is free, at least `WIP_MIN` 60
(task 0752, chosen by replaying 15 Dec's evening, `tasks/0752/replay.py`: at 10 a run that started narrow crawled ~110
min; `ci_precheck.share`). `job_census` = `open_runs` (the API) + `census_of` (the count): busy = the organization's
jobs on a runner or waiting for GitHub outside this run; a work-in-progress run's matrix job queued over `WAIT_SEEN_S` is
**held back by us** (GitHub lists it `queued`) – not busy, not evidence. **Task 0653:** the slots are not taken as 500
blindly – every precheck measures them: jobs that nothing of ours holds back (`never_held`: single jobs, main, by hand,
the claim holder's push run, other repositories) waiting over `WAIT_SEEN_S` (60 s) while others run make the number
running the ceiling seen (`slots_seen`: at least `CEILING_FLOOR` 60, never above `SLOTS`); none waiting = `SLOTS`. Never stored or carried to the next run, so a lifted limit shows at once; the merge path is
never narrowed (it is our standing test of the limit). The summary line "Jobs at once" (a notice when a ceiling is
seen) says apart what is on a runner, waiting for GitHub and held back by us, and this run's width. Its warnings (a second `[full
run]`, a catch-up without the claim, a claim sitting after a green run) show in the run summary and as annotations;
they never fail a run. The precheck still refuses an old helper run (task 0466, removed by 0583a) as the green basis of a docs or reuse run
(`HELPER_MARK`).

**A failed piece** (task 0583a): the verdict's summary lists every piece (failed first, minutes and planned minutes,
`ci_status.py --pieces`). Re-running ONE failed job is enough (the run's page → the job → Re-run this job, or "Re-run
failed jobs"): the verdict runs again and, on `main`, the release jobs follow. A piece that is red because of the
change is fixed and pushed as always.

**A piece on a slow machine finishes nothing red** (task 1022; measured on 109 runs: the same work takes 0.7 to 1.6 x the
usual time by machine, and 4 to 15 pieces a run ended over 13 minutes):
- **It stops in time and hands over.** Each piece watches its own clock (`tools/ci_rest.py`): some 4 minutes before the job's
  limit it starts nothing new, ends what still runs, writes down what is green and leaves the rest as an artifact
  (`left-<t|r>-<piece>-<attempt>`). What it did finish counts, a red test is red at once.
- **The job "What is left over"** (`rest-plan`) shares the rest out over two or more new pieces ("Linux - test suite rest 1",
  "Linux - real app rest 1" …). It only runs when something was handed over. The verdict wants every handed-over file done.
- **A test that hangs is a fault, by name:** in the second round, one test that ran 8 minutes or more *and* 1.7 x its recorded
  time (5 minutes and 4 x, when it has one) is FAILED "did not end in …". What a stopped process says after the stop counts
  for nothing, its exit code too; what had failed before it stays red (`ci_shard.py` writes failures down as they happen). Anything else without time there is `OUT OF TIME <name>`: the piece is red, the train calls it a stopped piece.

**A slow GitHub turns nothing red** (task 0956; 28 – 29 Dec 2026, ~26 full runs at once: 360 jobs ran, hundreds waited):
- **The Windows pieces and the build.** Quiet: they start with the build and prepare meanwhile (job `windows`, saves ~1.5
  min). The precheck sees GitHub short of machines (`ci_precheck.windows_after_build`: it waited over a minute itself, jobs
  have waited that long, or this run does not fit beside the waiting ones): the job `windows-late` runs instead, the same
  steps, after the build – no Windows machine stands idle. The precheck's summary says so ("Windows after the build").
  The merge path counts no jobs and goes by the precheck's own wait alone. A piece that waits all the same gives the build
  60 minutes to get a machine and 26 from its start (`ci_wait_build.py`); a build that failed is said at once.
- **A checkout that hangs** is stopped after 2 minutes (it takes ~20 s, the longest of 4,000 took 76 s) and tried again, twice.
  The steps stand once in `tests.yml` as YAML anchors (`&checkout_1` …); a new job takes them with `- *checkout_1` ….
- **A push without a run:** `ci_status.py --wait` says "NO RUN" after 5 minutes (exit 1) and the command that
  starts a full run of the branch's newest commit by hand. An empty commit starts none (`paths-ignore`, tried).
- **By name:** the train and `merge_train.py --red <run>` call these "GitHub, not the task"; the train runs only the failed
  pieces again, up to 3 times, and sends nobody back for them. A test that failed beside them is judged as always. After
  three trains in a row red by GitHub alone no new one starts until a person starts a step by hand. A checkout that fails
  within seconds is not among them (a file name Windows cannot write): red like any other.
- **Every step of a Windows piece has its own `timeout-minutes`** (a test checks it): the job's limit holds the long wait.

When the precheck fails, nothing else starts. On `main` with a new version, three release jobs follow (below):

| Job | What it does | Time (run 42261621440) |
| --- | --- | --- |
| Precheck | `tools/ci_precheck.py`: the two version files agree; a branch that raised the version is newer than `main` and every release and has its CHANGELOG heading (else "someone took your version number: merge main and renumber to …"); every real-app script's `META` reads and has a key of its own, no PC-check line / tour stop gone since the branch left `main` unless `tools/pccheck_removed.txt` names it (task 0585a); every test file, real-app test, Full / Heavy line and tour stop in exactly one piece (the cover check, task 0583a); `TASKS.md` tables parse; picks the mode, plans the pieces (`ci_layout.plan`) and prints them with their planned minutes (`PLAN_MINUTES`); task 0584c: on `main` and a push that raised the version no `"next"` stamp and no `changes/<task>.md` (`check_next`, with a backstop over all of `fresing_render/`) | 0.1 min |
| Linux - test suite 1 … N (task 0583d: ~50 pieces; 0583a: ~11) | pytest with pytest-xdist (`-n 4 --dist loadfile`; files that fail under it run plain: `ci_layout.XDIST_PLAIN`, each with its reason – mostly time boxes; a file or piece whose one-core time x `XDIST_SLOWDOWN` (2.4: four workers share four cores) would not fit the target runs plain too), the `tests/test_*.py` files packed into pieces of ≤ `TARGET_MIN` minutes by `tools/ci_layout.py` from `tools/ci_times.json` (the slowest of each file's last 3 recorded runs, a new file joins by itself); a file longer than the target is cut by test (`tools/ci_shard.py`, single tests' times in `ci_layout_times.json` `pytest_big`); one piece also runs the packaged self-test (`test_install_linux.py`). A venv cache (by the hash of `tools/requirements-dev.txt`) saves the package install | ≤ ~5.3 planned each (0583a: ~11.5; before it 10 groups of 16–33 min, task 0487) |
| Linux - test suite demo 1 | task 0145: the files that open the made demo project (they import `tests/demo_made.py`: `test_demo_project*.py`; task 0247: one group) run in a piece of their own (`ci_layout.DEMO_MAKE`). Each demo job first makes the demo (`python tests/demo_made.py <dir>`, ~1.5 min) and sets `FRESING_DEMO_MADE` (task 0383: the separate make job and its artifact were one more job for one group). On a chat machine the first demo file of a pytest session makes it, the others reuse it. A new demo check: a `test_demo_project_<topic>.py` with `from demo_made import made`, not a longer file | ~4 min (make ~1.5 + checks; the cable-lay demo took 3.7 + 4 x 6–10) |
| Linux - real app r1 … rN (task 0583d: ~45 pieces; 0583a: ~20) | `tools/ci_real_app.py --only <tests> --pcc <pieces>`: whole real-app tests (`TESTS`, `MIN_CHECKS`, read from each script's `META`, task 0585a) packed by `tools/ci_layout.py` from `tools/ci_layout_times.json` `real_app`, and pieces of the PC check Full, the PC check Heavy (scaled down, task 0033) and the automatic test tour (mode Tour, task 0059): each piece runs its lines (`FRESING_PCCHECK_ONLY`, plus the lines they `requires=`), a tour piece builds only its stops' sets (`FRESING_TOUR_SETS`), judged by `tools/ci_check_pccheck.py`: every line id of the piece must be in the report (a whole run: every id the code declares, task 0585a) (`ci_layout_times.json` `pcc_linux` = each line's seconds). The precheck's cover check: every test, Full / Heavy line and tour stop in exactly one piece. Blender 5.2.3 under xvfb, each piece installs the extension itself; no pip cache (only `markdown` is installed) | ≤ ~5.3 planned (task 0583d: the queued videos of ui1, callouts, surroundings and video render in small frames – `tools/ui_queue_small.py`, the queue's `scale`; surroundings and start are two tests each; 0583a: ~11–13.7, ui1 alone the longest) |
| Build the Windows installer zip | `tools/build_release.py`, as for a release, plus an "old" build (`--version-as 0.0.1 --template-from tests/data/old_app_template`); installer, old installer and the update listing go to the Windows job; mode docs: also `tooltip_report.py --strict`, `build_guide.py` and the documentation tests | 0.6 min |
| Windows - install u / i / p1…pN / b1…bN (task 0583a; `-Part` of `tools/ci_windows_install.ps1`) | Each part starts with the precheck, prepares (checkout, Python, Blender's zip from the cache) while the build runs, then waits for the build (`tools/ci_wait_build.py`; when GitHub is short of machines it starts after the build: "A slow GitHub" below) and takes its artifacts: every part tests the one zip the build made. **u:** the old build installed with `Install.bat -UpdateUrl` (local listing in a folder with a space and an accent) updates itself in the app (`update_test_blender.py`: check, Update now, helper, restart). **i:** the current zip unzipped into a folder with a space and an accent, `LOCALAPPDATA` with a space and an accent, `Install.bat` unattended (install, then repair), files, shortcuts, icons, the toolbox, the self-test from its Start-menu shortcut, then `Uninstall.bat`. **p1…:** install once + the pack, then a piece of the Windows lines of the PC check Full from its shortcut (`-PcCheckOnly`). **b1…:** install once, a piece of the PC check Heavy (scaled down). Parts a / b / all of the script still work by hand.
**Which PC-check lines run where (task 0063):** Linux runs all Full lines (in pieces); Windows runs all Full lines except `video.labels`, `video.multi_lift`, `queue.time_test`, `queue.video`, `scene.turntable`, `tour.make_1` … `tour.make_6` (task 0583d: the Learning hub's line in six), `looks.materials`, `milling.coolant`, `milling.toolpath`, `motion.fade` (task 0108) (long renders of the app's own code, `WINDOWS_SKIPS` in `tools/ci_pccheck_lines.py`) – the Windows-specific parts (install, start, import, CPU render, the queue's background Blender, update check, the launch from the shortcut, the report) stay | u ~2, i ~5, p / b ≤ ~5 planned each (task 0583a: ~7–12; before it A and B ~12 min each, after the build) |
| Tests - verdict | sums up: full = every job above green, docs = build green, reuse = precheck green, lane / catchup = every planned job green (catchup: and the build); stale fails; the release jobs need it. Its summary lists every piece (task 0583a) | < 0.1 min |
| Publish the release (only `main` with a new version, all tests green) | `tools/release_tools.py`: tag `v<version>`, installer, extension, `index.json` (names the zip beside it, task 0790), `changelog.json`, CHANGELOG section as text; not "latest" yet. The creation stays this job's LAST step: run again, it finds the release and publishes nothing | < 1 min |
| Fetch the published files back into a folder (task 0790) | `tools/release_folder.py` with the job's key; a rehearsal also shows that the address answers 404 without one | < 1 min |
| Windows - an installed old version updates itself from the release | the old build, update address = a folder with the release's own files (fetched back with the key), must find and install it | 2-3 min |
| Offer the release to the apps | only after that check: marks it "latest", the address every installed app asks; `release_tools.py offered` checks it with the key | < 1 min |
| Delete the rehearsal draft | only after a `[release rehearsal]` branch push (docs/UPDATES.md) | < 1 min |
| Landing page (GitHub Pages) | after "Offer the release": `.github/workflows/pages.yml` builds `site/` with `tools/build_site.py` (newest release, its What's new, the guide) and publishes it; the same workflow runs on a push to `main` that changes `site/` or `tools/build_site.py`, and by hand (Actions → Landing page → Run workflow) | ~1 min |
| Site kit (`.github/workflows/site-kit.yml`, task 0112) | on a push to `main` that changes `site/render_kit/`, `tools/site_projects/` or `tools/make_site_projects.py`, and by hand: clones Thor and the CEB press, writes their STEP files, checks the shipped joint sheets still match the sources, packs the render kit and puts it on the **draft** release `site-kit` (replacing only the kit zip; the owner's uploads stay). Drafts are invisible to the apps and the version checks | ~2 min |

Blender is downloaded once per version (checked against its SHA-256) and kept in GitHub's
cache; the version comes from `installer/Install-FresingRender.ps1`, so raising it there is
enough. On the runners `FRESING_SELFTEST_NO_GPU=1` turns the two graphics-card checks of the
self-test into "skipped: no graphics card"; every other self-test line must be OK
(`tools/ci_check_selftest.py`).

**Reading the results from a chat** (the `gh` command works through the chat's proxy):

```bash
python3 tools/ci_status.py --wait              # run of the current commit (HEAD); waits ≤ 9 min, exit 2 = call again
python3 tools/ci_status.py --branch main --wait  # run of the newest commit on main
python3 tools/ci_status.py --run <id> --log "Windows"   # whole log of the jobs matching "Windows"
python3 tools/ci_status.py --run <id> --record   # a green run's times -> tools/ci_times.json (balances groups)
python3 tools/ci_precheck.py                   # the precheck's checks, on a chat machine (before pushing)
python3 tools/merge_train.py --queue --task NNNN   # after the green [full run] AND the report push: queue, end the turn
python3 tools/merge_train.py --settle          # task 0792: in YOUR merge that git stopped – the lists every task writes again
python3 tools/merge_train.py --queued          # the merge train (tasks/TRAIN.md): waiting, on the train, left, main red
python3 tools/merge_train.py --red <run id>    # a red run's failing tests, as the train reads them (task 0823)
python3 tools/merge_train.py --step --dry --branches <a>,<b>   # build a train of these green branches, push train/dry-<time>
python3 tools/stamps.py --check                 # "next" stamps and changes/ files in this tree
python3 tools/ci_status.py --claimed            # the version claim on main and its age (task 0383) – the train's too
# the claim path (the fallback, section 2 "One merge at a time"):
python3 tools/ci_status.py --claim / --unclaim  # take / give back the claim
python3 tools/ci_status.py --claim --when-free --wait-min 110   # task 0584b: queue + take the claim in turn (background)
python3 tools/stamps.py --land                  # task 0584c: after the claim – merge main, write the numbers, commit, push
python3 tools/ci_status.py --check              # do I still hold the claim? exit 3 = lost (task 0438) – before the fast-forward
python3 tools/ci_usage.py --since 2026-11-29T16:00   # task 0400: where the job slots went (modes, waits, per task, claims)
```

It only shows the run of exactly that commit (never an older one), prints its mode (full / docs / reuse),
lists every job with its time (flagged SLOW above 1.5 x its time in `tools/ci_times.json`), the total and, for a failed job, the failing step, the error lines and the log up to the error. Each job also prints its verdict as a table (which test, which self-test line)
in the log and on the run page ("Summary"). The chats can read runs, jobs, logs and
annotations through the GitHub API, but **cannot download the run's files** (artifacts:
screenshots, self-test reports, logs) - their storage is blocked by the proxy; the owner can
download them on the run page. A chat may push files under `.github/workflows/`, but cannot
delete branches on GitHub (refused, like tag pushes): name leftover branches in the report so
the owner can delete them on github.com (Code → branches → bin icon).

Big test model: the "EGR line" STEP (78 MB, 2,789 placed / 584 unique parts, 4.2 M triangles)
is a public model from GrabCAD, **not** the owner's or his clients' design. It is not in the
repository (its maker's rights: do not redistribute it). Ask the owner to attach it when a task
needs it. Its part names follow its maker's conventions, not the owner's: for sorting coverage
on the owner's own naming, ask him for one of his own models (attached in the chat only). Small test models are in `tests/data/` (made by `tools/make_test_step.py` and
`tools/make_test_crane.py`).

## The rules of section 2, with their details

- **Push when the work is ready, not after every edit.** A newer push to the same branch cancels the running
  run – and that run has already held runners others waited for. Run the tests of your area locally first; push once with code, tests and guide
  together, then **wait for that run** (`ci_status.py --wait`) before the next code push. Reports, `TASKS.md` and
  `tasks/` files go in a **separate last push** that touches only those (no run starts).
- **Lane runs while you build (task 0171).** A branch push whose version is **not raised yet** runs only the tests
  that name the files your branch changed (mode **lane**: e.g. a change in `blender/web3d.py` starts 2 pytest jobs,
  no real app, no Windows). The precheck lists what it picked and why. A test counts only when it uses the module (an import, `module.x`, `mod("blender.module")`);
  the files every task appends to (`functions.py`, `tour.py` + `tour_sets/`, `pccheck/`, `places.py`, `tools/ci_*`, `.github/`) run
  their own checks; `__init__.py`, `props.py` and `ui.py` stay lane when your change there only **adds**; a file no test
  names is followed to the files that import it; picked real-app tests run alone, packed into a job or two; Windows
  only when the changed lines touch Windows code. Still a full run: an edit (not an addition) of `props.py` / `ui.py` /
  `__init__.py`, `reimport.py`, `animation.py`, `handlers.py`, `build.py`, `importer/`, packaging, `installer/`. A lane
  run is **not a release check** and proves nothing.
- **ONE `[full run]` per task (task 0400).** While building: lane runs only. When the branch is finished, its last
  code push carries **`[full run]`** in the commit message (version still not raised): that green full run is the
  basis of the train's catch-up (task 0383; a train of one, or `--land` on the claim path). A second `[full run]` only after a red one – the precheck warns in
  the run summary at a second one, and when a catch-up would have done (after a merge of `main`, never write `[full
  run]` again).
- **A red piece: re-run only that job (task 0583a).** Every test job is a piece of its own; the verdict's summary
  lists them all (failed first). When one failed for a reason outside your change (a runner lost, a known flaky stop),
  open the run's page → that job → **Re-run this job** (or "Re-run failed jobs"): the verdict and the release follow
  when it goes green – no new push, no new full run.
- **The merge path first (task 0400; widths task 0583a).** The organization runs 500 jobs at once (GitHub Enterprise
  since 10 Dec 2026, `ci_precheck.SLOTS`; the other `Fresing-nl` repositories share them;
  House Planner is on the owner's personal account) and GitHub queues first come, first served. Runs on `main` and the
  catch-up – or full run, when its push must run full (task 0466) – of the task holding the claim run every job at
  once; every other run (lane runs, a branch's `[full run]` pushed before the claim) also runs every job at once when
  they fit in the slots free beyond a reserve, else what is free (at least 60, task 0752) – the precheck's "Width" line
  says which. **The slots are measured at every run (task 0653):** when jobs that nothing of ours holds back (a precheck,
  a build, a verdict, a job of `main`, of a run started by hand, of the claim holder's run, of another repository) have
  waited over a minute for a runner, the number GitHub runs at that moment is the ceiling (at least 60) and work in
  progress is sized against it; none waiting = 500. **A matrix job held back by its own run's `max-parallel` is listed
  as `queued` by GitHub (task 0752)**: it is "held back by us" – never a ceiling, never a busy slot (counting them made
  each narrow run make the next one narrow: 15 Dec evening, branch runs 75 – 110 min). Nothing is stored – the day GitHub lifts its limit (GitHub support, ticket #5132294: 180 standard jobs at once until 15 Dec; raised to 360, ramping up – full 360 no later than 17 Dec 2026 18:02 UTC; 500 automatically once the new enterprise account has billing history. One shared pool for Linux + Windows + macOS jobs and for every repository – public and private – in every organization of the enterprise `fresing`: CI in a private repository takes slots from this one) the next run goes
  full width, and the merge path always asks for every job. Every run's summary says it ("Jobs at once": on a runner ·
  waiting for GitHub · held back by us). `python3 tools/ci_usage.py --since <time>` measures where the slots went (its
  "Jobs at once" table: per hour the most on a runner, the waiting and the held back then, and the first hour with more
  than 100). `tasks/0752/replay.py` replays an evening of runs under a width rule (how `WIP_MIN` 60 was chosen).
- **A red run:** read the failing step with `ci_status.py` (do not re-run blindly). Run **the failing groups
  locally**, fix everything you find and push **once**. Never push one fix at a time: each push cancels the running
  run, and that run has already held runners other tasks were waiting for. A
  run that fails in `precheck` is a version / changelog / list problem (its message says what to change): fix that
  and push.
- **A new test:** a new `tests/test_*.py` file joins a pytest piece by itself; a new real-app script
  `tools/ui_test_<name>.py` declares itself at its top with `META = {"key": "<name>", "checks": <the number it reports>,
  "run": "app", "about": "Real app: …"}` (task 0585a; `"run"`: `app` / `background` / `driver`, `"checks_quick"` for
  UITEST_QUICK) – nothing else to edit: `ci_real_app.TESTS` / `MIN_CHECKS` are read from the scripts, the planner packs
  it (`tools/ci_layout.py`); a test that gets more checks raises its own `"checks"`. A `ui_test_*.py` without META must
  be started by another script (the precheck says so). **Before the `[full run]` give a new test its time** (task 1022):
  `python3 tools/ci_status.py --time tests/test_x.py` runs it and writes `SECS = 40` (`"secs": 40` in a META) at its top;
  without one the precheck stops the full run. The recorded time of a green run replaces it. A file that fails under pytest-xdist goes into `ci_layout.XDIST_PLAIN` with its reason. After a big
  change in test times: `python3 tools/ci_status.py --run <green full run> --record` (it takes the machines' speed out,
  file by file against the middle of all) and commit `tools/ci_times.json`
  and `tools/ci_layout_times.json` (they balance the pieces).

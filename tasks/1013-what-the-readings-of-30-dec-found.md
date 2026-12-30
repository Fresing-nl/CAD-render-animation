# 1013 – What the readings of 30 December found (1007a, 1007c)

**Started by:** lead, 30 Dec 2026, 05:0x · **Builds:** second AI, `tasks/SECOND-AI.md`, "Building" · one `[full run]` each, at the end; "READY FOR THE LEAD: NNNN".
**Read:** your part here and its finding in `tasks/1007/a/REVIEW-2nd.md` or `tasks/1007/c/REVIEW-2nd.md`, which has the steps to repeat it. First repeat it, then mend it; a test that is red before.
**Looked up in the code by the lead:** a **1**, b, e and g **1** are right as described. The others are taken from the reading.

| Part | What | Model | Starts |
| --- | --- | --- | --- |
| **a** | Lifting at sea: two ways to a wrong green | GPT-6.3 Astra · High | after 0982 and 0999a on `main` (same files) |
| **b** | A gas carrier that would not stand upright is accepted | GPT-6.3 Astra · High | **now** |
| **c** | Ore is drawn high and counted low | GPT-6.3 Astra · Medium | after 0892b and 0890e3 (`ship_space.py`) |
| **d** | Wash keeps its old cross-current | GPT-6.3 Astra · Medium | after 0843b and 0838d (`vessel_work.py`) |
| **e** | One customer's file names travel in another customer's project | GPT-6.3 Astra · High | after 1000h, 0987b, 1006e (`queue.py`, `handlers.py`) |
| **f** | The render server gets only what the picture uses | GPT-6.3 Astra · High | after 0990b (`server/`) |
| **g** | Left-over files and logs that name a customer | GPT-6.3 Astra · Medium | **now** |

# 1013a – Lifting at sea

**Files:** `blender/lifting_ship_rows.py`, `core/lifting_ship_path.py`, their tests. **Branch:** `task/1013a-no-wrong-green-at-sea`
1. **Waves of 1.03 m are read in the chart for 1.0 m** (1007a 1): `SAME_SEA` = 5 cm counts as equal also where the next column carries less, so 103 % reads 74 %, green, and the same sheet says both. The rule of `tasks/0858/SHIP-API.md` holds: the next higher column, always. A height typed as the chart's own stays that column. The sheet names the wave height it used, with two decimals.
2. **The worst moment can lie between the ones looked at** (1007a 2): over 3,000 poses only the neighbourhood of the three worst is filled in, and a chart's step can start elsewhere. Look at every pose where a chart row or a limit changes, or show "not checked"; never green when not everything was looked at. Say what it costs in time for a film of 5 minutes.
3. **The sheet adds the hook block again** in "How it came about" when the chart includes it (1007a 4).
**Done when** also: 300 random lifts at sea, green only where a full look at every pose with your own sum says so.

# 1013b – A gas carrier's round tanks

**Files:** `core/boats/ship_goods.py`, `core/boats/ship_parts/cargo_tanks.py`, `tests/test_ship_goods.py`. **Not:** `ship_space.py` (0890e3 runs there). **Branch:** `task/1013b-round-tanks`
`Cargo.share` lowers the middle of weight in a round tank as if it were a box. The lead's own sum for the reading's ship: tank radius 22.6 m, 80 % full, middle at **19.02 m** over its bottom, the app says 18.04. The ship then has +0.42 m of stability on paper where it is about -0.26, under the app's own limit of 0.15, and nothing is said.
1. The right middle for a ball at every filling, empty to full; the same question for every other shape that is no box (lying cylinders, tanks with sloping sides, holds with hoppers): list them, mend what is wrong.
2. Which ready-made ships change their figures? A table before and after. One that falls under the limit is mended in its ballast or its cargo, not in the limit, and named in the report.
**Done when** also: against 200,000 thin slices, within 1 mm, at 20 fillings.

# 1013c – Ore as it is counted

`core/boats/ship_space.py`, `ship_parts/cargo_hatches.py`: the sum fills the hold to 5.1 m under the water line, the picture shows a heap near the hatch, 5.5 m higher (1007a 5). Draw what is counted; the sea stays out of the open hold. **The look changes: two pictures for the owner's OK before it is queued.**

# 1013d – The wash forgets an old current

`blender/vessel_work.py`, `tests/test_wash_app.py` (1007a 6): current set to 0 after Build, and the foam goes on sliding sideways. Clear a curve that became constant. Every other setting of the vessel's work the same way: change it after Build, compare with a fresh Build, also after saving and opening.

# 1013e – One customer's names in another's project

**Files:** `blender/queue.py`, `blender/handlers.py`, one field in `props.py`; tests. **It holds the owner's work:** no waiting job is lost, whatever happens. **Branch:** `task/1013e-queue-stays-on-the-pc`
Opening or saving any project writes the whole PC queue into it: path, shot and camera of **every** customer's jobs (1007c, first finding). The panel shows the PC queue as today, and nothing of another project is in a file: Save, Save as, Save copy, backups, the render copy, the copy for the server, a project sent to a colleague.
1. The way that asks least: the list is drawn from the PC's queue and never saved. Look what else reads the saved list (a project moved to another PC, an older version, the queue switched to "this project only").
2. **Projects saved before:** foreign rows go at the next save; say it once in What's new.
**Done when** also: two projects with made-up names, every function that writes a file, every file searched for the other's names: none.

# 1013f – The server gets what it needs

`blender/server_link.py`, `server/sender.py`, `docs/COMPANY-USE.md`: a logo of a switched-off print base went to the server (1007c, second finding), because every file field is taken along. Only files **this** job reads; the list is shown before sending, with sizes. Better one file too many with its name on the list than a render that fails for a missing one: tests for every kind of file a render uses.

# 1013g – Left-over files and logs

**Files:** `blender/material_picker.py`, `material_picture_runner.py`, `blender/last_picture.py`, `docs/COMPANY-USE.md` and `fresing_render/licenses/COMPANY-USE.md` (kept the same), in `docs/guide/190-troubleshooting.md` only the paragraph on the picture log (1005 has the rest). **Branch:** `task/1013g-left-over-files`
1. A material picture that fails leaves its folder with the customer's names in the temp folder. It goes, a short reason without paths stays.
2. **Help for support without other customers in it:** a button or menu line that copies the part of the log of the last picture, with folder, user and project names replaced, and shows it before it is copied. The guide says to send that.
3. The company page: the network table as 1007c found it (both probes, pack check, links, shared folders, loopback, resume), rows numbered once.

# Later, brief by the lead

After 1010, 1000a, 1006j and 1006e: names of left-out parts in the print folder · names of exploded views in the 3D page · "Clear import cache" counts what is really gone · remembered words and test pictures · redirects of libraries · **"Delete this customer from this PC"** (the owner says first whether he wants it).

---

## Reports

### 1013g – Left-over files and logs

**Branch** `task/1013g-left-over-files` from `ba96033c9`. Requested GPT-6.3 Astra · Medium. The session identifies itself as Codex based on GPT-6 and does not expose the exact picker name or effort. Medium suited this work.

- Repeated 1007c with a missing material file. The invented customer name survived in all three temporary files. The app now discards worker output, gets a short reason by exit code and removes its job folder after completion, failed start or normal shutdown. The watcher survives opening another project. A forced app crash or a locked folder can still leave files. No older folders are swept.
- Logged two customers' saves and found both paths in the local log. **Help > Last picture for support…** previews only the newest entry. It keeps the time, timings and known reasons, replaces paths and omits free text. Copy takes exactly the preview, even if another render finishes meanwhile. An unreadable last line offers nothing. The full log stays private on the PC.
- Updated the picture-log paragraph and both identical company pages. Network rows 1–14 cover both probes, pack checks, browser links, share writes, redirects, loopback and server reconnection.
- Linux, bpy 5.2.3. The new tests failed before the fix. All 12 now pass, including a real worker failure, a refused start, a preserved earlier image, menu registration and clipboard checks. Also passed 339 material and render checks, 63 form and menu checks and 84 guide, package, location, library and undo checks. Guide built. Local Chromium blocked file URLs so Playwright loaded the generated test HTML in memory for the same browser assertions. No desktop Blender 5.2.3 click test (download refused), Windows or GPU check here.
- The first push returned HTTP 401. The retry published the same commit, `c44dc076b`. Its only [full run on GitHub](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52756086532) passed in 20.3 minutes. GitHub reported 160 successful jobs including the verdict, 8 skipped and no failures. No fixes or reruns needed. Left for the lead without queuing or merging.

### 1013f – The server gets what it needs

**Branch** `task/1013f-server-files` from `main` at `ad97091f6`, with 0990b at `7f56cbe84` and 1013g at `67e912a13` merged first.
Both earlier reports and both sets of company guidance are retained. The brief requested GPT-6.3 Astra · High. The session
identifies itself as Codex based on GPT-6 and exposes neither the picker name nor the effort. High suited the privacy and resume
checks.

- Repeated 1007c finding 2 with a still and a switched-off print base. Before the fix the loopback receiver had a byte-for-byte copy
  of the test logo. Now neither its bytes as a separate file nor its name in the upload manifest reaches the receiver.
- A queue copy records the uses of its outside files locally. The sender selects the inputs of the jobs starting together, including
  Render again, before hashing. It ignores skipped jobs. Old lists without usage information ask for the job to be added again. A
  new render setting that reads a file needs an explicit rule in `server_link._inputs`.
- **Files for the render server** shows the destination, full paths, byte counts and potential earlier frames. Send allows the
  upload. Cancel leaves the jobs waiting. The connection and version checks happen first. An approved run can resume. Reuse is
  limited to the previously listed frame paths and sizes, with the film and receipt checks from 0990b. Direct scripts and background
  Blender run without the desktop dialog. If a delayed start is handed off on exit, this PC renders it because the window is gone.
- The full project copy still includes packed files, settings and local paths. For uncertain dependencies such as animated picture
  numbers the list can include extra files. The guide and the two identical company pages explain the limits. No change to the
  saved-project format or the separate queue privacy task.
- Linux, bpy 5.2.3. All 16 new tests passed. Coverage includes shots, shared copies, enabled and disabled finishing, time tests,
  pieces, logos and fonts, brand kits, sky and light photos, picture cards and music, textures, tiles, sequences, packed files,
  screen video, G-code and tool tables, liquid and saved sea bakes, changed files, dialog answers and cancellation. The panel, form,
  client view and undo checks passed.
- The server suite passed 237 of 238 together, including 100 random faults and 100 interrupted films. Under load the older run
  finished before the second PC took over. The unchanged test passed alone. The real app suite passed 13 of 14 together, including
  pixel comparisons, video, sound and the renamed project resuming at its missing frame. The unreadable-first-frame test exceeded
  120 seconds. It and the three comparison tests passed on a fresh six-frame run with the wait extended to 360 seconds locally. No
  repository timeout or assertion changed.
- Local precheck passed offline against main. The guide built. All 35 guide and network-table checks passed across runs, using a
  writable cache for MiniSearch and loading the generated HTML into Chromium in memory because the default browser profile could not
  be created.
- One full run requested at `5c19b721e`. See
  [branch runs](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1013f-server-files). This
  workspace allows Git over HTTPS and blocks the GitHub API. The lead still needs to check that verdict, including the updated
  real-window test and Windows. No desktop Blender 5.2.3, Windows or GPU check here. Pushed only to this branch. No task-list push
  or queue entry.

#### 1013f follow-up · Late evening, 30 Dec

- Reproduced [run 52808632238](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52808632238) locally.
  The independent Client view test counted 206 allowed operators and required fewer than 206.
- The only addition from 1013f is `fresing.server_files`. Client view already allows Start queue and Render again.
  `queue.own_only` limits the start to this project's jobs. The dialog answers a pending request for those files.
  It cannot add files or edit the model. Blocking the dialog would prevent the user from confirming the render.
- Raised the test limit to fewer than 207 with the reason beside it. The exact allow-list and application code are unchanged.
  All 28 targeted tests passed locally, including the lock, project isolation, frozen lists and all 16 server-file tests.
  Requested one replacement full run with this fix. The GitHub API is unavailable here. The lead checks the verdict and queues it.

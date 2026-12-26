# 0417 – Study: the next Blender version (findings + a trial run on the web machine)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0417-study-next-blender` (never merged; every push
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort Medium
**Area:** none on `main`. Trial changes only on your branch.

## Goal

The app ships its own Blender **5.2.3** (`blender_manifest.toml`: min 5.2.0, max 5.3.0; the installer, CI and the PC
check all pin it). Find out what the newer Blender versions (released, and those in beta / alpha now – check
blender.org's release notes and the developer docs for the current state, don't trust memory) change for **this** app,
what breaks, what we would gain, and **when moving is worth it** – before the baseline, after it, or with the next LTS.

## What to find out

1. **Which versions exist** today (release, LTS, beta, alpha) with their dates and support windows; which one is the
   next LTS and when.
2. **Python API changes** that touch our code: grep `fresing_render/` and `tools/` for every API the release notes mark
   removed, renamed or changed (operators, `bpy.types` members, `gpu` / `bgl` drawing, node and material API (Principled
   BSDF inputs), EEVEE / Cycles settings, `bpy.app.handlers`, extensions / manifest rules, `io_scene_*` / STEP-related
   bits, `wm.redraw_timer`). One row each: file:line, what changes, size of the fix.
3. **Trial run** (if your machine can download Blender from blender.org – if not, say so and do the reading only): run
   the pytest groups and the real-app checks we can run headless (`python3 -I tools/ci_precheck.py` and CLAUDE.md section
   5's local commands) under the newest release and the newest beta. Count passes / fails; group the fails by cause.
   Never push a change of the pinned version to `main`.
4. **Gains** for this app: render speed / look (EEVEE, Cycles, OptiX), Principled / OpenPBR changes (the owner asked
   28 Nov – dispersion in 5.3), viewport speed for big models (feeds 0415), STEP / USD / MaterialX import-export,
   Windows-only fixes. Measure render time on a demo shot where you can.
5. **Projects saved by 5.2.3:** do they open in the new version, and a project saved by the new version in 5.2.3? (ties
   in with the baseline – CLAUDE.md section 6).

## Report

An **"In short (for the owner)"** list: the advice on when to move and why. A version table; an API-change table with
fix sizes; the trial-run result; gains measured or quoted with the source; a proposed **move task** (or tasks) with model ·
effort and its place relative to the baseline. Sources listed with links.

## Done when

- [ ] Version table, API-change table with file:line rows, trial run (or the reason it could not run)
- [ ] Advice + proposed move task(s); report filled in, pushed with `[skip ci]`; TASKS.md row "done – findings"

**Running beside it (29 Nov 23:2x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) – holds the version claim (0.2.295) ·
**0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`,
`surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`)
– done, waits for the claim · **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – done, waits for the claim · **0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done,
waits for the claim · **0399** small follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`, `tools/make_test_mill.py`
+ the test-mill STEPs, `tools/machine_parts.py`) · **0359** assets P6 (`assets.py`, `ops_assets.py`, `ui_assets.py`,
`assets_looks.py`) · **0408** cable-lay sea side (`core/catenary.py`, `paths_sea.py`, `paths.py`, `core/paths.py`,
`core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`, `paths.py` drum entry) · **0410** picker names
(`ui_material_picker.py`) · **0411** hunt 10 (no code; branch `claude/charming-darwin-uzpcg4`) · **0412** Lifting L7 (new
`lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a** old-project
cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`;
`handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house re-pin (`tests/data/house/`, the example house,
the tour's house stop) · waiting: **0397 → 0401** Sea S0 / S1 (`surroundings.py`, `core/sea.py`) after 0381a, **0358**
assets P4 (`installer/`, `tools/build_release.py`, `tools/release_tools.py`) after 0400. **Monday 30 Nov: 0340** (import +
looks: `importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup), then 0342 → 0341 → 0345.
Research beside each other (no code on `main`): **0414** open-points re-check · **0415** Stress view speed · **0416**
baseline readiness · **0417** next Blender version.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 29–30 Nov 2026. Branch `claude/optimistic-allen-b994qf` (the session's
branch; trial commits only, never merged, every push `[skip ci]`). Base: `main` at e751406 (app 0.2.294).

### In short (for the owner)

- **Stay on Blender 5.2 LTS for now.** 5.2 is supported until July 2028; 5.3 (out 10 Nov 2026) is a normal release
  that is replaced by 5.4 in about May 2027. Moving to 5.3 now means moving again twice in a year (5.4, then the next
  LTS 5.5, planned for late 2027).
- **5.3 would be an easy move.** Under 5.3.0, 11,578 of 11,720 Python tests passed at once, and the app's own PC check
  passed in full (171 Full lines and 19 Heavy lines OK, 0 failed). The test tour's automatic run passed too (133 stops
  OK, 0 failed). With **9 small line changes** (6 for a moved shader socket, 3 for version numbers) every failing Python
  test passed.
- **One real fault to fix whatever we decide:** 5.3 puts a new first input on the "Vector Transform" shader node. Six
  places in our looks pick that input by its number, so in 5.3 the weather and marine looks stop with an error, and
  brushed metal, the finishes and tool marks quietly lose their pattern. The fix (pick it by name) works in 5.2 and 5.3
  alike – worth doing now.
- **Projects move both ways.** All 8 test projects saved in 5.2.3 open in 5.3.0 with every stored choice the same and
  the picture within 0.03 %; projects saved in 5.3.0 open in 5.2.3 the same way (Blender shows "written by a newer
  Blender"). A Blender move does not endanger the baseline.
- **What you would gain with 5.3:** processor renders about 4 % faster (measured, demo shots); dispersion on glass and
  transparent parts in Cycles (new Principled inputs); NVIDIA's DLSS 4.5 noise filter in the live view on RTX cards
  (quoted, driver 620 or newer; your RTX 3090 qualifies); Vulkan as the standard drawing system on Windows (a risk as
  much as a gain – only your PC can tell). Nothing big for this app.
- **What to watch:** in 5.3 our automatic UI tests lose the first simulated click; with one throw-away click they pass
  again. Whether real mouse use changed (the usage tracker's "you are there" signal) only your PC can show.
- **Advice:** do the small readiness task (R1 below) now; move with the next LTS (5.5) after the baseline, as one task
  (M1) with a trial like this one on its beta. If you want 5.2.5's bug fixes earlier, that needs a new installer on every
  PC – only worth it together with another installer change.

### 1. Versions (29 Nov 2026)

| Version | Released | Kind | Source |
| --- | --- | --- | --- |
| 5.2.0 | 14 Jul 2026 | LTS, bug fixes until **July 2028** | download.blender.org (dates), blender.org/releases/5-2 (support, quoted) |
| 5.2.3 (ours) | 22 Oct 2026 | LTS fix | download.blender.org |
| 5.2.4 | 10 Nov 2026 | LTS fix | download.blender.org, PyPI `bpy 5.2.4` |
| **5.2.5** | **24 Nov 2026** | LTS fix (newest of our line; fix list not reachable from here) | download.blender.org, PyPI `bpy 5.2.5` |
| **5.3.0** | **10 Nov 2026** | normal release, Python 3.13 (measured) | download.blender.org, PyPI `bpy 5.3.0` |
| 5.4 | alpha since ~30 Sep 2026; beta ~3 Feb 2027, release ~11 May 2027 | normal ("new libraries") | devtalk "Evolutions to Blender release cycle" (a proposal) |
| **5.5** | alpha ~Feb 2027, release ~Nov 2027 | **next LTS** | same thread (proposal, dates not final) |
| 6.0 / 6.1 / 6.2 LTS | 2028; 6.2 LTS end of 2028 | – | same thread, Phoronix |

5.4's alpha could not be tried: builder.blender.org (the daily builds) is blocked from this machine; only released
versions on download.blender.org were reachable. developer.blender.org (release notes) and blender.org were blocked too,
so the schedule and the "gains" items marked *quoted* come from search summaries of those pages and news articles
(list at the end); the API facts below were read directly.

### 2. Python API changes 5.2.3 → 5.3.0 that touch this app

How found: every `bpy.types` class (properties, functions, enum items), every operator and its arguments, the `gpu`,
`bmesh`, `mathutils`, `bpy.app`, `bpy.utils`, `blf` module members and every shader / geometry node's sockets were dumped
from `bpy 5.2.3` and `bpy 5.3.0` and compared; the result agrees with the official change log
(docs.blender.org/api/5.3/change_log.html): 23 members removed (theme colours, sculpt, Outliner sort, NodesModifier
panels …), **no operator removed**, 13 operators lost an argument (glTF WebP options, sequencer strip-add options), 4
function signatures changed. Then grepped `fresing_render/`, `tools/`, `tests/`. None of the removed members is used.

| Where | What changes in 5.3 | Effect | Fix size |
| --- | --- | --- | --- |
| `blender/weather_look.py:174`, `blender/marine_looks.py:225` | Vector Transform node: new input `LightIndex` (int) **before** `Vector` – `inputs[0]` is now the wrong socket | error "NodeSocketInt … not tuple": weather, marine growth / streaks, blade erosion, rust, house seasons, the demo build stop | 2 lines (`inputs["Vector"]`) |
| `blender/materials.py:209`, `blender/finishes.py:288`, `blender/marine_looks.py:356`, `blender/toolmarks.py:109` | same socket, but a *link* into it | no error – the look quietly changes (brushed highlight no longer across the marks, finishes "invalid link", tool marks gone in a render) | 4 lines |
| (test) a guard | – | a test that refuses `.inputs[<number>]` on node types whose sockets moved (Vector Transform; Principled BSDF and Glass moved inputs from no. 20 / no. 2 on – not used by number today) | small |
| `fresing_render/blender_manifest.toml:15` | `blender_version_max = "5.3.0"` (exclusive) | the extension does not switch on in 5.3; the update check says "needs installer" | 1 line + `docs/UPDATES.md` |
| 86 property groups (FRJoint, FRPose, FRAnimation, FRCable, FRSpool, FRWeld …; list from `bl_rna`) | the built-in `PropertyGroup.name` is **read-only** in 5.3 (assigning from Python still works, measured) | the ~27 rename fields in the side-panel lists (`row.prop(item, "name", …)` in `ui.py:589/633/655`, `ui_motion.py:76/434/586/704/759/1018/1252`, `ui_flex.py:58`, `ui_paths.py:186/195`, `ui_waycover.py:18/28`, `ui_tracks.py:36`, `ui_spool.py:31`, `ui_lead_motions.py:113/162`, `ui_welds.py:21`, `ui_section.py:16`, `ui_decals.py:157`, `ui_gcode.py:573`, `ui_fade.py:113`, `setup_crane.py:886/1209`, `ui_lifting_make.py:181`) are expected to be greyed out – not confirmed by a click here | small–medium: `name: StringProperty()` on the groups that are renamed (keeps the stored value) + a test |
| `blender/panels.py:459` `C_OFF`, `:495` guard `(5, 2)` | Blender's internal panel-type layout read from memory (hides the Item tab) | off in 5.3 (the guard); with the guard widened on the trial branch the side-panel test passed 39/39 – the offsets still match in 5.3.0, but a move must check them again | 1 line + check |
| `blender/ui_left.py` `sizex_address` | stored region width found in memory by scanning | **works in 5.3.0** (left panel test 55/55) | none |
| `blender/quiet.py:161 …` (copies of Blender's `VIEW3D_HT_header`, `TOPBAR_MT_file`, splash) | 5.3 changed Blender's own drawings: 3D view header (46 lines), File menu (a new **Project** menu), File > Import / Export labels | our quiet copies show 5.2's layout; nothing breaks (layout test 69/69, menus 34/34) | medium: re-copy from 5.3's `bl_ui` at the move |
| `blender/ops_settings.py:405` `PRESENCE_KEYS` (keymap "Window", MOUSEMOVE / clicks, PASS_THROUGH) | simulated events: a MOUSEMOVE item in the "Window" keymap gets only the first of 7 moves, a LEFTMOUSE item none (5.2.3: all) – in a plain Blender without the app | the usage tracker's "you are there" signal; Settings test 72/74 | check on the owner's PC with a real mouse; then small or none |
| real-app tests (`tools/ui_test_*.py`, ~40 own copies of `click()`) | 5.3 loses the **first simulated click** (shown in a plain Blender: the default cube is selected only by the 2nd click) and some keys right after (Ctrl+Z, Ctrl+N) | most real-app failures; one throw-away click at the start: drums 7/23 → **43/43**, Lead motions 18/30 → 25/28 | medium: one shared "focus click" in the tests' start + the click after a workspace switch |
| `tests/test_updates_blender.py:70`, `tools/assets_check.py:330` | version pins "5.3.0" / "(5, 2)" | tests fail on 5.3 | 1 line each |
| `installer/Install-FresingRender.ps1:49–53`, `tools/requirements-dev.txt:4`, `tools/web_setup.sh:14`, `.github/workflows/assets-check.yml`, ~10 tests with `blender-5.2.3-windows-x64` paths, `tests/test_paths_sea.py:245`, `tests/test_spool_independent.py:1311` | the pinned version | the move itself | small, mechanical |
| ~25 comments "Blender 5.2.3 crashes / writes 0 …" (`joints.py:1077`, `idprops.py`, `editors.py`, `quiet.py`, CLAUDE.md section 8) | the workarounds | the small-driver-value bug is **still in 5.3.0** (measured: 5e-5 and 2e-5 read back as 0, 5e-4 right) – keep `joints.BIAS`; the others were not re-checked | the move task re-checks each |
| projects' `fr_cache` (absolute cache path, contains the Blender folder name) | the installer moves the `portable` folder to the new Blender folder | first model update after a move reads the whole STEP again (no data lost) | none |

Not affected (checked): `bpy.app.handlers`, `wm.redraw_timer`, `gpu` built-in shaders and module members, Principled
BSDF input *names* (two inputs added, none renamed), EEVEE / Cycles settings we set, `constraints.new` (a `name`
argument added), `template_recent_files(rows=5)` (keyword call still fine), glTF export arguments we pass
(`ops_export_mesh.py:379`, `importer/convert_blender.py` filters by what exists), the extension manifest format.

### 3. Trial run (this machine: Claude Code web session, 4 cores, 15 GB, no graphics card, Linux)

- **pytest, all 10 CI groups + the demo group, `bpy 5.3.0`** (in its own venv, main's code): **11,578 passed, 105
  failed, 33 errors, 4 skipped of 11,720** (4 groups at a time, 20–42 min per group). Causes: the Vector Transform socket
  (123 of 138, incl. the demo build, the tour sets marine / finishes / weather), version pins (15: update tests,
  assets check), load on the busy machine (2: `test_sea_view_cut` timing, `test_web3d_env_blender` browser fps – both
  pass alone in 5.2.3 and 5.3.0).
- **Re-run of the 28 failing files on the trial branch** (manifest max 5.4.0, the 6 socket lines, the 2 test pins):
  **every test passes** (test tour 144/144, tour clash + demo 83/83, the other 26 files 476 + 308 + the 76 update /
  pack-check tests).
- **Real app, `ci_real_app.py`, all 8 groups, real Blender 5.3.0 under xvfb** (trial branch, 2 groups at a time):
  66 tests, 45 pass in full, **2,001 / 2,124 checks**. **PC check Full 153 + 18 OK, 0 failed; Heavy (scaled down) 19 OK;
  test tour automatic run 67 + 66 stops OK** – everything the app does by itself works. The failures are simulated
  clicks and keys (above), plus the in-app update test's "another Blender is still open" (my two groups ran side by
  side – not a 5.3 issue). Two quiet-window rows ("redo panel back", "tool header row back" after Full access) are
  probably the same click effect – to re-check at the move. In 5.3 Blender first tries Vulkan, then falls back to
  OpenGL here ("Unable to initialize a Vulkan 1.1 instance").
- **Control in 5.2.3 on the same machine:** drums 43/43 and Set-up window 48/48 (both failed in 5.3 before the
  throw-away click).
- **Projects** (`tools/make_compat_project.py`, the 8 sets): made in 5.2.3 → opened in 5.3.0: 0 choices differ,
  pictures 0.0001–0.03 % apart; made in 5.3.0 → opened in 5.2.3: the same (warning "File written by newer Blender
  binary (503.31)"). The projects made by each version differ only in paths and two stat texts; 5.3's files are 1–3 %
  smaller.
- **Render time** (demo "Vessel in a wind park" made in 5.2.3, Cycles on the processor, 4 threads, 960 × 540, 32
  samples, no denoiser, the same file in both): Overview 49.7 / 49.6 s → **47.4 / 48.0 s**; Deck crane 52.6 / 53.9 s →
  **51.3 / 51.3 s** – about **4 % faster** in 5.3.0, the pictures 0.07–0.10 % apart (RMSE). Graphics-card renders
  (OptiX on the RTX 3090) only on the owner's PC.
- **Not run:** 5.4 alpha (download blocked), Windows, EEVEE on a graphics card, GPU renders.

### 4. Gains for this app

| What | 5.3 | Source |
| --- | --- | --- |
| Cycles on the processor | ~4 % faster on the demo shots | measured here |
| Principled BSDF: dispersion | new inputs `Transmission Dispersion Scale`, `Transmission Dispersion Abbe Number`; Glass BSDF gets `Anisotropy`, `Rotation`, `Tangent` | measured (socket dump); 80.lv, digitalproduction (quoted) |
| Viewport noise filter | NVIDIA DLSS 4.5 Ray Reconstruction for Cycles, RTX 20 and newer, driver 620+ (one source: viewport only) | Phoronix, braindetox, gaming-st (quoted) |
| Drawing system | Vulkan is the default on Windows and Linux for new settings (falls back to OpenGL); Workbench ray-traced shadows on Vulkan | release notes 5.3 EEVEE page, ubuntuhandbook (quoted) |
| EEVEE | "Material Lighting" nodes, panoramic cameras | 80.lv (quoted) |
| Import / export | glTF: faster material export, extras as custom properties; USD: normals and subdivision; nothing for STEP / MaterialX | release notes 5.3 pipeline page (quoted) |
| Gaussian splats, Construct Curves node, Blender projects (`.blender_project`) | new; not used by us | digitalproduction, change log (read) |
| Viewport speed for many objects (task 0415), Windows-only fixes | nothing found in the notes | – |

### 5. Proposed tasks

- **R1 – Blender 5.3 readiness, on 5.2.3** (Code / Motion-Looks lane, before or after the baseline – it changes no saved
  data). **Opus · effort Medium.** The 6 Vector Transform sockets by name + a test against socket numbers on nodes whose
  inputs moved; own `name` property on the property groups whose names the user edits (+ a test that they are not
  read-only in 5.3's `bpy`); one shared "focus click" helper for the real-app tests and the click after a workspace
  switch; the two test-side version pins made version-neutral. Proof: the trial's pytest run under `bpy 5.3.0`
  (a second venv, as here) on the touched files. ~1 session. Everything still runs on 5.2.3.
- **M1 – Move to the next LTS (5.5, ~Nov 2027; or 5.4 if the owner wants dispersion / DLSS earlier)** – **after the
  baseline**, one task, **Opus · effort High**, its own lane (it touches installer, CI, tests, manifest at once). Steps:
  a trial like this one on the new version's beta (pytest + real app + compat projects both ways); the pins (installer
  version + SHA, `requirements-dev.txt`, `web_setup.sh`, manifest range, assets check, tests' paths); `panels.py`
  offsets checked; `quiet.py`'s copies of Blender's header / menus re-copied; every "5.2.3" workaround re-checked
  (keep / drop); `docs/UPDATES.md` "Blender version changes"; on the owner's PC: Vulkan vs OpenGL (our draw handlers:
  highlight, clash overlay, measure, hover), the usage tracker's mouse signal, OptiX render times before / after, the PC
  check; every PC runs the new installer the same week (files saved by the new Blender open in the old one only with a
  warning).
- Optional **P1 – 5.2.5** (same LTS line, bug fixes since 5.2.3): only the pins + one full CI run + an installer on every
  PC; worth it only together with another installer change (e.g. 0358). **Sonnet · effort Medium.** Not tried here.

### Sources

- https://download.blender.org/release/Blender5.2/ and /Blender5.3/ – versions, dates, SHA-256 (read)
- https://pypi.org/project/bpy/ – `bpy` 5.2.4, 5.2.5, 5.3.0 (read)
- https://docs.blender.org/api/5.3/change_log.html – Python API 5.2 → 5.3 (read)
- the two Blenders' own `scripts/startup/bl_ui` (read and compared)
- quoted from search summaries (pages not reachable from here): https://www.blender.org/releases/5-2/ ,
  https://devtalk.blender.org/t/evolutions-to-blender-release-cycle/44253 , https://phoronix.com/news/Blender-5.3-Released ,
  https://developer.blender.org/docs/release_notes/5.3/eevee/ , https://developer.blender.org/docs/release_notes/5.3/python_api/ ,
  https://developer.blender.org/docs/release_notes/5.3/pipeline_io/ ,
  https://ubuntuhandbook.org/index.php/2026/11/blender-5-3-released-default-to-vulkan-in-linux-windows/ ,
  https://80.lv/articles/understanding-native-dispersion-in-blender-5-3 , https://80.lv/articles/blender-5-3-has-finally-arrived ,
  https://digitalproduction.com/2026/11/11/blender-5-3-splat-happens-and-everything-else-gets-better/ ,
  https://braindetox.kr/en/posts/blender_5_3_gaussian_splat.html , https://endoflife.date/blender

**What changed:** nothing on `main` but this report and the TASKS.md row. Trial commits on
`claude/optimistic-allen-b994qf`: manifest max 5.4.0 + `panels.py` guard (5.2, 5.3); the 6 Vector Transform lines; the
two test-side pins; a throw-away click in `ui_test_spool.py` and `ui_test_lead_motions.py`. Never to be merged as they
are (R1 does it properly).

**Tested and measured:** above (section 3). Runs: no GitHub run (every push `[skip ci]`). One research subagent (web
search for versions, schedule and gains – it could not open the official pages, so its items are marked *quoted*); the
API, the trial and the measurements were done in this session.

**Open points / follow-up tasks:** R1, M1, optional P1 (section 5). Not checked: 5.4 alpha; whether the 5.3 rename fields
are really greyed (expected from the read-only flag); real mouse input in 5.3 on Windows; Vulkan on the owner's PC.
The branch `claude/optimistic-allen-b994qf` can be deleted once the lead has read this.

**Owner's check:** none needed now. (At M1: the steps above on your PC.)

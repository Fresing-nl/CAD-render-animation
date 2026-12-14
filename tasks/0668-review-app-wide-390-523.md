# 0668 – Independent review: the app-wide merges 0.2.390 – 0.2.523 (units, guide, colours, click pick, screens, settings, assets) (findings only)

**Who:** worker · **Status:** done – findings (14 Dec) · **Branch:** `task/0668-review-app-wide-390-523`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0668-review-app-wide-390-523.md`, `tasks/0668/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Do it the way **0551** did (read `tasks/0551-review-378-389.md` "Do", "How" and its report's grouping): per merge
read its task file's report and its diff (`git log --merges` / the version commits in `CHANGELOG.md`), then hunt for:
wrong results, the big-model rule broken (an action touching all parts – CLAUDE.md, owner 1 Dec), old projects (open
a project saved before the merge – CLAUDE.md section 6), Client view leaks, undo (Ctrl+Z after each new operator – the
0565 crash), errors in words / tooltips / guide, missing PC-check / tour / function-list entries, saved fields not in
`fields.json`, Windows-only paths. **Prove each finding** with a pytest, a real-app script or a minimal repro on the web
machine; unproven ones are listed as "suspected". Independent helper agents (CLAUDE.md "Subagents"), at most 3 at once,
one area each. Group the findings into **fix rows by file set** (the 0551 lesson: one row per file set, each naming what
it waits for), and check first whether a later merge already fixed a finding.

**This review's merges:** every version 0.2.390 – 0.2.523 not in 0666's or 0667's lanes (units, guide, colours, modes,
click pick, view navigation, Settings, screens, asset libraries, keys, Client view, Wave 0 / CI tools 0583–0585, 0659) –
list them first. Extra checks: every text shown in imperial units at 125 % and 150 % UI scale; Light mode on every
window; the guide's search finds each function entry; a new setting survives a restart.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0668/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0668/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

Done 14 Dec 2026 on Claude Code on the web (4-core web machine). 67 merges of 0.2.390 – 0.2.523 reviewed (the other 67 are
0666's and 0667's lanes): the list is `tasks/0668/merges.md`. Six helper agents (at most 3 at once, one area each, none
wrote the code) and the worker's own checks; each area's findings, scripts and outputs are in `tasks/0668/<area>/`
(`FINDINGS.md` there). The worker re-ran the worst proof of every helper itself. The weekly usage limit stopped two
helpers for ~8 h; they were resumed and finished. No app code changed, no run, no version.

### In short (worst first)
1. **The PC can shut down with unsaved work and before the night queue.** "Shut down when done" (0567): Blender does not
   answer Windows' "may I close?", so an open Fresing window with unsaved changes is closed without a question (the
   words promise the opposite – from Blender's source, not run on Windows); and one daytime render or Time test ends in
   a shut-down even while night jobs wait, and after a failed job (proven).
2. **Ctrl+Z while placing a crane crashes the app** (Lifting > Place…, proven in the real app) – the 0565 pattern; 11
   more modals of 0565's list are unchanged.
3. **A shared backup folder mixes everyone's never-saved backups**: a colleague's work is offered to me and my clean-up
   deletes theirs (0525, proven).
4. **A download that ends after another project is opened is later put into the wrong project** (Poly Haven /
   ambientCG, proven); one draw of the Assets window asks every thumbnail of a source (800), not "only the tiles shown".
5. **Wrong numbers in imperial**: "5 ton" in Make a crane stores 4.536 t; a plan sheet prints a 1.2 × 2.4 m mat as
   "1.2 × 7.9 ft"; the crane dialog's feet values move a little at every edit (proven).
6. **One wheel tick over a far part hides the near parts** (zoom at the mouse sets the near clip to ~10 m, proven); the
   Search's "Go there" saves the project or starts Update now for some explanation rows (proven).
7. Fresing Light: the Lifting gear window's strip (1.46:1) and every node editor's header (1.81:1) are unreadable.
8. Smaller: part names become Excel formulas in the parts list; a missing video renders pink on a client's PC; What's
   new shows 13 entries as 36 lines (titles written as paragraphs). Held: every new setting survives a restart, 0585c
   changed nothing in the Client view, 0551a / c / e's fixes hold, the guide's search finds 347 of 348 functions.

### The findings, per area
Severity as in 0551: **W** wrong result · **C** crash · **S** slow · **L** Client view · **U** undo · **K** words /
cosmetic · **M** missing tour / PC-check / function entry · **T** a test that tests nothing · **X** Windows only, not run.
Details, proofs and line numbers: the area's `FINDINGS.md`.

| Area | Merges | Proven faults (worst) | Counts |
| --- | --- | --- | --- |
| A units | 0536b–k | "5 ton" = 4.536 t; plan mats "1.2 × 7.9 ft"; crane dialog ft + in list gets "3 3/8″", every edit moves values up to 15 mm; tf preset turns rope pull into lb; "0.0 mph" | W 7, C 1 latent, U 1 suspected, K 6, M 1 |
| B guide (worker) | 0537a–d | "Vessel at work step" found 5th; titles of 100–513 characters fill What's new | K 2 |
| B + C guide, search, colours | 0537a–d, 0476a–c, 0481a, 0549a–b | gear strip 1.46:1 and node headers 1.81:1 in Light; Go there saves / renders / updates; 5 Scene's guide contents one row from failing its test | W 3, C 1 light, S 2, K 5 |
| D click pick, view | 0526, 0556, 0560, 0561, 0553a/b/d, 0564, 0658 | near clip to 9.9 m after one wheel tick; first click after a change picks the other of two flush parts; ~140 ms a wheel tick while playing at 30k parts | W 2, S 2, M 1, U/K 1, T 1 |
| E settings, Client view, undo | 0557, 0565, 0569, 0563, 0520, 0585c, 0525, 0647, 0662 | Ctrl+Z while placing a crane = crash; shared backups mixed and deleted; Settings > Backups writes to the share at every redraw; Unlock… forgets the workspace after a first save | C 1 + 11 suspected, W 3, S/X 1, K 1 |
| F + G screens, assets | 0579a/b1/b/c/e, 0364, 0508–0511 | download finished in the wrong project; missing video pink; second scene's fps keyed wrong; 800 thumbnails per draw; Blendkit licence read 1.4 s per file at 25k; Shape's lookup 23 ms per mouse move at 25k | W 4, S 4, C 1 suspected, M 1, K 2 |
| H outputs, queue, projects | 0524, 0512, 0516, 0551a/c/e, 0568, 0567, 0575, 0517, 0534 | shut-down closes unsaved work (source); one-job runs and failed jobs shut down; paste duplicates every look; Ctrl+C writes 72 MB / 1.2 s at 25k; every save +0.1 / 0.5 s at 25k / 100k; CSV formula injection; grey stand-in saved black; Brochure takes the Build off | W 9, S 2, M 1, K 2, L 1 suspected |
| I Wave 0 / CI / PC check (worker) | 0583b/d, 0585d1–3, 0585e, 0659a–c | two pairs of PC-check lines share an `order=` | T 1 |

Extra checks of the brief: **imperial at 125 % / 150 %** – no unit label cut in sections 4 and 5 (section 8 and the crane
dialog not looked at); **Light mode on every window** – all readable except the gear window's strip and node-editor
headers (update window, lead-motion strip, What's new not looked at); **the guide's search** – 347 / 348 functions in the
top 3; **a new setting survives a restart** – yes for all (units, company presets, text size, zoom switches, backup folder
and minutes, online access, the Blender switch, the Look), measured with real restarts.

### Choices for the owner
1. **"Shut down when the queue is done"** can close the app with unsaved work. ★ **Hide "Shut down" (keep Sleep) until
   the fix is in** – a lost day's work costs more than a PC left on.
2. **Never-saved projects' backups with a team backup folder.** ★ **Keep them on each PC (Documents), only saved projects
   go to the share** – a colleague never sees or deletes them.
3. **Parts list (CSV) in the Client view** – a customer at your PC can save the full list with masses. ★ **Refuse it in
   the Client view** – the Client view is for looking; you can still send the list yourself.
4. **The Assets window's pictures.** ★ **Show them a page at a time (about 60) and fetch only those** – keeps the promise
   in COMPANY-USE to ambientCG's one-person server, and the window opens faster.

### For the lead
Proposed fix rows, one per file set (numbers left blank). Running tasks checked 14 Dec ~09:xx (TASKS.md): **0670** (crash
hunt – Ctrl+Z after every operator) overlaps row 2: give its findings and these to one fix task. **P0585f** (Settings
sections prep) will touch `prefs.py` (row 6). **0585g** holds `props.py` / `ops_motion.py` (row 5's twin tooltips sit in
`props.py`; `lead_play` of row 2 in `ops_lead_motions.py`, not 0585g's). **P0579d** (Screens S4 prep) is in row 4's
files. 0667's fix rows may also touch `core/lifting*.py` / `ui_lifting_make.py` (row 5's lifting texts) – merge them.

| Fix | Files owned | Findings | Waits for | Model · effort |
| --- | --- | --- | --- | --- |
| 1 **Queue end safety** (first) | `queue_runner.py`, `core/render_pace.py`, `blender/render_pace.py`, `blender/queue.py` (dirty flag + `only=` runs), `docs/guide/120-queue.md`, its tests | H 1–5 | the owner's choice 1 | Opus · High (Windows) |
| 2 **Undo in modals** | `ops_lifting.py` (`_Placer`), then `ops_camera_path`, `ops_cylinders`, `ops_decals`, `ops_doublearm`, `ops_gcode`, `ops_lead_motions`, `ops_lifting_rig`, `ops_people`, `ops_route` | E 1, 2 | 0670's findings (one task) | Opus · High |
| 3 **Asset downloads and the grid** | `blender/libraries.py`, `ui_asset_picker.py`, `lib_polyhaven.py`, `lib_ambientcg.py`, `lib_blendkit.py`, `docs/COMPANY-USE.md` + `licenses/` copy, `tests/test_client_view_frozen.py` | FG 1, 7, 9, 11 | choice 4 | Opus · Medium |
| 4 **Screens** | `blender/screens.py`, `ops_screen_video.py`, `ops_screen_shape.py`, `ops_screens.py` | FG 2–6 | 0579d (after its prep's build) | Opus · Medium |
| 5 **Units round 2** | `core/units.py`, `core/units_text.py`, `blender/ui_lifting_make.py`, `lifting_model/params.py`, `blender/lifting_plan.py`, the hint texts with `ut.old`, `blender/units_choice.py`; the twin tooltips in `props.py` after 0585g | A 1–14 | 0667's lifting fix rows (same files) | Opus · Medium |
| 6 **Team backups** | `core/backups.py`, `blender/backups.py`, `blender/prefs.py` (Backups box), `core/settings_file.py` | E 3–6 | choice 2; P0585f's build if it moves the Backups page | Opus · Medium |
| 7 **View at the mouse + hover ties** | `blender/view_nav.py`, `core/view_nav.py`, `blender/hover.py`, `tests/test_hover_ray_ties.py` | D 1–3 | none | Opus · Medium |
| 8 **Copy / paste / bring** | `blender/clip_file.py`, `blender/copy.py`, `blender/models_listing.py`, `tests/test_paste_across.py`, `tests/test_from_project.py` | H 6, 7, 9 | none | Opus · Medium |
| 9 **Light mode** | `blender/gear_nodes.py`, `tools/colour_inventory.py`, `tools/make_modes_table.py` → `core/modes_themes.py` / `core/modes.py`, Learn's text (`ops_learning.py`) | BC 1–4 | none | Sonnet · Medium |
| 10 **Search window** | `blender/search_window.py`, `blender/usage.py` (Go there of a menu function), `core/guide_search.py`, `docs/SEARCH-WORDS.md` | BC 5–8, B 1 | none | Sonnet · Medium |
| 11 **Small fixes** | `core/csv_out.py`, `core/parts_list.py` (H 13, 14); `blender/travel_check.py` (H 10); `blender/sales.py` + its guide page (H 12); `blender/workspaces.py` `_came_key` (E 7); `blender/pick.py`, `pick_header.py` (D 4, 5); `blender/part_show.py` (BC 10, 11); `blender/web3d_env.py` (FG 8) | as listed | choice 3 for H 15 (`lock` / the operator's `fr_client_view`) | Sonnet · Medium |
| 12 **Missing entries + numbering** | `blender/tour_sets/` (stops for ambientCG, Blendkit, the travel check), `core/functions/` (`close_ask` entry, `help.units_org` links, short titles ≤ ~60 characters), `docs/guide/100-scene/` contents (BC 9), `tools/ci_precheck.py` (unique `order=`; a title length limit) | FG 10, H 11, D 6, A 14, B 2, BC 9, I 1 | after rows 3 and 11 (their stops) | Sonnet · Medium |

**Runs:** none – findings only, every push `[skip ci]` (`tasks/` only). **Not covered:** the private kit; Windows
behaviour (shut-down, update window, share time-outs) only from reading; section 8 and the crane dialog at 125 / 150 %;
the update window, the lead-motion strip and What's new in Light; the rest of 0565's 11 modals one by one.

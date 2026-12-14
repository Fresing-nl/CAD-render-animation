# 0671 – Baseline readiness round 2: what still has to happen before the baseline day (findings only)

**Who:** worker · **Status:** done – findings (14 Dec) · **Branch:** `task/0671-baseline-readiness-round-2`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0671-baseline-readiness-round-2.md`, `tasks/0671/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner said "wait a bit longer" (6 Dec) with the baseline day (the first version with full backward compatibility,
CLAUDE.md section 6; the progress note "Old projects – the baseline"). Since then ~130 versions merged. Redo **0416**
(`tasks/0416-baseline-readiness.md`) on the newest tag:
1. Every field a project stores (`tests/data/compat/fields.json`, `core/compat_fields.py`) vs the code today: fields
   not recorded, `guess:` kinds left, enums without explicit numbers, defaults that changed, fields that store derived /
   big data (bakes, meshes, caches – CLAUDE.md "keep saved data small"), names we'd regret (unclear, vendor names,
   a typo), the per-user stores (JSON files) that should never be in a project.
2. The open rows (TASKS.md) that would change saved data – which must land before the baseline, which may come after
   (only adding), and which would break old projects. The "must before" list of 0416 (b): all still met?
3. The baseline day itself (0416 (d)): write it as a step list a worker can run in one session (FORMAT, BASELINE_FORMAT,
   the compat folder, CLAUDE.md, README, the owner's two projects remade – 0351) and **dry-run it on a branch** (never
   merged) to find what breaks.
4. Choices for the owner: a proposed baseline window ("after X and Y merge"), with what it costs to wait.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0671/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0671/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 14 Dec 2026 (one session, findings only). Read at `main` = 0.2.523. Dry run of
the baseline day on the branch `claude/cad-render-task-0671-7uc12z` (commit 519e4e61b – two code lines, **never
merge**). Measurements, lists and scripts: `tasks/0671/` (`RESULTS.md` = all numbers; `BASELINE-DAY.md` = the step list).

### In short (for the owner)

- **Nearly ready.** Every "must before the baseline" task of round 1 (0416) is done; only two old-project cleanups
  that round 1 let trail (0350d, 0350e) were never briefed. The safety net works:
  every setting a project stores is on a checked list (1,832 settings, 713 project keys), and in 14 days no task broke
  it. What is left is **three small tasks** (about a day of work, they can run side by side) and then **one baseline
  day** (one session).
- **I tried the baseline day on a copy** (never merged): the test projects were made in 1 minute, the checks passed,
  only one test needed a one-line change. So the day itself is low-risk.
- **What waiting costs:** about 2–3 changes a week would have needed an upgrade step if the baseline had been on
  30 Nov (removed or renamed settings, one changed default). After the baseline each such change costs a small extra
  piece of work and ~9 MB in the repository. Most new work only adds settings and costs nothing.
- **Two things I found:** (1) a project from before the baseline opens without a word and, once saved, looks like a
  proper baseline project – a one-line notice on opening fixes that; (2) the kept test projects do not yet contain some
  of your hand work (painted faces, keys changed by hand, a hose's route, a workshop's crane), so a later change there
  would slip through – one small task adds them.
- Measured on the 4-core web machine with the real app code (Blender as a module); nothing on your PC.

### What I checked and how

1. **Saved fields vs `fields.json`** – `tools/compat_fields.py` (reads every property group in Blender + every `fr_`
   string in the code): **OK, no field unlisted, no `guess:` left, no enum number or default changed.**
2. **History** – `fields_history.py` diffs every commit that changed `fields.json` against its parent (94 commits since
   0416a): 381 settings and 153 keys added (free), **5 commits that would have needed a chain step** (4 removed
   choices, 1 changed default; table in `RESULTS.md` 2). No enum renumbered, no item removed.
3. **Enums** – `enum_numbers_bpy.py`: of 214 stored drop-downs, **137 are numbered by place** (126 in `props.py`),
   67 explicit, 10 from functions with fixed numbers. Verdict: **no change needed** – `test_compat_fields.py` already
   fails an insert or reorder; making 137 numbers explicit would cost a full run and add nothing.
4. **Names** – no name must change before the baseline (`RESULTS.md` 4): ten one- and two-letter names (`FRSpool.q`,
   `r1`, `a_*`, `FRCableContact.s` …), two spellings color / colour, a generic stamp `fr_version`. Worth knowing: the
   **Windows login of the last saver** (`FRSceneSettings.saved_by`, task 0333) and **absolute paths of the user's PC**
   go into every project – fine for the format, one line for `docs/COMPANY-USE.md`.
5. **Derived / big data** – unchanged since 0416: the sea surface and cable shapes are the big derived parts
   (0350f, owner's decision 3 of 0416, not asked yet – may come after the baseline because derived data never gets a
   step). Kept projects today: 11.7 MB per format folder (house 3.1 MB with 30 packed textures of the house sample,
   lifting 1.2 MB; README says ~1 MB each, no packed pictures – crane still packs the 2048 × 1024 light picture).
6. **Choices stored as JSON text** (`RESULTS.md` 5) – 26 of them; only the workshop and the terrain carry their own
   format number. **47 of the 64 `fr_` keys marked choice appear in no kept test project** (hand-edited keys, painted
   faces, hose routes, the workshop crane, pack-look marks, copies, lessons): the baseline's kept projects would not
   catch a later change inside them.
7. **Load-time code outside the chain** (`RESULTS.md` 6, a read-only helper agent over all 56 `load_post` handlers;
   four re-read by me): still converting old projects at every open – **Lifting** `lifting.upgrade` (0350d of 0416),
   **Cables** `paths.version_names / version_anchor / version_settle`, `spool.upgrade` (0350e of 0416), and three newer
   ones **not in 0416's list**: `units_choice.plan_once` (before 0536k), `queue.on_load`'s old-row move (before the PC
   queue), `machining._drop_copied_decals` (before 0.2.43). `kinds.band_changed` runs only on a click (not at load).
8. **Pre-baseline projects** (`pre_baseline_open.py`, on the dry-run branch): stamp 1 or no stamp → opens silently,
   the chain does nothing, the first save stamps it 2.

### Round 1's "must before the baseline" – still met?

| 0416 (b) row | today |
|---|---|
| 0340, 0342, 0345, 0360 (stored structure, part identity, pack looks) | done |
| 0341 (one object per sub-assembly, as an added kind) | done |
| 0350a, 0350b, 0350c | done (0.2.310, 0.2.345, 0.2.395) |
| 0350d Lifting, 0350e Cables / drums (allowed to trail) | **not briefed – code still there** (point 7) |
| 0416a the checked list (+ `fr_saved_by` → `fr_app_version`) | done (0.2.298) |
| 0381a, 0358, 0359, 0363, 0287 | done |
| "the new materials in" = 0360 only, or 0365's first set too | owner picked 30 Nov: 0365 after the baseline |

### The open rows and saved data (TASKS.md "Open and running", 14 Dec)

- **Must before:** only the cleanups 0350d / 0350e and the new 0671a below.
- **Running now, no saved change:** 0585g (step kinds registry) keeps every kind's id and number and tests it against
  `fields.json`; 0621f (workshop looks) adds looks only; the studies 0663–0678 write no code.
- **May come after (only add):** 0579d Screen step (a new kind at the end), 0532d/g/h cable-lay, 0620–0626 workshop
  and 0627–0634 outdoor (inside their own JSON with a format number), 0551g `fr_lib` stamps, 0611–0615 multi-crane,
  0648–0651 soft parts, 0655–0657 slings, 0365 first paint set, 0579h, 0639–0644 backgrounds, 0443 next Blender LTS.
  Rule for their briefs: new fields at the end, enums with fixed numbers, never a new meaning of an old field.
- **Would break old projects if briefed carelessly:** none found in the open rows. The five "step" commits of the last
  two weeks all came from small follow-ups (a removed or renamed setting, a changed default) – after the baseline
  those are the ones the lead must catch in briefs.

### Choices for the owner

1. **When is the baseline day?** ★ **Right after the three small tasks below merge** (about one day of work, side by
   side) – the remaining work only adds settings; waiting longer buys little and keeps your first test users (0673)
   and your own two projects (0351) waiting. Other options: after the workshop maker W3–W5 and cable-lay L3 (~1–2 weeks
   more; at the last two weeks' rate that avoids perhaps 3–5 upgrade steps – an expectation), or now (then the three tasks become upgrade steps).
2. **A project made before the baseline:** ★ **open it with one plain line** ("made with a test version – re-import
   the model or Build again if something looks wrong") – without it nobody can tell such a project apart later.
3. **Your two own projects (0351, the vessel and the mill):** ★ **remake them on the baseline version right after the
   day** – they are the only real projects, so they should start at the baseline, not before it.
4. **How often may the project format change after the baseline?** ★ **at most once a week** (several changes in one
   step) – each change keeps a copy of all test projects (~9 MB) in the repository forever; weekly ≈ 0.5 GB a year,
   with every task ≈ several GB.

### For the lead – proposed rows

| # | title | files owned | waits for | model · effort |
|---|---|---|---|---|
| 0350d | **Old-project cleanup round d: Lifting + Units + queue + milling** – `lifting.upgrade` and its `_load_post` call, `units_choice.plan_once` (and the `_before_save` mark if nothing else reads it), `queue.on_load`'s old-row move, `machining._drop_copied_decals`; their old-project tests (`test_lifting_with_rest.py` old case, the 0536k / PC-queue old cases) dropped; an old project still opens without a crash | `blender/lifting.py`, `blender/units_choice.py`, `blender/queue.py`, `blender/machining.py` + their tests | nothing (Lifting lane free; check 0667's findings) | Sonnet · Medium |
| 0350e | **Old-project cleanup round e: Cables and drums** – `paths.version_scene / version_names / version_anchor / version_settle` (also the call at every Build), `spool.upgrade` / `needs_upgrade` (`fr_spool_draw`), `kinds.band_changed`'s 0.2.182–0.2.286 branch; `test_paths_kept.py`, `test_spool_full*.py` old cases | `blender/paths.py`, `blender/spool.py`, `blender/kinds.py` + tests | the Cable-lay lane free (0532d not started) | Opus · Medium (paths.py is big; the Build call matters) |
| 0671a | **Baseline prep: the kept projects cover the hand work + the day's fixes** – a compat set (or additions to `crane` / `cables` / `maker` / `outdoor`) that stores painted faces, keys changed by hand (`fr_anim_edits`), a hose route (`fr_route`), a workshop crane (`fr_wcrane`), a terrain store, a pack look (`fr_asset`, `fr_look_src` with the test pack), a copy; a test that every JSON choice of `RESULTS.md` 5 is non-empty in some kept project (a marker in `fields.json`); `test_from_project.py` `found = core.FORMAT`; the pre-baseline line in `blender/compat.py` + test (choice 2); the house set's packed textures shrunk or the README's "~1 MB" corrected; the light picture not packed in compat projects (derived) | `tools/make_compat_project.py`, `blender/compat.py`, `core/compat_fields.py`, `tests/test_compat*.py`, `tests/test_from_project.py`, `tests/data/compat/` (README, `fields.json` markers only) | nothing; before the day | Opus · Medium |
| (day) | **The baseline day** – `tasks/0671/BASELINE-DAY.md` steps 1–11 | `core/compat.py`, `tests/data/compat/format_2/`, `CLAUDE.md` 6, CHANGELOG, version | 0350d, 0350e, 0671a | Opus · Medium |

None of the three touches a running task's files (0585g: `props.py` BLOCK_KINDS, `animation.py`, `ui_motion.py`,
`ops_motion.py`; 0621f: workshop looks). 0350e's `paths.py` is the Cable-lay lane's – start it before 0532d.
For CLAUDE.md on the day (`BASELINE-DAY.md` step 8): the format-raise rhythm (choice 4), and "a removed or renamed
choice and a changed default are chain steps" – the kind of change that actually happened in the last two weeks.

**What changed:** `tasks/0671-baseline-readiness-round-2.md` (this report), `tasks/0671/` (scripts, results, the step
list), TASKS.md row. Dry-run branch `claude/cad-render-task-0671-7uc12z` (two lines in `core/compat.py`, one in
`tests/test_from_project.py`; never merge). No picture for the owner (nothing visible changed).

**Tested and measured** (4-core web machine, `main` 0.2.523, Blender 5.2.3 module): `compat_fields.py` OK (28 s);
`make_compat_project.py` 56 s → 11.7 MB (8.9 MB gzip); precheck passes with `format_2/`; 233 tests of 14 files pass
after the one-line fix (1 min 50 s, `-n 4`); a stamp-1 and an unstamped project opened and saved (stamped 2, no word).

**Open points:** 0416's decision 3 (stop saving the sea surface, 0350f) is still not asked – it may come after the
baseline. `docs/COMPANY-USE.md` could name the login name and paths a project carries (point 4).

# 0661 – White screen for minutes: importing a model into a crane project, and making it the load

**Who:** worker · **Status:** open – can start · **Branch:** `task/0661-import-freeze`
**Started by:** lead, 12 Dec 2026 17:3x (owner's report on 0.2.492, his PC) · **Model:** Opus · effort High
**Area:** findings first – then the file(s) the cause is in. Likely candidates: `blender/handlers.py` (load / depsgraph
handlers after an import), `blender/lifting_zones.py` / `lifting_path.py` / `lifting_plan.live_outlines` (clearance and
outlines against every new part), `blender/ops_import.py` / `build.py` (what runs after the parts are made), the part
tree / panel caches, hover's boxes, `units_choice.apply_scene` (0536b added a call after import). **0660 runs beside you
in the lifting live files:** if the cause is there, write the finding in your report, fix it in your own file if you
can, else stop with "WAITING FOR YOU: cause is in 0660's files" (the lead hands it over).

## Goal

Importing a STEP into a project that already holds a crane (or other models) takes about as long as importing it into
an empty project, and Windows never shows "Not Responding" / a white veil – the app stays drawn and the progress line
moves.

## The owner's words (12 Dec 2026 17:24, screenshot)

"White screen when importing, an engine STEP model when the Crane was loaded. Took a few minutes for a 1170 part model
(159 different parts)." The screenshot: title "* (Unsaved) – Blender 5.2.3 LTS **(Not Responding)**", the whole window
greyed (Windows' veil), status line "Importing Engine V8-XT Turbo.step: Import finished (100%) – Esc to cancel", the
side panel already reads 1 Import AT-500 · 2 Structure 83 parts · 8 Lifting plan 1 crane · 0 loads – so **the reader
had finished; the minutes went after it**, on Blender's main thread.

**Second case, same session (17:31): "Selecting the engine as the load"** – screenshot: Not Responding again, the
whole engine selected (orange, "Engine V8XT Turbo (1168 parts)" at the top of 2 Structure, Pick level "1"), 8 Lifting
plan open at **Load: none** with **Use selected parts…** – so either the selection of the 1,168-part model or **Use
selected parts** (the load made from them: mass, CoG, outline, rigging, the live rows / zones re-worked) hung the app.
Reproduce both steps separately and time them.

## Do

1. **Findings first:** reproduce on the web machine: a project with the AT-500 (Make a crane / the tour's crane) and
   the Lifting plan in use (zones on – the old default), then import an invented model of ~1,170 placed / 159 unique
   parts (a maker in `tools/`; never the owner's file). Profile the main thread from "reader done" to "idle"
   (`cProfile` around the import's finishing steps and the handlers that fire after; time each handler). Repeat
   without the crane, and with the crane but the zones off. Name the cause with numbers.
2. **Fix it:** whatever runs over all parts after an import must touch only what it needs (CLAUDE.md, owner 1 Dec);
   heavy follow-up work goes to a timer in small steps or a helper; nothing that waits on the main thread for more than
   ~0.5 s without the progress line moving. Measure before / after (crane + engine, and the 11,228-part stress model
   into the crane project).
3. **Never "Not Responding":** if a step must stay long, the progress line says what it is doing and the window keeps
   redrawing (as the import's own stages do).
4. **The load case:** select the invented 1,170-part model whole (a click at Pick level Top / 1) and press Use selected
   parts in 8 Lifting plan > Load – profile both; the fix as in step 2 (making a load reads only that model's parts, once).
5. Tests: a test that imports the invented model into a crane project and asserts the after-import time (generous box)
   and that the slow function is not called per part; a Heavy line `heavy.import_into_project` (import into a project
   with a crane; ms).
6. Guide: nothing unless something visible changed.

## Done when

- [ ] the causes named and measured; import into the crane project ≈ import into an empty project; selecting the model
      and Use selected parts as the load in seconds, not minutes (numbers)
- [ ] no long main-thread step without a moving progress line
- [ ] tests; Heavy line
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (his
      engine STEP into the AT-500 project – time it, no white veil)
- [ ] TASKS.md: this row done

## Not in this task

The lag while moving a crane and the header button (0660); the reader's own speed.

**Running beside it (lead 12 Dec 17:3x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
0621b–e (workshop looks), 0579b1–b3 (Screens; `web3d.py`, `ui_topbar.py` one line), 0604f (slings: `pccheck/lines/lifting.py`),
0622d (doors), 0659a–c (PC check `runner.py`, `core.py`, `stress.py`), and the 17:2x wave: 0549b (Look; `prefs.py`,
`ui_settings.py`, one `ui_topbar.py` line), 0612 (multi-crane sheets: `lifting_plan.py` write functions,
`core/lifting_sheet.py`, `core/lifting_drawing.py`), 0536e (lifting **texts** in `core/lifting*.py`, `lifting_zones.py`,
`lifting_path.py` …), 0608 (importer), and later 0536d (`props.py` + labels), 0536f, 0536c, 0572d, 0536i.
**Shared one-line entries** (guide, search words, function / tour / PC-check lists, `fields.json`, a menu or header
line): add yours; whoever merges second merges `main` and keeps both.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**

# 0595 – Study: CAD add-ins – joints and constraints straight from the CAD program, "Send to Fresing Render" and "Update the Fresing Render model" buttons (findings only)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** the session's
**Started by:** lead, 10 Dec 2026 (owner 18:43: "look further into getting constraints and joints from CAD drawing
software through an add-on or such, and how that would affect performance; with this add-on a direct export to Fresing
Render from the CAD app and a button Update Fresing Render model") · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0595-study-cad-addins.md`, `tasks/0595/`,
`tasks/0595_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Not:** building it; any customer, employer or client model; the Fresing 400; copying code from other add-ins or
exporters (read for facts only, licences named); other vendors' product names in the app, guide, site or pictures –
**in this study's notes they are fine** (an add-in must name its host program: say in the report where that name may
appear and where not, "not legal advice").
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

The owner works in his CAD program every day. Today a model reaches the app as a STEP (import, or ToolBox's hand-over
– tasks 0217 / 0472) and loses every constraint and joint; 0590 finds joints from shapes afterwards. An add-in inside the
CAD program could send the model **with its joints** in one click and later **update** it in place. This study says
what that takes per CAD program, what it costs in time on big assemblies, and what the owner must decide.

## What exists (read only what you need)

- **Study 0104** (`tasks/0104-inventor-constraints-study.md`, `tools/inventor/`): an iLogic rule + a Fusion script that
  write `<STEP>.fresing.json` (format v1) next to the STEP; the app works out free motions from the constraints'
  geometry (null space of constraint rows, `tools/inventor/prototype/motion_plan.py`; Inventor's own DOF only as a
  check); **reviewed but never run in Inventor** (the owner never got to it – it is on his to-do list); ~5 s for 3,000
  parts measured on a prototype.
- **0590** auto joints (shapes + names, fallback when there is no add-in); **0345** model update keeps unchanged
  parts' objects (`reimport.py`); **0341** import speed options; **0468 / 0488** big models – an action touches only its
  own chain; **ToolBox** hand-over (`core/toolbox.py`, `Fresing-nl/toolbox-format` v0.2 – a job folder in the
  receiver's inbox; ToolBox 0.4.0 already sends STEP jobs); **0465**'s 100k test ship generator.

## Do

1. **Per CAD program** – the owner's two first (**Autodesk Inventor Professional 2027**, his main tool, standalone
   licence; **Autodesk Fusion**), then a short table for SolidWorks, Solid Edge, Creo, Onshape (cloud – a different
   route). **Testing (owner 18:4x):** he can test only Inventor and Fusion himself; for SolidWorks / Onshape say what an
   outside tester (e.g. a student on a school licence) could check and whether that licence's terms allow testing a
   commercial add-in (read the terms, "not legal advice"), and what a short paid / trial period near the release would
   cost. Per program: add-in technology (Inventor .NET add-in vs iLogic; Fusion Python / C++ add-in), what its API gives for
   joints / constraints / limits / drive settings / positional representations, the add-in's own ribbon buttons, how
   it is installed and updated (an app store, a signed installer, the app's own installer adding it), licences and
   terms of the stores – read at the source and dated.
2. **What travels:** the STEP (or a faster route – the CAD program's own tessellation as mesh + part ids, compared
   with STEP on import time and look; painted / bare faces must survive – 0340), the joints file (0104's v1 or a v2),
   stable part ids across saves (the key for **Update**: which part is new / changed / moved / gone, renames), via the
   ToolBox folder or directly into a running app (a local socket vs a job folder – safety: never a file outside the
   inbox, as `core/toolbox.py` today).
3. **"Update the Fresing Render model":** only changed parts re-sent and re-imported (0345's path), joints the user
   edited in the app kept (0104 question 5), the project's looks / steps / cameras untouched; what happens to a step
   whose joint vanished.
4. **Performance, measured:** on invented assemblies of ~1k, ~10k, ~100k parts (0465's generator): export time in the
   CAD program (estimated from the API's per-call cost where Windows / the CAD program is not here – say so), file
   sizes, the app's import + joint making, an update of 1 % of the parts. Compare: add-in joints vs 0590's finder vs
   none. **Only the owner's PC has Inventor / Fusion:** write a ≤ 30-min check list for him (the 0104 rule first, it
   exists) and say which numbers it decides.
5. **Report:** In short (plain words), per program table, the data route, the update design, measured numbers, cost in
   worker tasks cut as study 0585 says (API piece first; Windows-only pieces named; who tests them), **Choices for the
   owner** (≤ 5, ★ each – e.g. which program first, add-in vs rule, the route into the app, its licence (MIT like
   Fresing Viewer / toolbox-format, or GPL), store or own installer) as a pick page `tasks/0595_page/index.html` (one
   offline file, Copy bar), "For the lead" (shared files: `reimport.py`, `toolbox.py`, `joints.py`, `props.py`,
   saved fields).

## Done when

- [ ] report + pick page as above; numbers measured on the invented models (machine named); the owner's check list
- [ ] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

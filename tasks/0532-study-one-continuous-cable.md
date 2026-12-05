# 0532 – Study: one continuous cable – drum → sheaves → chute → seabed

**Who:** worker · **Status:** running (5 Dec, branch `claude/admiring-faraday-uqrjuk`); findings only, `[skip ci]` · **Branch:** `task/0532-study-one-continuous-cable`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0532-study-one-continuous-cable.md` (report), `tasks/0532/` (prototype scripts, pictures, a pick page `tasks/0532_page/` with radios + a Copy bar). No change to `fresing_render/`.
**Not:** any code in the app.

## Owner's picks (4 Dec 2026 21:52)

O2 yes ★ (then a learning set "Lay vessel" with it – C7 cable ★). The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

The drum's rope (`spool.py`, wound in layers) and the sea cable (`paths_sea.py`, catenary to the seabed) are two cables (B6 P3 (b)). The cable-lay line is the owner's main goal; its demo equipment is private (CLAUDE.md 6 – attach `Fresing-nl/fresing-render-vessel` read-only only if needed; invented models in the report).

## Do

1. How one cable can run drum → sheaves → tensioner → chute → water → seabed as one length: what is shared (length, pay-out, diameter, MBR), what each part draws, where the hand-overs are, how the pay-out joint drives all of it; 2–3 routes with measured cost on 0465's ship and the stress model.
2. What a lay animation needs (lay speed, vessel moving along a route, touchdown moving, tension shown) – which are the first build, which later.
3. A pick page (Copy bar) for the owner; the proposed build tasks with file sets; the learning set "Lay vessel" outline.
4. Pictures 2560 px + 100 % crops (invented vessel only).

## Done when

- [ ] report + pick page + prototypes on the branch; TASKS.md row → "done – findings"; push the report and the row to `main` (`[skip ci]`)

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

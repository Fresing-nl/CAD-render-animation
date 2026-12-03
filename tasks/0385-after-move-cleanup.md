# 0385 – After the move: clean-up

**Who:** worker · **Status:** open – can start (lead 2 Dec 17:xx: the move is done, 0384 merged 0.2.311) · **Branch:** `task/0385-after-move-cleanup`
**Started by:** lead, 30 Nov 2026 (reserved), brief 2 Dec 2026 · **Model:** Sonnet · effort Medium
**Area:** `.github/workflows/assets-release.yml`, `tests/test_site.py`, `README.md`, `docs/`, the redirect copy
`tasks/0384/redirect/`.
**Not:** `tools/ci_precheck.py`, `tools/ci_usage.py` (0470 – the 60 slots); the pinned format copies under `tests/data/`
(`tbf-v0.2`, `hsf-v1.0.2` are copies of tagged versions – they keep their old addresses); `core/toolbox.py`'s House
Planner address (House Planner stays on `smholte`); `core/repo.py` (`OLD_REPOS` is on purpose).

## Why

All repositories moved to `Fresing-nl` on 1 Dec (0384). A few places still name the old owner where it matters, and
0384's "Found on the way" list has small leftovers (`tasks/0384-github-org-move.md`, the end of the report).

## Do

1. **`assets-release.yml`:** the private working repository is `Fresing-nl/fresing-assets-src` (the owner creates it in
   the organization when 0365 starts), not `smholte/fresing-assets-src` – lines ~4 and ~90, and any secret / deploy-key
   name the workflow mentions (say in the report what the owner must set when he creates it).
2. **`tests/test_site.py`:** the Fresing Viewer sample link (`smholte.github.io/viewer/`, ~670) → the organization's
   address; check `build_site.tool_hosts()` (~288) still says what is true (House Planner stays on `smholte.github.io`).
3. **The redirect page's lifetime:** write in `tasks/0384/redirect/README.md` (new) how long the user site
   `smholte/smholte.github.io` keeps forwarding (proposal: at least 12 months, until a custom domain), what it forwards
   (`MOVED` list: `CAD-render-animation`, `toolbox-format`), and whether `Fresing-viewer` needs an entry (it has no page
   yet – say so). The user site itself is the owner's repository: give him the exact lines to change, if any.
4. **Old notes:** `README.md` / `docs/` lines that still say `smholte/CAD-render-animation` or the old Pages address –
   change to `Fresing-nl` (leave history in `tasks/` and `CHANGELOG.md` as it is).
5. **Branches the owner can delete:** list in the report every merged branch named in 0384's report (he deletes them on
   github.com).

## Done when

- [ ] Points 1–5 done, or a report line saying why not
- [ ] Tests of your area locally; **one `[full run]`** green; merged without a version if only workflow / tests / docs
      changed (CLAUDE.md section 2), else version claim; report with an **"Owner's check"** line

**Running beside it now (lead 2 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging / waiting for the claim: **0469** `blender/joint_show.py`, `pccheck/stress.py` · **0470** `tools/ci_precheck.py`,
  `tools/ci_usage.py` · **0424** `blender/lifting*.py`, `core/lifting_zones.py`
- running: **0401** `blender/surroundings.py`, `core/sea.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`,
  `ops_tour.py`, `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0450** `blender/ops_web3d.py`, `blender/tour.py` ·
  **0451** `blender/product_video.py`, `ui_motion.py` · **0452** `blender/cameras.py`, `ops_scene.py`, `states.py`,
  `tour.py`, `ui.py`, `ui_motion.py`, `ui_weather.py`, `weather.py`, `core/weather.py` · **0453** `blender/callouts.py`,
  `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`, `ui_waycover.py`, `waycover.py`, `workspaces.py`,
  `core/callouts.py`, `core/workspaces.py` · **0460** `blender/lead_motions.py`, `ops_lead_motions.py`,
  `ui_lead_motions.py`, `ui_motion.py`, `core/lead_motions.py` · **0463** `blender/backups.py`, `project_name.py` ·
  **0472** `blender/form_window.py`, `ops_toolbox.py`, `toolbox_inbox.py`, `ui_house.py`, `winplace.py`,
  `tools/ci_real_app.py`, `tools/ui_test_toolbox.py`
- starting now: **0341** `blender/import_settings.py`, `core/import_options.py`, `importer/runner.py`, `blender/build.py`,
  `blender/reimport.py` · **0462** `blender/ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
  `ops_toolpath.py` · **0454** `blender/ui_web3d.py`, `web/fr_page.js`, `blender/demo_park.py`, `ops_demo.py`, `usage.py`,
  `ui_usage.py` · **0287** `core/cad_materials.py`, `core/part_types_data.py`, `core/rules.py`, `core/colour_words.py`,
  `core/materials_lib.py`, `core/toolmarks.py`, `blender/materials.py`, `blender/material_pictures.py` · **0474**
  `blender/clash.py`, `core/clash.py`, new `core/clash_pool.py` · **0385** `.github/workflows/assets-release.yml`,
  `tests/test_site.py`, docs
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `CLAUDE.md`, the version files at merge time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it
  first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Open points / follow-up tasks:**

**Owner's check:**

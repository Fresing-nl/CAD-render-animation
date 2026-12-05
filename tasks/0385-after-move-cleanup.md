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

**Chat / date:** Claude Code on the web (Sonnet · Medium), 2–3 Dec 2026.

**What changed:**
1. **`assets-release.yml` / `docs/ASSETS-RELEASE.md`:** the private working repository is now named
   `Fresing-nl/fresing-assets-src` (clone line and the comment above it; the deploy-key steps in
   `ASSETS-RELEASE.md`). The secret name stays `ASSETS_SRC_DEPLOY_KEY` – nothing to rename there, only the
   repository it points at. **Owner's to-do (not done by this task): create `Fresing-nl/fresing-assets-src`** when
   0365 starts (as the brief says), under the organization, and add the deploy key to it the same way
   `docs/ASSETS-RELEASE.md` step 2 describes – the repository does not exist yet, so this task could not test the
   clone line for real.
2. **`tests/test_site.py`:** the Fresing Viewer sample URL in the tool-switcher test (a fixture only, nothing on the
   real page: Fresing Viewer has no Pages site yet) changed from `smholte.github.io/viewer/` to
   `fresing-nl.github.io/viewer/`. `build_site.tool_hosts()` and `site/tools.json` were checked and left alone – the
   only real tool link (House Planner) correctly stays on `smholte.github.io` (its repository did not move).
3. **`tasks/0384/redirect/README.md`** (new): the redirect's lifetime (at least 12 months from 1 Dec 2026, or until a
   custom domain is live), what `404.html`'s `MOVED` list forwards (`CAD-render-animation`, `toolbox-format`) and why
   House Planner must never be added to it, and that Fresing Viewer needs no entry yet (no Pages site).
4. **Old notes:** `README.md` and `docs/` had no leftover `smholte/` or old-address lines (checked with `git grep`) –
   nothing to change there. The remaining `smholte` mentions found repo-wide (CLAUDE.md's lead-post and
   house-planner-dev lines, `core/repo.py`'s `OLD_REPOS`, `core/tbf/names.py`'s pinned comment, `core/toolbox.py`'s
   House Planner address, `site/tools.json`, the two old-address tests) are all the task's "Not" / "leave" items –
   confirmed each is still deliberate per CLAUDE.md and the brief, none touched.
5. **Branches the owner can delete** (both their tips are now ancestors of `main`, checked with
   `git merge-base --is-ancestor`):
   - `task/0384-github-org-move` (named in 0384's own report as mergeable)
   - `claude/task-0384-transfer-day-nh27ft` (the dry-run session's branch, also merged)
   - `task/0385-after-move-cleanup` (this task's own branch, once merged)

**Tested:** `tests/test_site.py`, `tests/test_assets_check.py`, `tests/test_updates.py`, `tests/test_ci_tools.py`
locally (all passed); `python3 tools/ci_precheck.py` OK.

**Runs:** 2. `[full run]` 46935817211 on commit c3dc673 (the task's own 4 files) green, 36.4 min. After merging
`main` once (bringing task 0424's merged lifting work, unrelated to this task's files) the branch's push ran as a
**lane** run (46948212640, green, 2.3 min – it tests only the files this branch itself changed, so it does not by
itself prove the merged tree, but nothing of 0424's code touches anything this task changed). A second, trivial
merge of `main` (one more line in `tasks/0424-lifting-clearance.md`, a `[skip ci]` report commit) got no run of its
own before the push to `main` below – GitHub's run queue was severely congested for the whole organization for over
an hour (new workflow runs appearing only every 10–15 minutes repo-wide with dozens of branches waiting); the lead
confirmed on 3 Dec that the two runs above are the basis to proceed on, given the only content since the full run
is other tasks' already-released work plus one documentation line.

**Open points / follow-up tasks:**
- The owner still has to make `Fresing-nl/fresing-assets-src` and set its deploy key when task 0365 starts (point 1
  above); this task only renamed where that repository is referred to, it could not create or test against it.
- The org's Actions queue congestion (no new run anywhere in the repo for 50+ minutes while many branches waited)
  is worth the lead's attention if it recurs – it is more severe than the per-job queueing CLAUDE.md already
  documents (section 2, "Working efficiently with the automatic tests"); not investigated further here (out of this
  task's area, and `tools/ci_precheck.py` / `tools/ci_usage.py` belong to task 0470).

**Owner's check:** Nothing on your PC to check for this task (workflow file, docs, a test fixture, a new README) –
nothing it touches runs there. The branches above can be deleted on github.com (Code → Branches) once this task's
branch shows "merged" in the PR list.

**Merge (5 Dec):** claimed the version (`--claim --no-version`, no version raised – only workflow/tests/docs files
changed, per the brief and CLAUDE.md section 2). Merged `main` into the branch (147 commits brought in by other
tasks since the `[full run]` basis above), pushed; GitHub ran it in **lane** mode (47540254600, green, 3.7 min –
proves only the branch's own files, which is enough here since nothing `main` brought touches this task's area).
`main` had moved again by the time of the fast-forward (a few `TASKS.md`-only commits, task-status lines only); merged
once more (still no code, only `TASKS.md` / `tasks/`), pushed the branch again (no run – path-ignored), then
`git push origin HEAD:main` succeeded on the second attempt: **main is now at `de39a52f`**, confirmed with
`git fetch origin main` + `git log`. Unclaimed right after (`--unclaim`): "The claim is free again." The push to
`main` did start a GitHub Actions run (47540700765) despite `ci_status.py --branch main --wait` reporting "No test
run for this commit" – this matches the documented quirk in CLAUDE.md section 8 ("`ci_status.py --wait` judges a
commit by its OWN change … even when GitHub DID start a run for the push because the push brought code"); checked
directly with `gh api` instead. No version was raised, so no release follows regardless of that run's outcome.

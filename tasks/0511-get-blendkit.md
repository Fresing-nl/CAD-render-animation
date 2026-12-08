# 0511 – Asset libraries 6: "Get Blendkit" – their own add-on, the user signs in himself

**Who:** worker · **Status:** open – can start (0508 merged in 0.2.425) (may run beside 0509) · **Branch:**
`task/0511-get-blendkit`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, pick blendkit-button) · **Model:** Sonnet · effort Medium
**Area:** new `blender/lib_blendkit.py` (0508's source hook), `__init__.py` (one line), `docs/COMPANY-USE.md` (a
paragraph), guide; tests.
**Not:** any download code of our own for Blendkit, any copy of their add-on in this repository, the window files beyond
the hook (0508), 0509's files.

## Owner's picks (4 Dec 2026 20:48)

**blendkit-button ★** – skilled animators reach Blendkit's big library the way they know it; one button and a guide
page, no API, no licence risk for us: the user deals with Blendkit himself. **The partnership e-mail is not sent now:**
owner – "I agree with waiting for closer to the release for Blendkit partnership". So: no one-click install of their zip
and no Blendkit results inside our grid until their written OK.

## Do

1. **Not installed:** the Source list's line "Blendkit **Get…**" opens `blendkit.com/get-blendkit` in the browser (their
   install page – check the address is current) with a one-line tooltip: "Blendkit's own add-on; you sign in with your
   own Blendkit account. Free assets without an account; paid plans per seat."
2. **Installed** (find their extension's id / module in their manifest, `github.com/BlenderKit/Blendkit`): the line reads
   "Blendkit – Open", which shows their own panel where it works. **Check that their panel, search and drag-and-drop
   work in our quiet workspaces** (0241 / 0253 hide Blender's tool areas) – a real-app test that installs a **pinned
   release of their add-on from their GitHub releases at test time** (GPL – never committed here), opens it, needs no
   network beyond that. If it cannot work in a workspace, the button switches to one where it does and says so.
3. **Their downloads on this PC** (`~/blenderkit_data` and the project's sub-folder – study section C): listed read-only
   in the picker as **"Blendkit (on this PC)"** with the licence their metadata gives (Royalty Free / CC0; unreadable →
   "see Blendkit"); `fr_lib` on what our Use places (source `blendkit`, `pass_on`: CC0 true, RF "project only" – 0512
   warns for public pages). No other access to their files or server.
4. The company switch (0506 `allowed` / 0507 `.frsetup`) hides the line.
5. COMPANY-USE paragraph (the study's draft: their helper program `bk_client`, usage data on by default, downloads in
   `%USERPROFILE%\blenderkit_data` and next to projects, we never install it ourselves, the set-up file hides the
   button). Guide page "Blendkit". PC-check line (installed: yes / no). Function entries.

## Done when

- [ ] Get… opens their page; installed → Open works in our workspaces (test with their pinned release)
- [ ] Their downloads listed with their licence; the company switch hides it
- [ ] tests; **one `[full run]`** green; merged; released; report with an **"Owner's check"** line (on his PC with
      internet: Get Blendkit → install → drag a free asset into a project → it shows under "Blendkit (on this PC)")
- [ ] TASKS.md: this row done

**Running beside it now (lead 4 Dec 21:0x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.360): **0402** `__init__.py`, `blender/form_window.py`, `locations.py`, `ops_sea.py`, `props.py`,
  `sea_settings.py`, `surroundings.py`, `ui.py`, `ui_sea.py`, `ui_vessel_motion.py`, `core/functions.py`,
  `locations.py`, `sea.py`, `sea_types.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`
- running: **0360** `blender/assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` … · **0477a** (colours: `prefs.py`, `ui_settings.py`, `joint_show.py`, new `app_colour.py`,
  `tint_draw.py` …) · **0480a** `product_video.py`, `ops_product_video.py`, `props.py`, `ui_gcode.py`, `ops_gcode.py` ·
  **0501** `props.py`, `spool.py`, `ui_spool.py`, `core/spool.py`
- green, claim queue: **0499** `hub_progress.py`, `ops_toolbox.py`, `ops_tour.py`, `project_name.py`, **`tour.py`** ·
  **0498** `animation.py`, `fade.py`, `props.py`, `tree.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`,
  `joints.py`, `logic.py` … · **0385** `.github/workflows/assets-release.yml`
- briefed, not started: 0502, 0476a–c, 0481a (`prefs.py`, `ui_settings.py`, `ui.py` `fold`), 0480b, 0480c; this lane's
  own 0506 → 0512
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions): add only; whoever merges second adds one more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

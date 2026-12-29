# 0949 – Examples are plain things

**Started by:** lead, 29 Dec 2026 · **Owner, 29 Dec:** yes to plain stand-ins for four example machines. The app keeps every function, setting, button and check; only what they are shown and tested on changes.

## The rule, for every test model, tour stop, lesson, guide picture, clip and page in this repository

- **One example shows one function, on a plain thing:** a block or box on two tracks or on wheels, one simple tool, one cable (two where the function needs several).
- **Never four track sets together with a digging tool, laid cables, a crane or a high deck.** Four track sets alone stay as they are (`make_test_tracksets.py`: hopper and conveyor).
- Nothing drawn so that it looks more like a real machine. A wish for that belongs in a private repository: ask the lead.
- **The lead has already put the four machines away in a private place.** Nothing to copy, nothing to attach, no line about it in a report.

## Every part of this task

1. A new maker and STEP file (new file names, both copies), set-up script, tour stop, PC-check line, guide pictures and texts on the stand-in. **Take away** the old maker, STEP files, pictures and names; `git grep` for the old names and part names finds nothing outside `CHANGELOG.md` and finished reports.
2. **The function is tested as hard as before.** A test that needs a shape the stand-in does not have makes that shape itself, bare (one track set on a pin, a boom on a post). A test may not become weaker: list in the report what each old one checked and where that is checked now.
3. **The old files do not come onto `main` through the history either.** A branch that ever held one lands as **one commit on top of `main`**: merge `main`, tests green, then `git reset --soft origin/main`, one commit, look with `git log origin/main..HEAD --stat` that no old file is named, push with `--force-with-lease` to your own branch only. 0870d did the same.
4. `[full run]` after that, report, queue as your task says.

# 0920, 0925, 0879b – in their own sessions, before they queue

- **0920 first** (0925 and 0879b wait for it). The boom, the made chain, the part that slides out and the shoe stay with their sizes, so the tests keep their numbers. New under them: a plain box on two long tracks, one cable, no wheels on top. `make_test_wading.py` is no longer used by it. `docs/img/render_slot.jpg` is made again with the stand-in.
- **0925** takes 0920's stand-in when that is on `main`, then point 3 for its own branch.
- **0879b:** a plain box on two long tracks with a simple digging arm and a bent guide, **two cables** (a thick and a thin one). The turn on the spot, the bow, the pit and the ends stay in the film.
- **The clips for his look may still show the old machine:** they lie in the private clips repository. Nobody waits with a clip for the stand-in, and his OK on the clip counts for both.

# 0949a – The example of Model for 3D printing

**Who:** worker · **Model:** Opus · effort Medium · **Starts when 0935 is on `main`** (same files) · **Files:** `tools/make_test_print.py`, `test_print.step` (two copies), in `blender/print_model.py` only the example at its end, `tour_sets/print_model.py`, `pccheck/lines/scene.py`, `tools/ui_test_print_model.py`, their tests, guide, `tasks/0871/*.jpg` (away)
**The stand-in:** a plain crawler crane: two tracks, a house that slews, a boom that goes up and bends, a hook on a thread; thin railings, a cabin and an engine inside as before, because the printing rules need them. A tilting track set: made bare in a test.
**Along with it (lead, 29 Dec, from `tasks/0970/b/REVIEW-2nd.md`, 5 and 6):** what the window says before Make is what Make does. Each copy counts by its own size, and assemblies and joints that are left out stand under "At this size" before Make too. Files as well: `core/print_model.py`, `blender/ops_print_model.py`, `tests/test_print_left_out.py`. A test that fails before for both. **Used from 4 January.**

# 0949b – The example of driving into the sea

**Who:** worker · **Model:** Opus · effort Medium · **Starts when 0934 and 0920 are on `main`** · **Files:** `tools/make_test_wading.py`, `test_wading.step` (two copies), `blender/wading_example.py`, `tour_sets/wading.py`, its lines in `pccheck/lines/motion.py` and `tools/guide_screens.py`, `docs/img/panel_wading.png`, `tests/test_wading_app.py`
**The stand-in:** a plain box on two long tracks with an air pipe that stays above the water, and a simple share behind it.

# 0949c – Two more examples leave the app: the look into the ground, cables into the ground

**Who:** worker · **Model:** Opus · effort Medium · **Starts when 0941 and 0879b are on `main`** (same files; 0879b brings the stand-in) · **Not urgent**
**Owner, 29 Dec:** the two-track trencher (0869b) and the wheeled carrier with five cables (0870b) may stay in the repository, but **not in the app itself**.
**Files:** `blender/ground_cut_example.py`, `ground_cable_example.py`, `tour_sets/ground_cut.py`, `groundcables.py`, their lines in `pccheck/lines/motion.py` and `tools/guide_screens.py`, their pictures in `docs/img/`, guide, tests; and **0870d's example of Lift a cable over**, which uses the same carrier (`cable_lift_example.py`, `tour_sets/cablelift.py`, `view_cable_lift.jpg`)
1. **Nothing the app ships has them:** no STEP file in `fresing_render/data/`, no example script, tour stop, PC-check line or guide picture. All of these go over to **0879b's stand-in** (a plain box on two long tracks, a simple digging arm, a bent guide, two cables), one model for both, set up twice.
2. **`tests/data/` and `tools/make_test_*.py` may keep the two old models,** for tests only. The test that wants a copy of every model in `fresing_render/data/` gets a short list of models that are for tests only.
3. A test on the built extension: neither the two files nor their part names are inside. The general part above holds, except point 3 (the history): these two were public and may stay so.

---

## Reports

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

### 0949a – The example of Model for 3D printing (29 Dec 2026)

The example is now a plain crawler crane: two tracks, a house that slews, a boom that goes up and bends, a hook on a thread
(`tools/make_test_print_crane.py`, `test_print_crane.step`, 55 parts, 18 m). At 1 : 100 it is 180 × 59 × 54 mm. All four joints work
at 1 : 100 and 1 : 150 with 0.196 – 0.200 mm of room (gap 0.2), and it stands by itself (25 and 16 mm to spare). The old maker, both STEP
files, `tasks/0871/*.jpg` and the names are gone; `docs/img/print_machine.png` and `print_model.png` are made again.

**The window says what Make does** (0970b, 5 and 6), each with a test that failed on `main`:
- Every copy counts by its own size. The test's five pads, one of them hidden: before "4 × Pad" left out, now "2 × Pad", as Make does.
- Cylinders, hoses, chains and cables that cannot follow, and joints of a mechanism or way cover that stay stiff, stand under "At
  this size", word for word as in Make's list. One line says that parts nobody sees are looked for by Make only.
- Found on the way: with **By length** a turned part at the end gave the window another scale than Make. Both measure the same now.

**What the old tests checked, and where that is now**

| Before, on the old machine | Now |
| --- | --- |
| The crane slews, lifts, bends; pieces closed; files read back; 32 bits | the same tests on the new crane (`test_print_model.py`) |
| Every joint at 1 : 150 on a plate with ground and a trench, all ten at once | the crane, two bare track sets on pins, an arm with an arm on its back on a post (`print_jobs.py`), each by itself; the bare ones at 1 : 100 too. New: the ground is uneven on one side only, the trench is as deep as the arm goes, each joint is the right kind |
| By the button: ten joints beside five cables | five cables and their guide by the button; the bare track sets and the arm by the button from their own STEP file, a loose cable between post and arm left out by name (`test_print_cables.py`) |
| Railing, deck, cabin, bolts, a hidden engine | on the crane; the PC check and the real-app test now also ask for the line "20 × BOLT M24x80" |

Not checked any more: ten joints in one model at once (four is the most now).

**Tested here** (4-core web machine): all print tests, tour stop and its clash check, PC-check line (28 s), real app 23 of 23, guide tests.

**Left open, for the lead** (both were there before, neither is mended)
1. **Make can take minutes on a small model.** Two bare track sets under one beam, pieces by colour group: 95 s, of which 89 in one step
   (`print_pieces._block` → `bridge` → `swell`): a union of three copies of 2,684 triangles becomes 5.5 million. Two of four
   beam sizes tried did not finish in 60 s, one took 95 s, one 15 s. Five other ways to write that step did not help. The bare
   rig in the tests uses the size that works. To see it: in `print_jobs.tilting_sets` make the beam `g.box(-1800, -4300, 3150, 3600, 8600, 850)`.
2. **A narrow cross beam can be taken for the joint's pin** and left out: a 1.2 m wide beam along the pins' axis, 0.9 m above it, at
   1 : 150 (`print_model.is_pin`). Both joints were then printed stiff.
Also: the window tells a bar's thickness by half ("HOOK ROPE 0.14 mm" for a 28 mm rope at 1 : 100), so it may name a bar that Make does not thicken.

**Model · effort:** Opus, set low in this session; enough for it. No subagents.

**GitHub:** one full run, green the first time (52576277087: 186 jobs, 28 min).

### 0949b – The example of driving into the sea (29 Dec 2026)

The example is now a plain box on two long tracks, with an air pipe that stays above the water and a simple share behind it
(`tools/make_test_sea_box.py`, `test_sea_box.step`, 170 parts; the tracks are 0920's). Tour stop, PC-check line, guide picture, texts and
tests use it. The old maker, both STEP files and their part names are gone. No function, setting or button changed.

**What it does** (5 s film that begins in the water): 1.1 m deep, 1.9 m of room under the lid, tracks at most 16 mm off the ground or in
it, trench 0.93 m, the sea moves up to 14 cm round it, box, share and tracks wet, lid and pipe dry.

**What the old tests checked, and where that is now**

| Before, on the old machine | Now |
| --- | --- |
| Tilting track sets stay on the ground under water; a track is one body in the water; sand on the links | on the box with two tracks, and on `test_tracksets.step` (four sets alone, nothing that digs) in the new `tests/test_wading_sets.py` |
| A link's wet side is asked where it is drawn (every 9th link, 6 cm) | all 224 links of the four sets to 1 mm; on the box 6 cm, but for the upper run (open point 1) |
| The largest flat part is the deck, beside a frame nearly as large | the lid; new: bare plates, a smaller one, one on the ground, a larger one |
| Trench under water, wet and dry, same film after a jump and after opening, how deep at 2, 6 and 10 m, cut-away, Stop | the same tests on the box; new: the box is wet, the pipe dry |
| 100 poses of machine and deck say what a project just opened says | the same poses, three of four with the lid picked by hand; else also "no deck", where the lid leans or lies too low to be one |
| A deck 1 m thicker | 0.8 m thicker (at 1 m the narrow lid no longer counts as flat) |

**Tested here** (4-core web machine): all sea tests, tour stop and its clash check (0), PC-check line (231 s with other tests beside it), guide
tests, picture of the panel made again and looked at.

**Left open, for the lead** (both were there before, neither is mended)
1. **The upper run of a long track hangs in bows, the wet line does not know it.** Drawn, it lies up to 0.21 m lower than where
   `wading_machine._links` asks for the water. The run on the ground fits to 1.4 cm. Tracks of 2.4 m do not hang.
2. **Which part is the deck can depend on the picture shown.** `deck_of` measures "clear of the ground" from the machine's lowest part. With the
   share in the ground that is the share, so a large plate lying 0.1 m over the ground is taken as the deck.

**Model · effort:** Opus · Medium, right for it. No subagents.

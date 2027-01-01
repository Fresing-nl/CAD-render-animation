# 0858 – Cranes on a ship's deck (0858a – h)

**From:** study 0616 (`tasks/0616-study-cranes-on-a-ship.md`, section 6: SC1 – SC7, L9b). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** knuckle-boom, boom on a pedestal and A-frame first · a few invented ship cranes with SAMPLE charts · click the spot on the deck, the crane then belongs to that ship · slew range and no-go areas typed, with a button that proposes them · winch modes Off, Passive, Active and Constant tension · an active winch with its own limits · holds against the seabed or a chosen deck · all six new checks · checked on the sea in the scene · ship crane with quay crane allowed, with a clear warning · the splash zone is not calculated and the plan says so.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0858/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

**The plan's words stay:** never "safe". Sentences for the plan that rest on a search excerpt in the study are read at the source first, or left out.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (SC1) | The sums | Opus · High | **now** |
| **b** (SC2) | Kinds and set-up | Opus · High | a, 0813 |
| **c** (SC3) | Invented ship cranes | Opus · Medium | b, 0848 |
| **d** (SC4) | Riding the ship, winch modes | Opus · High | b |
| **e** (SC5) | The lift's checks and the plan | Opus · High | a, d |
| **f** (SC6) | Two cranes of a ship; ship and quay | Opus · Medium | d |
| **g** (SC7) | The passive unit as gear | Sonnet · Medium | a |
| **h** (L9b) | Foundation tools | Opus · High | e |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0858a – The sums

**Who:** worker · **Model:** Opus · effort High · **Status:** done (merge train) · **Branch:** `claude/blissful-goodall-ox4oku`
**Area:** new `core/lifting_ship.py`, new rows in `core/lifting.py`, tests, `tasks/0858/SHIP-API.md`. **Not:** any file in `blender/`, the sheet, the path check (0833d)

From `tasks/0616/ship_cranes.py` and its tests:
1. How a point on the ship moves: place, speed, acceleration, from today's ship motion (0403) and from a sailing ship's track (0839a).
2. Off-lead and side-lead in the crane's own frame; the load's extra weight for a moment; the chart by wave height. Where a chart already holds the wave height, the factor is not counted twice (the study: C1).
3. The winch: passive unit (stroke, load range, own period), active winch with rope speed ÷ falls, acceleration and reaction time, constant tension. **What it cannot keep up with is worked out, never assumed.**
4. Slew range and no-go areas, also across 360°.
5. The six rows as `Result`s with inputs, formula and status; a missing input gives "not checked", never green.

**A wrong result here is expensive and hard to see. An independent tester** works 30 cases by hand from the formulas and their sources, and tries to get a green row that should not be.
**Done when:** the study's numbers come back (hook ±2.17 m; passive 82 %, active 93 %; the end stops at 1.5 × Rough) · each formula names its source.

**Report** (0858a, 23 Dec 2026, Opus · High: right – the tester found much; web machine, 4 cores)
- **What there is:** `core/lifting_ship.py` (new, NumPy) and the rows C11 – C16 in `core/lifting.py`; how to use them: `tasks/0858/SHIP-API.md`.
  No version: nothing in the app uses it yet.
- **The study's numbers come back:** Rough ±2.17 m, 1.50 m/s, 1.11 m/s² at the boom's tip; active winch 93.3 % taken out (±0.15 m left),
  passive 82.2 %; at 1.5 × Rough active 91.6 % (±1.08 m left), the passive unit runs onto its end stops and makes it worse (−45 %).
- **Time:** the six rows of one moment 0.06 s with compensation off, 0.08 s passive, 0.31 s active, 0.39 s active with a range of rope lengths.
- **Sources.** The mechanics are derived in the code beside each formula and compared with hand calculations; the pendulum's period and the
  falls were also found on a page. HSE HSG221 paragraphs 23, 25, 79 and 189 were read. The study's search excerpts (DNV, EN, API) were not read
  at the source, so nothing rests on them.
- **Independent tester** (a subagent that did not write the code, two rounds; `tests/test_lifting_ship_independent.py`). The formulas held.
  It found **13 ways to a green row that should not be green**, a red one that was hidden, a lean too small and several unclear crashes. All are
  fixed, its cases stay as tests. The worst: the next wave-height column was another boom's; hoisting took no rope speed; a load standing beside
  the tip did not count; numbers of another ship were taken; a swell under the wind sea was hidden in one mean period. C16 now also works out
  the swing for the whole range of rope lengths. Two of its expected values were changed with the interface (`at` must be given; a period is a
  pair). **The fixes of round two were not given to it again** – worth a look by the second AI.
- **Other subagent:** one read web pages for the formulas' sources.
- **Tests:** 98 own cases, 105 of the tester's; neighbouring lifting tests green before the tester's fixes, and in the full run after them.
  One `[full run]` (51434262447), green at the second attempt: the red piece was real-app `startupdate`, over its 10 minutes.
- **For the lead: `startupdate` is at its limit.** Seven other runs that evening took 6 – 9 min for that job, 8.2 on my re-run. It makes the sets
  changed since 0.2.150, so it grows with the tasks: it needs a split or a newer start version.
- **Assumed, said in the code:** 2 % swing damping, 15 % for a passive unit without its maker's number, how a winch catches up, "in step" =
  within 25 % of a period or 2.5 times beyond the swing out of step.
- **Not in it, printed with the rows:** the ship's own surge and sway (the app's ship motion has none), wind on the load, drifting apart, heel from the
  load, water, picking up from the seabed or a quay, starting and stopping the hoist, a swing that heave alone builds up.
- **Open:** in the app's Rough sea C16 is amber for ropes of about 10 to 80 m, because the waves' long periods count too (0858e: is that too often?). The
  wave height typed is not compared with the sea the ship moves in (0858e). The A-frame is left for 0858b, two hooks for 0858f; a least
  boom angle per area was not picked. `ride_trip` with the film's camera leaves waves out: 0858d must not use it for the checks.

---

# 0858b – Kinds and set-up (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** done (24 Dec) · **Branch:** `claude/funny-mccarthy-1nwp28`
**Area:** `core/lifting_setup.py`, `core/lifting_library.py`, `blender/lifting.py` (whose crane it is), `ops_lifting_make.py`, `ui_lifting_make.py`, `props.py` (adds), `fields.json`, tests, tour, PC check, guide. **Not:** the rope and its falls (0833e), the hook riding the ship (0858d), the plan's rows (0858e), sample cranes (0858c)

Study 0616 sections 1 and 3; `tasks/0858/SHIP-API.md` for frames and units.

1. **A new kind: A-frame,** stern or side, tilting on two cylinders, its winch on deck, the sheave at the top. Rated by one load per tilt angle, standing still and while tilting. A tick **Hold the hook's height**: the winch pays out while the frame tilts. Knuckle-boom and boom on a pedestal are there; check that both work without outriggers or tracks.
2. **A step "Stands on"** in Set up a crane and when placing one: the ground, or a vessel. Click the spot on the deck; the crane then belongs to that vessel, shows in its list and moves with her (0817 and 0839b already carry it). A crane that is part of the ship's own model: "This is a crane of this vessel".
3. **Slew range and no-go sectors,** typed and drawn on the deck plan and in the 3D view; 0° = to the stern, 90° = starboard. **Propose from the ship** offers them from what stands within the boom's reach. A slider or step that enters one turns red and says so; it is not blocked.
4. **The winch:** rope speed, acceleration, reaction time, falls, which modes it has. An unknown number stays unknown and the rows say "not checked", never an invented value without a mark.
5. **Charts with wave heights:** columns per significant wave height, limits for off-lead and side-lead; read from the same table paste as today's charts.
6. Several cranes on one ship: each its own place, range and sectors; the other's pedestal is proposed as a sector.
7. Cranes in older projects and files are as they were.

**An independent tester:** a ship that is turned, a crane at her side, the vessel changed or removed, a model update, a copy of the project, undo at each step.
**Done when:** an A-frame at the stern and a knuckle-boom at the side of the app's own work vessel, set up with clicks, moving with her in the waves · tour set, guide · the note `tasks/0858/SETUP-API.md` for c, d, f · `[full run]`, report, queued.

**Public repository:** the app's own ship with cranes only. No cable-lay equipment on her (CLAUDE.md section 6).

**Report** (0858b, 24 Dec 2026, Opus · High: right – many modules at once and a tester who found much; web machine, 4 cores)
- **What there is:** all seven points of the brief, on the app's own work vessel and in a ship's own model. How c, d and f use it:
  `tasks/0858/SETUP-API.md`. New modules: `tasks/layout/0858b.md`.
- **Measured:** the A-frame's hook stays level within 0.0 mm over 60° of tilt with Hold on (0.07 mm between the frames of a film); its place
  against a hand sum within 0.2 mm; both cranes move with the vessel within 0.00 mm; 0 clashes in the new tour sets. Dragging a
  crane with the ground drawing on takes as long as on `main` (5.4 against 5.6 ms a step).
- **Choices made here:**
  - Whose crane it is is asked, never stored twice. The stern is read from the ship's shape (her narrow end is the bow), so the angles
    turn with her; Weather & time > Bow corrects it.
  - Areas nearer than 15° that come from one thing are one area. Another A-frame counts over its whole tilt.
  - A tilt table's columns go by their names; an unknown name is refused.
  - A crane of the ship's own model has no Condition of its own: she wears as a whole.
  - A crane put down on the water beside the scene's one vessel gets Vessel motion's mark "Still".
  - Set up a crane… can pick the crane's own winch drum (all kinds), and the rope is drawn from there.
- **Independent tester** (a subagent that did not write the code; `tests/test_deck_cranes_independent.py`, undo in a real Blender in
  `tests/deck_cranes_undo_child.py`): **ten faults**, all fixed, its cases stay as tests. The worst: a table with wave-height columns was
  read as "while tilting"; Remove on the ship took one crane off the plan and left her; Hook to here and Propose put the hook
  into the sheave and said ok; a click on the ship's own deck went through it; a ship turned by 90° kept the old angles. One of its
  tests was changed: Condition is gone from that box, so it checks that. **The fixes were not given to it again.** It did not try
  the PDF plan, a multi-crane lift with a ship's own crane or the 3D page: worth a look by the second AI.
- **Rare undo crash, not explained:** a real Blender stopped inside Undo or Redo in 3 of about 75 runs of the undo test for the tester
  (before the fixes), and in 1 of about 700 runs on the fixed code: on the way back through all steps, the machine busy, inside Blender's own
  Undo. A look for references to removed things after each step found none. `main` with three KB-20 cranes: 0 in 80 runs – too few to say
  whether it is new with this task or was there before. To repeat: `tests/deck_cranes_undo_child.py`, many at once.
- **Real app:** `tools/ui_test_deck_cranes.py` (11 checks: every A-frame step drawn, a crane clicked onto the deck, Ctrl+Z).
- **Runs:** two `[full run]`s. The first (51667437278) was red on two tests, both real: the readout failed on a record without a tilt, and in
  the tour's no-go picture the boom stood 20 cm inside the A-frame's leg (`test_review_motions.py`; the tour clash test did not see it, it is
  a still). The second (51670980630, with `main` merged in: a conflict in `surroundings.py` with 0866b) is green, 29 min. Both could
  have been found here: my wide test run before the push took only the `test_lifting*` files.
- **Sent back once** (25 Dec: conflict with 0852l and 0857e). Settled: "Platform on cylinders" comes before the A-frame in the set-ups; 0852l's
  clearance check, which now sees the ship, takes a crane of the ship's own model by its own feet (its root is the ship's) and notices when the
  ship's other crane moves. Git did not show two things: *Propose from the ship* used a helper 0852l had moved and stopped, and the tour's
  no-go picture had the hook 0.7 m through the deck (found with 0852l's check). Both are fixed; the picture's own check now wants 0.5 m free.
  Queued with `--as-merged`: that new check of the stop `deck_crane_areas` was written in the merge itself (`_check_areas`, which runs the old
  `_summary` too), so the tool saw the old one as lost. It named nothing else.
  The third `[full run]` (51821078147) is green at the second attempt: the one red job was `test_map_to_pieces.py`'s speed check (11.0 s on a
  slow runner), not this task's code. **For the lead:** that check goes by the clock; it can turn other runs red too.
- **Sent back a second time** (26 Dec: conflict with 0858g in `lifting_library.py`). Both had added a kind to the same list; both are in
  (`heave_unit`, `a_frame`). Nothing else of this task changed. The fourth `[full run]` (51871654051) is green
  at the second attempt: the one red job was `lessoni` ("side panel closed: Show me still does the step", 39/40), 40/40 on the web machine with
  the same code. **For the lead:** the same check was red at random in 0824 and 0883b.
- **Sent back a third time** (26 Dec: conflict with 0856e in `core/lifting_path.py`). 0856e's real speeds (4 Motion > Joints) now hold for an
  A-frame's proposed path too: the tilt's, the hoist's, and the winch's for the rope it pays out while the frame tilts (Hold); a new test in
  `test_lifting_frame.py`. The fifth `[full run]` (51944369251) is green at the second attempt: no test had
  failed, one job ("test suite 11") hung in GitHub's code fetch for 15 minutes (as in 0884b, 0903a, 0883b, 0909).
- **Open:**
  - The crane's own drum part stands still; the rope drawn on it turns with the hoist, not with the payout (0858d).
  - A pedestal drawn in one piece with a hull stays the ship's: the clearance check then calls the hull the nearest thing.
  - Wave height shows in the project's length unit ("1000 mm"). The two test cranes are not in the app's Place list (0858c brings some).
  - After Remove, a crane of the ship's own model keeps its joints and cylinders; they must go before it is set up again (the app says so).

---

# 0858g – The passive unit as gear (brief 24 Dec, lead)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done (24 Dec), queued for the merge train · **Branch:** `claude/pensive-meitner-ymkqn6`
**Area:** `core/lifting_gear.py` (one more kind), its shape in a new `core/gear_swell.py`, the gear window's list and node, tests, one tour line, guide

A passive heave unit hangs between hook and load: a gas spring that softens the ship's motion.
1. Gear with stroke, load range, own period (worked out from the gas volume or typed), mass, length in and out; three invented sizes marked SAMPLE, own ones by typing.
2. Shape: cylinder, rod, gas bottles, an eye at each end; it is drawn as far out as the load pulls it.
3. `lifting_ship.gas_spring`, `gas_period`, `transmissibility` do the sums. A load outside its range or a stroke that ends says so in the gear window.
4. **On land it is only a heavy link:** no promise about softening without a ship. Its rows in the plan come with 0858e; until then the plan says "not checked".

**Done when:** in the gear window's node maker, on the hook of a placed crane, in the gear list with its weight · hand sums for three loads as tests · `[full run]`, report, queued.

## Report (24 Dec 2026)

**What is there now.** A new gear kind, **passive heave unit** (`heave_unit`), with three made-up sample sizes (up to
10, 30 and 80 t) and own numbers by typing (**Type own numbers…**). It is in the gear strip (group *Heave units*) and
the Shift+A menu of the Lifting gear window, snaps in between the hook and what hangs from it, is drawn (cylinder, rod,
two gas bottles, an eye at each end) as far out as the load pulls it, hangs on a placed crane's hook, and counts in the
gear list and the crane's load with its own mass. The window says when the load is outside its range or the stroke is at
an end. On land it is only a heavy link: the window says softening is not checked and the plan has the row *Heave
unit: not checked* (its real rows are 0858e's). No saved field was added (a unit's numbers are in the set's own data).

**Rules chosen (the brief did not say).** One unit per set, only above the slings and the spreader. The gas is taken as
charged for the load it carries (kept inside its range) unless a charge is typed, so inside the range it sits mid-stroke.

**Tested (web machine).** `tests/test_gear_swell.py` (hand sums for three loads on the 10 t size: own period 5.93 s,
mid-stroke at its charge, 0.58 m out at 10.5 t, on the end stop at 12 t and 2 t; words, own numbers, where it may hang,
mass), `tests/test_gear_swell_app.py` (put on, drawn, weighed, "not checked", on an AT-100's hook), the gear and lifting
tests, the two PC-check lines. Frozen lists updated for the new group, picture, pop-up and sample source.

**GitHub.** One `[full run]` (51635364920). One piece failed and was green when re-run: real app "Set up a crane –
AT-40", the Set-up window had not opened (not a part of this change).

**Sent back once (24 Dec, 21:30):** a conflict with main (task 0825a's drawn shackles) in `lifting_inhook.py` and
`lifting_wrap.py`; main's new drawing kept, placed below the heave unit. A second `[full run]` (51689062276): one piece
hung while installing Ubuntu packages and hit the 15-minute limit; green when re-run.

**Model / effort.** Run as Claude Sonnet; the effort level is not visible from inside the session. It was enough.

**Left open.** No guide picture of the unit. No independent check by a second agent (the second AI's review after the
merge). The unit was not looked at in a rendered picture; its look is for the owner to judge (tour stop *Lifting:
passive heave unit*).

---

# 0858c – Invented ship cranes (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** (0858b is in 0.2.685) · **Branch:** the session's
**Area:** new `lifting_model/pedestal.py`, `lifting_model/aframe.py`, their rows in `lifting_model/classes.py` and `make.py`, `data/lifting/<class>/`, the library's pictures, tests, tour, PC check, guide. **Not:** the hook riding the ship and the winch modes (0858d), the plan's rows (0858e), `core/lifting_ship.py`, the twelve cranes that are there

Read `tasks/0858/SETUP-API.md` ("The crane's file", "For 0858c") and `docs/dev/lifting.md` first. Study 0616, table SC3; study 0180 section 2.

1. **Five cranes in the Place list,** all invented and marked SAMPLE: boom on a pedestal 10 t, 50 t and 150 t · a knuckle-boom for work under water, about 100 t, with a big winch · an A-frame for the stern, about 25 t (the prototype's AF-25 has a leg of 10 m).
2. **Sizes and layout from real ones:** two or three public brochures per class, read at the source and named in the report. No maker's name, badge or colour scheme; no reference picture in the repository.
3. **As good in a close shot as the twelve cranes of 0848:** winch with rope on its drum, sheaves, cylinders with hoses, ladder, platform with railing, cab, lamps, boom rest, the pedestal's flange and bolts. Condition (New · Slightly worn · Worn out) works. Written with 0848's one STEP writer; file size and time to place each one stand in the report, beside KB-200's.
4. **Numbers:** still-water chart, charts for two or three wave heights, limits for off-lead and side-lead, the winch's speed, acceleration, reaction time and modes: every one invented and marked as such. Ropes that can carry what the hook's plate says (0833e's rule).
5. Every joint moves over its whole range with 0 clashes; the A-frame keeps the hook's height with Hold on. All five can be put on the app's own vessel with one click on the deck.

**Pictures for the owner's OK ("WAITING FOR YOU:"),** on a page: each crane whole, one close shot each, two of them on the app's vessel.
**Public repository:** the app's own ship with cranes only, no cable-lay equipment (CLAUDE.md section 6).
**Done when:** the five are in the list, on the ship and on the 3D page · tests on joints, charts and closed solids · tour stop, PC-check line, guide · his OK · one green `[full run]`, `changes/0858c.md`, report, queued.

---

# 0858d – Riding the ship, winch modes (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/trusting-hamilton-gwjnld`
**Area:** new `blender/winch_sea.py` with its panel part and buttons, additive in `blender/lifting.py` and `blender/lifting_deck.py`, new saved fields of the crane in the feature's own module (`fields.json`), tests, tour, PC check with a Heavy line, guide. **Not:** `lifting_path.py`, `lifting_plan.py` and the sheet (0833d now, 0858e later), `lifting_rig.py` (0833b), sample cranes (0858c), two cranes on one load (0858f)

Read `tasks/0858/SHIP-API.md` and `tasks/0858/SETUP-API.md` ("For 0858d") first: the sums are there and are not made a second time. 0817 already lets crane, hook and load move with the ship; 0803a – c let the load swing.

1. **A row "Winch at sea" on a crane that stands on a vessel:** Off · Passive · Active · Constant tension. Only the modes its winch has can be picked; the others say why not. New and older cranes start on **Off, and Off is the film of today to the last bit**.
2. **"Holds still against":** the seabed, or a deck the user picks (another vessel in the scene, a quay). Constant tension needs a deck.
3. **At Build** the app writes the keys on the **Hoist** from `active` / `passive`, with the winch's own limits: what it cannot keep up with is seen in the film. The A-frame's payout stays as it is. The user's own hoist moves stay his; the winch adds to them. While posing, the view follows as it does for cables.
4. **An unknown number of the winch:** the mode is refused in words that name the number. No invented default without a mark.
5. **One line in the panel:** how far the hook still moves (± m) and whether the winch is at its limit, for the sea in the scene. It says nothing about safe or unsafe.
6. **The real motion:** never `ride_trip` with the film's camera (it leaves small waves out); the lead of 600 s as the note says. For a ship that sails: her track.
7. **The crane's own drum** turns with the rope that is paid out, also with the A-frame's payout (open since 0858b).
8. With the load's swing on: swing and winch together, no jump at the first and last frame.
9. **Speed:** time added to a Build of 1,500 frames, and per frame while playing, beside the Stress model; the Heavy line keeps it.

**An independent tester:** the ship's bow the other way round, a ship that sails, mode changed on a built film, the deck it holds against removed, undo at every step, a copy of the project, a model update, the 3D page.
**Done when:** the study's numbers come back in the app within 2 % (Rough: tip ±2.17 m, active about 93 % taken out, passive about 82 %) · **a clip for the owner's OK ("WAITING FOR YOU:"):** the same lift Off, Passive and Active beside each other · tour stop, guide · hand-over note `tasks/0858/RIDE-API.md` for e and f · one green `[full run]`, `changes/0858d.md`, report, queued.

## Design (0858d)

- **Pure sums** `core/lifting_sea.py`: the ride of a point on the ship (samples in, no Blender), the winch's answer from the sums of
  0858a (`active` / `passive` / constant tension) with 600 s of lead, the numbers of the panel's line.
- **Drawing** `blender/winch_sea.py`: settings on the crane and its winch, the rope paid out as a driver on the Hoist motion's own
  delta place – **not on the joint**: the user's hoist steps and values stay his, and Off writes nothing at all.
- **Order at Build:** vessels sail → winches → swing of the loads → winches once more where a swing changed what hangs. Always the real
  motion of the ship, never the film camera's.
- **Everything that reads the drawing's place** (joints, lowest point of a load, 3D page) takes the winches out first with `slack`.
- **One example for tour, PC check, picture and clip:** `blender/winch_sea_example.py`.
- Independent tester: one subagent that did not write the code. No other split.

**Report** (0858d, 26 Dec 2026, Opus · High: right – a wrong sign or a double count here looks like a good film; web machine, 4 cores)

**What is there now.** 8 Lifting plan > Equipment, on a crane that stands on a vessel: **Winch at sea** (Off · Passive · Active · Tension),
**Holds still against** (the seabed, another vessel, a selected part) and one line that says how far the hook still moves. The winch works
in the view while posing (0.25 s after the crane stands still) and in the film at Build, always from the ship's real motion with 600 s of
lead. The user's hoist steps stay his. Passive got its own numbers under Winch and leads (stroke, own period, load range). The crane's own
drum turns with all rope paid out, the A-frame's too. A mode with a number missing is refused by that number's name. Off writes nothing.
Hand-over for e and f: `tasks/0858/RIDE-API.md`; notes: `tasks/layout/0858d.md`.

**The study's numbers in the app** (Rough): tip ±2.17 m, active 93 % and passive 82 % taken out, all within 2 % (`test_lifting_sea.py`). Off
gives the film of before to the last bit. **The owner's clip** (three cranes, the same lift, made with `winch_sea_example.py`): hook
±1.07 / ±0.19 / ±0.09 m; **his OK 26 Dec 2026**.

**Speed** (processor time, web machine, no graphics card, three cranes of which two work): a Build of 1,500 pictures +0.33 s in an empty
project, +0.11 s (of 2.6 s) with 25,000 simple parts beside it; a played picture no slower that could be measured (100 – 113 ms with, both
ways); the panel's line 0.1 – 0.15 ms. The 25,000 parts were triangles made for the measurement, not the Stress model itself. The
Heavy line `heavy.winch_sea` keeps the numbers; it ran here scaled down (300 parts), **not yet on the owner's PC**.

**The independent tester** (one subagent, wrote no app code): 51 tests and 70 undo checks in the real Blender; ten faults and some notes.
Mended: Passive over another deck counted that deck twice (hook ±0.48 instead of ±0.03 m); 0.04 – 0.4 m too high on the ocean sea
types; a deck that floats taken as standing still (now refused in words); "Build & play again" for ever when a mode could not work; the
curve left on a ship's own crane after Remove; the 3D page of a film not built; the line after opening a project; a deck point taken
along the leaning deck instead of straight down; Build silent about a crane without its hoist. Undo was clean from the start. Found in the real
app besides: a winch held back by its acceleration said "at its limit 14 % of the time" – acceleration counts now, and the line says
"too slow for this sea" when the hook moves as much as with Off.

**Tests.** `test_lifting_sea*.py` (79 with the tester's), real app `deckcranes` 11 → 15 checks (it also waits for the Set-up window and
for Place to end now), tour stop `winch_sea` (0 clashes), PC-check line and Heavy line, guide "Winch at sea" with two pictures.

**Left open.**
- One mode for the whole film; no change of mode in the middle.
- The time line made longer after Build: the rope stands still after the film's old end and nothing asks for Build. Pictures before 0 too.
- Constant tension over another deck, hook over the deck straight below it, a winch without limits, after the mending: Rough within 1 mm,
  Atlantic 4 mm, Storm up to 0.13 m (the deck itself goes ±8.2 m; the tester had seen 0.38 m). The rest was not looked for.
- Off in the film of a ship that sails: the line gives the numbers of her lying still.
- After a model update from a script the curve is back only at the next change of the scene.
- A still 3D page keeps the swing of a load as it was at that moment (also before this task).

**Beside 0833d** (clearances at sea, landed while this one waited; it had a `blender/lifting_sea.py` too, so this one is `winch_sea.py`):
*Check along the path* counts the hook as with the winch Off and says so in its row; the result is not out of date because a winch,
of this crane or of another on her deck, pays out rope; another mode asks for the check again (`test_lifting_sea_path.py`).
**For 0858e:** the load held still against the seabed or a quay while the deck moves under it is not in that clearance.

**GitHub.** Full runs: 51982064314 red – the tour held one stop more than its test allowed (`main` raised the number meanwhile), and
under that a title too long; besides, one backups check (green here) and `test_tour_clash_5.py` at its 15 minutes (as long without
this change). 51990984827 green. 51996439818 green: the third, because 0833d had landed with a
file of the same name and the settled code had to be tested.
Queued with `--as-merged`: the PC-check lines `lifting.winch_sea` and `heavy.winch_sea` differ from before the merge only in the new
module name (`lifting_sea` -> `winch_sea`) in one import line each.

**For the lead:** `main`'s docs-mode run is red since 0.2.691 (51995048644): `core/vehicles/kit.py` needs `manifold3d` as the app
starts, and the step "tooltip check, guide" of `.github/workflows/tests.yml` installs only `bpy` and `markdown`. Not from this task, not touched.

---

# 0858e – The lift's checks and the plan (brief 28 Dec, lead)

**Who:** worker · **Model:** Opus · effort High (a wrong green row is expensive and hard to see) · **Status:** done (29 Dec) · **Branch:** the session's
**Read first:** `tasks/0858/SHIP-API.md`, `RIDE-API.md` ("For 0858e"), `SETUP-API.md`; the study's section 4 and choices 9 and 10 (`tasks/0616_page/index.html`)
**Area:** `blender/lifting_path.py`, `lifting_plan.py`, `lifting_zones.py`, `core/lifting_sheet.py`, `core/lifting_drawing.py`, a new module for the ship's rows; tests, tour, PC check, guide. **Not:** the sums (`core/lifting_ship.py`: a fault there is said, mended with a test) · several cranes (0858f) · foundation tools (h)

1. **The rows C11 – C16 in 8 Lifting plan** for a crane that stands on a vessel, live at the pose of now, and at the worst moment along the path. On land nothing is added and every number stays as it is, to the last digit (test).
2. **Which sea:** the one in the scene, 600 s that count, never the film's few seconds and never the camera's cut-down ride. The plan names sea, heading and length of time. Every pose of the path against every moment of the sea is too much: find the worst pose with few and prove against a plain search over all that it is the same one.
3. **C13 and C14** from `K.active` / `K.passive`, not from drawn keys. *Check along the path* takes the winch in; its sentence `lifting_sea.WINCH` goes when that is true.
4. **A missing number is "not checked", never green,** with the button or field that brings it. The wave height of a chart must be that of the sea: say it when they differ.
5. **The plan sheet:** the six rows with their inputs, the slew range and no-go areas in the drawing from above and as DXF, the winch's mode and what the hook still moves; what is left out (`leaves_out`), the splash zone among it, in words. Never "safe".
6. It works in a timer with progress and Cancel when it takes over 0.5 s; the panel stays still.

**Independent tester (yes):** ten lifts worked out by hand from the sheet alone; tries to get a green row that should not be: chart of another wave height, ship turned, list and trim, winch numbers missing, a crane moved to another ship, a project opened again.
**Done when:** the study's Rough example comes back within 2 % in the app and on the sheet · land lifts unchanged · the time for one full check on the test crane is in the report · one green `[full run]`, `changes/0858e.md`, report, queued.

### Design (0858e)

- **`core/lifting_ship_path.py`** (new, NumPy only): `Pose` (frame, rope's top, foot, rope, hoisting, chart) and `Screen`: the numbers of `lifting_ship.work_out` for **all** poses of the path at once, over all 600 s. The ship's motion is linear in the place of the boom's tip, so one pass over the sea serves every pose. It only **picks** the worst pose of each row; what is shown always comes from `lifting_ship.work_out` + `rows` at that pose. Proof: every number of every pose against `work_out`, and the picked pose against a plain search over all poses.
- `row_of`: a `lifting.Result` as the plan's `lifting_path.Row`; `floor`: a row that may not be green, with its sentence.
- **`blender/lifting_ship_rows.py`** (new): which ship, her 600 s (`winch_sea._ride`, cached), the poses (`winch_sea._film_places`), the chart as crane use picks it but for the sea's waves, what the load stands on at both ends of the lift (`lifting_landing`). `live` (the pose shown, once it stands still), `Job` (the path, in slices), the new crane fields `sea_allowed`, `sea_daf`, `sea_stiffness`.
- **`lifting_path.py`:** the six rows go behind Clearance, on land nothing is asked. `SEES` 3 for a check at sea; the key takes the winch's numbers, the limits and the wave height in.
- **`lifting_sea.Clearance`:** the rope the winch pays out is added to the hoist's value at each second; `WINCH` goes.
- **Check along the path** runs as a timer job (progress, Cancel, Esc) on a ship; a script or a test calls `check` and gets everything at once.
- **Sheet:** a "Ship and winch" table (sea, waves, heading, 600 s, winch, numbers typed), the six rows, a list "What these rows leave out"; `lifting_drawing.Step.sectors` + layer `SECTORS`.
- **Never green when:** the chart's wave height is below the sea's (crane use too), a number is missing, the winch holds against something else than what the load stands on, the crane floats by itself, or a sailing ship's film is shorter than 600 s.

### Report (0858e, 29 Dec 2026, Opus · High; web machine, 4 cores)

**What it does now**
- 8 Lifting plan > Lift path & checks has six more rows for a crane that stands on a ship: Chart at sea, Rope lean, Winch speed, Left at the hook, Peak weight (the sums call it the weight for a moment), Load's swing. Live for the pose shown, and at the worst moment along the path, for ten minutes of the scene's sea. The line above the table names the sea, its wave height and heading.
- Every pose of the lift is worked out against every moment of the sea (up to 3,000 poses; of a longer film spread ones, then all round the worst). That turned out quick enough, so nothing has to be guessed. What is shown comes from the sums of 0858a at that pose.
- New under the crane: **Limits at sea** (Hook may move, Dynamic factor, Stiffness) and a button that takes the scene's wave height for the chart. A row without its number is grey and names the field.
- Crane use is grey instead of green when its chart is for still water or lower waves than the sea has.
- The clearance along the path takes the winch in; the sentence that it did not (`lifting_sea.WINCH`) is gone.
- Check along the path runs in a timer on a ship: share done on the button, Cancel, Esc. After Cancel the rows not looked at are grey.
- Plan sheet: part Ship and winch (sea, winch, limits, how each row came about, what it leaves out, the splash zone too); slew range and no-go areas in the plan views, PDF and DXF (layer SECTORS).
- Tour stop "A ship crane's checks", PC-check line `lifting.ship_checks`, function entry, guide part with a picture, two guide questions.

**Measured** (web machine; three small invented cranes, Rough sea, Hs 4.4 m, film of 14 s = 351 frames, 347 poses)

| | |
| --- | --- |
| One full check, winch Off / Passive / Active | 2.4 s / 6.5 s / 6.3 s |
| Rows of the pose shown, once it stands still | about 0.5 s the first time |
| A redraw with nothing changed | 3.5 ms |
| Left at the hook, Off / Passive / Active | ±1.76 m / ±0.32 m / ±0.13 m |
| The study's Rough example in the app: boom's end / Active | ±2.17 m / ±0.150 m (within 2 %) |

The study's Passive number: ±0.38 m there, ±0.41 m here, because the study left out only the first 30 s and this looks at ten whole minutes; the share taken out is 81 % against 82 % (within 2 %). Land lifts: rows, moments and message equal to `main`.

**The independent tester** (a subagent that did not write the code; 25 + 9 tests) worked ten lifts out by hand: lean, winch speed and Peak weight within 2 %, swing within 0.06 s, hook motion within 4 % (Active 12 %). It found eleven faults, all mended; five of them could give a green row that should not be:
1. The load standing on another ship's deck was said to hang free (two causes; now the app looks under the load).
2. Another ship that sails in the film was taken as lying still.
3. The hoist's speed was missing at the moment of lifting off.
4. A load on the crane's own deck with the winch on was green; now grey, with the reason.
5. The pose shown left the hoist's speed out, so it was green on a frame that was red along the path.
6. The rest: an A-frame's chart always red; a false red high in the air when the winch follows a deck; a centre of gravity moved after the check not noticed; units changed during the check; two numbers on the sheet that could not be followed.

Two faults in the sums of 0858a, mended with tests: the pull of lifting off now counts only where the load stands (`Lift.stands`), and the words "the chart holds the motion already" only when such a chart was read.

**Open**
- Load's swing is amber for ropes of about 6 to 83 m in the Rough sea, because long waves count too (0858a's open question). Left as it is; the lead or the owner decides whether that is too often.
- Grey on purpose, not worked out: a passive heave unit in the gear, a load on the own deck with the winch on, a ship that sails, the end stops' jerk, two cranes on one load (0858f has its own lines).
- With an animation of your own Peak weight stays grey along the path: only Propose steps knows what the load stands on.
- The tester left out three cases of the brief. Tried afterwards by the author: a ship with a list was a false green too (now grey, with a test); a crane moved to another ship makes the check out of date (test); a longer film with only part of the poses looked at finds the same worst ones (test). The end stop of a passive unit was not checked by hand.
- No Heavy line in the PC check: the work is capped by the number of poses.

**How it was made:** one subagent (the independent tester). Opus · High was right: the tester's five false greens show how easily this goes wrong. GitHub runs: two trial runs with real failures, all mended (a list order, a rule for timers, the tour stop's film, a test that was stricter than float32), then ONE full run, 52594632466: green at the first try (187 jobs, 64 minutes from start to end). Three groups of older lifting tests ran into the time limit on the web machine and gave no result there; the full run covers them. Merging `main` before it showed that 0928 had changed a function this task calls; git had not flagged it.

---

# 0858f – Two cranes of a ship; ship and quay (brief 28 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** (0858b, d and 0610 are on `main`) · **Branch:** the session's
**Read first:** `tasks/0609/MULTI-LIFT-API.md`, `tasks/0858/RIDE-API.md` ("For 0858f"), `SHIP-API.md`, the study's section 4 ("Two cranes of one ship")
**Area:** `core/lifting_multi.py` (adds), `core/lifting_multi_sheet.py`, `blender/lifting_multi*.py`, `ui_lifting_multi.py`, `blender/winch_sea.py` (one shared `rise`); tests, tour, PC check, guide. **Not:** `lifting_path.py`, `lifting_plan.py`, `lifting_rig.py`, `lifting_sheet.py`, `ui_lifting.py` (0803b, 0852m, 0858e work there); the rows C11 – C16 of a single crane (0858e)

**His choice 11 (★):** a ship's crane may lift together with a crane on the quay, with a clear warning.

1. **Two cranes of one ship on one load:** the lift item, the master slider and the shares stay as they are. Added for each crane: the load's extra weight for a moment and the ship's lean in its share. The load rides with the ship, both hooks over it at every picture.
2. **Winches that work against the sea:** a shared load gets **one** motion to hold against, so two winches never pull against each other. Two modes that do not go together are refused in words (today Build only says that each works by itself).
3. **Cranes on different things** (ship and quay, ship and ship): allowed. The motion between the two sides is shown as a number (± m up and down, ± m sideways) in the panel and on the sheet. Red without constant tension or active compensation against the other side; never green, because no rule for it was read at a source.
4. A vessel that sails while two cranes hold one load on different things: refused in words.
5. Test models: the app's own vessel and the cranes of `tools/make_test_deck_cranes.py`. No model of the owner's or a client's.

**Independent tester (yes, a solver):** shares and hook places against its own statics for 20 cases, list and trim among them; the ropes' lengths in every picture; a lift without a ship gives the same numbers as before.
**Done when:** a film of two cranes on one ship and one of ship and quay, hooks over the load within 5 mm, 0 clashes · tour stop, PC-check line, guide · one green `[full run]`, `changes/0858f.md`, report, queued.

### Design (0858f)

- **Side** of a crane = what moves her: a vessel (its rig) with "" / "LEVEL", or "" = stands still (quay, a crane marked Still). A lift is **on one side** (all the same) or **apart**.
- **`core/lifting_multi_sea.py`** (new, NumPy only): `Part` (ride, what it holds against, mode, winch, unit), `one_winch` / `one_unit` (the weaker of two), `agree` (words when modes do not go together), `tracks` (every hook in the world), `Between` + `between`, `between_row` (red / amber, never green), `Sea.rows` (the load for a moment, the lean in the share), `carried` (the load's poses from the real hook places: hang at sea x inverse of the hang on a still sea x the table's pose).
- **`core/lifting_multi.py`**: `Lift.sea` (None = nothing changes, to the last digit), `check` adds its rows; `planar(..., supports=False)`.
- **`blender/lifting_multi_sea.py`** (new): sides, `why`, the load's own curves on the *delta* channels of the hang empties (time drivers, as the winch's), `bake` / `again` / `after_clear` / `sync` / `slack`, the numbers for the panel and the sheet.
- **`blender/winch_sea.py`**: mates of one side share the sums (one rope top, one hook, the weaker winch) and get the same rope; `set_mode` sets them together; `state` says what does not go together. It drives the new module (same handler, same timer).
- **`vessel_motion._layout` / `vessel_sail.layout`**: the load of a lift that is apart goes with no vessel.
- While the load still stands on something that moves otherwise than what the winches hold against, they wait; they take up the motion over 4 s once it hangs.

### Report (0858f, 28 Dec 2026, Opus · Medium; web machine, 4 cores)

**What it does now**
- Two cranes of one ship lift one load at sea: the load rides with her, both winches work as one (the weaker numbers of the two). Picking a mode under one crane sets the other. Two modes that do not go together, or a winch that cannot work along, are refused in words.
- A ship's crane with a crane on a quay, or cranes of two ships: allowed. The line under the shares, the window, Check and the plan sheet say how far the hooks move against each other, up and down and sideways. Red without a winch that holds against the other side; never green.
- Check adds a line per crane: the ship's lean in its share and the extra weight for a moment (amber, never green).
- A vessel that sails while a crane that does not go along holds the same load, and a crane on something that floats by itself: refused in words.
- Tour stop "Ship's and quay crane, one load", PC-check line `lifting.multi_sea` (both films), function entry, guide section with a picture, two guide questions.

**Measured** (made-up beam of 2.4 t on two of the test cranes, Rough sea, 25 pictures a second)

| | Hooks off their place over the load |
| --- | --- |
| Two cranes on one ship, Active / Off, every second picture of the film | ≤ 0.3 mm / ≤ 0.1 mm |
| Ship and quay, Active / Off, every picture in which the load hangs | ≤ 0.8 mm / ≤ 0.9 mm |
| Two ships of the list, Tension / Off, every picture in which the load hangs | ≤ 1.2 mm / ≤ 0.9 mm |
| Three cranes, two of them on the ship (independent tester's scene, after the repair) | under the 5 mm asked for |

Ship and quay in that sea: ± 1.56 m up and down and ± 0.44 m sideways against each other; the winch on Active leaves ± 0.12 m. Clash check: 0 in the tour film, in the film on one ship and in ship and quay with the winch Off. The step for the loads and winches makes Build of 376 pictures 0.3 – 0.8 s in all. A lift with no ship: Check, sheet words and matrices equal to `main` to the last digit.

**The independent tester** (a subagent that did not write the code; 70 tests in 4 files) checked 22 cases against its own statics: shares within 16 kg of 8,000, lift points within 4 mm. It found eight faults. Seven are mended, each with a test that failed before:
1. Build stopped with vessels of the list.
2. Build stopped, or a hook hung 1 m off, when one of two winches could not work.
3. A second lift with the same cranes kept the winches still.
4. The sea switched off after Build with all winches Off did not ask for a new Build.
5. Legs up to 34 mm off around pick-up with three cranes.
6. A refused mode still changed the other crane.
7. Words that led nowhere for a crane kept level.

The eighth is left as it is: see the first line below.

**Left open / limits**
- Ship and quay: at pick-up the load goes sideways to where the hooks are within a few pictures (up to 34 mm a picture in the 12 s film on Active, 10 mm in a 40 s film; Off up to 116 mm up and down). A slower lift-off makes it smaller.
- While the load still stands, a hook may leave it by as much as the two sides move. The jerk at pick-up and the load's own swing between two ropes are not worked out.
- The web 3D page shows a load of two sides as on a still sea.
- With vessel motion switched on and off again, Check differs from before in the last digits (C1 radius 6.689 against 6.692 m); not traced.
- Three cranes or lift points beside the centre of gravity: a move of the slider while posing takes 0.4 – 0.9 s (two ships of the list; about 2 s before the repair).
- Not tested: an upend at sea in Blender (only in the sums), Tension from a listed vessel against a quay, and anything on the owner's PC.
- Older than this task: Propose pressed while the ship leans turns the drawn shackle about 86° round its leg (the same on `main`).

**Model and effort:** Medium did the panel, tour and guide well; for a solver with vessels, High would fit the table, and the tester was needed. **Subagents:** one, the tester. **Runs:** two lane runs (the first stopped by a newer push, the second red only on one guide-search question) and three `[full run]`s. The first (52342638766) was red for two faults of this task: the tour stop's title was longer than 32 characters, and a line in the new module looked like a NumPy array put straight into a Blender property (it is a plain dictionary; written otherwise now). It also had one piece hanging in GitHub's checkout, and `test_vehicle_combos_break::test_a_truck_and_trailer_beside_three_other_vehicles` over its 120 s twice (11 s here on the branch and on `main`; 77 s in a green run; 0859i met it too): that limit counts Blender's start and the set-up on a busy machine and is 300 s now; the test's own guard against a hang (6 s after the set-up) is as it was. The second (52354817683) had no failed test, but two pieces stopped at GitHub's 15 minutes (a checkout; `test_site_thor_loop_8`, 257 s here against 262 s on `main`); meanwhile `main` had moved and `tests/test_tour.py` conflicted in one line, which is settled by hand and so asked for a third. The third (52359507814) is green at the first try. Queued with `--as-merged`: the titles of the tour set and stop `multi_sea` were shortened on purpose in the merge commit; nothing of another task was lost.

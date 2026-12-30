# 0844 – The sea, the wake and sailing vessels on the 3D page (0407, 0844a, b)

**Started by:** owner, 22 Dec 2026 (0597 picks: group G, **"able to toggle off"**) and 29 Nov (0396 pick S7)
**Private vessel:** no.

| Part | Title | Starts |
| --- | --- | --- |
| **0407** | The page draws the app's sea | **done** 22 Dec (report below) |
| **0844a** | The wake on the page, with its switches | after 0838b |
| **0844b** | Sailing vessels and floating things on the page | after 0844a, 0839b, 0840b |

## Off means off (the owner's note; for every part)

| Where | What |
| --- | --- |
| **At Export…** | ticks "Wake" and "Sailing vessels", shown only when the project has them. Off: nothing of it is in the file |
| **On the page** | a button "Wake" beside the Sea button. Off: the page works no harder than one without a wake, and the visitor's choice stays while the page is open |
| **Sailing vessels off** | the ship stands at the place of the page's opening view, on the waves, as on today's page |

A page without a sea stays byte for byte as it is. Test all of it in a real browser: file size, frame time on and off, no script error.

---

# 0407 – The page draws the app's sea

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done 22 Dec 2026 · **Branch:** `claude/optimistic-goodall-iwiqaz`
**Area:** `core/web3d_env.py`, `blender/web3d_env.py`, `web/fr_math.js`, `web/fr_page.js` (the sea), the page's format number + 1, tests, guide
**Read:** 0396's report, part E and pick S7 · `tasks/0401-sea-one-description.md`, hand-over S7

1. **Today** the page draws 16 waves of the old sea in deep water. Now all 64 of the drawn `Spec`, each with its own period, the sharp crests, the type's colours and white caps, with the height equal to the app's within 1 cm at 1,000 points and moments; `fr_math.js` and Python are twins: one test for both.
2. The ship moves as in the app since 0403.
3. **The detail loop** (about 2 MB, 0404's tiles): loaded only on bigger screens, after the page is usable; a phone keeps the plain ripples. A tick at Export… to leave it out.
4. Fewer waves drawn when the machine is slow, chosen by itself; the ship's motion never changes with it.
5. Under water, cut-away, seabed, weather and the Film button keep working.
6. Pages for phone (390 px) and PC (1280 px): pictures beside the app's; frame time before and after in the browser test, named as a software drawing, not a phone.
7. A project with an old Custom sea exports as before.

## Report – 0407 (22 Dec 2026)

**Result.** The 3D page of a project with an ocean type draws that type's own sea: all 64 waves with their own periods,
sharp crests, colours and white caps. The ship on it moves as in the app.

| What | Measured (web machine, 4 cores, no graphics card) |
| --- | --- |
| Height, Python and the page's JavaScript against `Drawn`, all 11 types, 1,000 points and moments | under 1 cm |
| Height against the sea the app really draws (Storm, five moments; PC check) | 0.3 mm |
| Page size, test crane, small textures: Calm · Harbour · North Sea | 1.33 · 1.36 · 2.53 MB (fine waves ~1.15 MB of it; the brief guessed ~2) |
| Software drawing, phone size (**not a phone**): Calm of before → North Sea | 5.4 → 4.0 pictures/s |
| Software drawing, 1280 x 800 (**not a real PC's speed**): before → now · without fine waves | 1.6 → 0.8 · 1.0 pictures/s |
| Pages without a sea and with an old Custom sea (4 pages, dry and rain) | byte for byte as before |

**What changed**
- New `core/web3d_sea.py` and its twin `web/fr_sea.js`; one test runs both. Lines marked `// [sea]` in `fr_page.js` go only
  into a page with such a sea. Page format 2 for those pages only; every other page stays format 1 (`docs/OUTPUT-FORMATS.md`).
- Fine waves: only on bigger screens, switched on after the page is usable; tick "Fine waves" at Export….
- A slow machine draws fewer waves by itself (64 → 16); the ship's motion does not change with it.
- 5 Scene & Render > Web 3D model > Surroundings on the page: Waves = Project's / Calm / Rough.
- Found on the way: the ship on the page sat 0.22 m lower than in the app in a storm on an ocean type. Fixed for these pages.
- Function `web.sea_type`, tour stop `web3d_sea`, PC-check line `web3d.sea`, guide section "Your own sea on the page".

**Pictures** (page left, app right): `img/0407_pc_page_left_app_right.jpg` (North Sea, Storm), `img/0407_phone_page_left_app_right.jpg`.

**Tested.** The new tests, the tour stops and the PC-check lines of the page here; under water, cut-away, seabed, weather and
the Film with their own tests. GitHub: two `[full run]`s. The first (51195206527) was red on two faults of
this task: the tour stop's title was too long, and the workshop page's test did not know the new `// [sea]` lines. The
second (51203002490) was green after one re-run of piece r26: `crashstart`, red in both runs, is task 0832's (a fixed
9 s wait on slow runners; 16 of 16 on the web machine with this task's code).

**Open points**
- The page is not the app's picture: no foam along the hull and no mirror image of the machine in the water (never there
  before either). The page's fine waves look rougher than the app's sea without its own fine detail.
- With surroundings on **Simple** the app's sea is a flat sheet with painted waves; the page draws the real waves all the same.
- **Not from this task:** `test_web3d_film_blender.py::test_the_page_shows_blenders_camera` fails on a machine with a
  browser, on the commit before this task too (the page's camera 1.0 degree off at frame 13, limit 0.05; longer waiting does not help).
  GitHub does not see it: its Linux runners skip that test. The page's view also sits a little higher than the app's in the
  pictures above; whether that is the same thing was not looked into. Worth a small task.
- Speed on a real phone and on the owner's PC: not measured.
- No independent checker ran; the second AI's review after the merge is the check.

**Model and effort:** Opus · Medium – right.

# 0844a – The wake on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** new `core/web3d_wake.py`, `blender/web3d_wake.py`, `web/fr_wake.js` (goes only into a page that needs it), `fr_page.js` (the hook, the button), Export…'s ticks

`tasks/0597/wake/NOTES.md` section 8 and `tasks/0838/WAKE-API.md`: the map as one picture of 512 points, 32-bit, the formulas in the page; a straight course needs no picture. White, turquoise, calm lane, waves along the curve, the narrow V. Not the rooster tail's shape and spray. At most 0.5 MB more. The switches above. Plays in the Film.

## Report – 0844a (25 Dec 2026)

**Result.** The 3D page shows the water behind the vessel as the project does: white, turquoise, the calm lane, her waves along
the curve and the narrow V. A film in which she stops or changes speed plays the same trail. Export… has a tick **Wake** (only when the
project's water shows one), the page a button **Wake** beside **Sea**.

| What | Measured (web machine, 4 cores, no graphics card) |
| --- | --- |
| The page's shader against `core/wake.fields`, straight, stop and loop, in a real browser | on 97 % of the places: white, turquoise and calm lane within 0.0004, the V within 0.00004 |
| Largest single difference | 0.89, only in the film with a stop, at places where she lay still |
| Bigger page: one course at one speed · a 20 s film with a stop | 27 kB · 37 kB (limit 0.5 MB; the picture itself may be at most 0.3 MB) |
| Software drawing, 640 x 420 (**not a real PC's speed**; about 20 pictures counted): wake on · switched off · page without | 2.0 · 2.5 · 2.5 pictures/s |
| Script errors in the browser | none |

**What changed**
- New `core/web3d_wake.py`, `blender/web3d_wake.py`, `web/fr_wake.js` (notes: `tasks/layout/0844a.md`). The film's picture holds only
  the distance to her way and the way sailed there, at most 512 points a side; the formulas and all their numbers are in the page.
- Off means off: unticked, nothing of it is in the file (tested); switched off on the page, the water runs the program of a page
  without a wake; the choice stays while the page is open. A page without a wake is byte for byte as before.
- Function `web.wake`, tour stop `web3d_wake`, PC-check line `web3d.wake`, guide section "The wake on the page", format note
  (no new format number: a page reader that does not know the wake draws the same sea without it).

**Looked at:** the page beside the app's render (North Sea still, Custom sea in the film): trail, V and colours match; the tick in
the real app's panel. No pictures kept.

**Tested.** Own tests (13), the page's, function, tour and PC-check tests here; GitHub: two `[full run]`s. The first (51797249306) was red on
one fault of this task – the workshop page's test did not know the new `// [wake]` lines – and on a piece stopped at 15 minutes in
`test_turntable_video_in_the_queue`, which waited for its render (35 s on the web machine; it passed in the next run). The second
(51799624753, commit 9fd57d6b6) is green after one re-run of piece 77, whose runner had hung on `git fetch` before any test.

**Open points**
- Not on the page: the hump and spray behind a fast boat, the thrusters' jets, foam along the hull.
- A vessel that sails along a line of her own has no wake on the page yet: she lies still there until 0844b.
- Speed on a PC with a graphics card and on a phone: not measured.
- No independent checker ran; the second AI's review after the merge is the check.

**Model and effort:** Opus · Medium – right.

# 0844b – Sailing vessels and floating things on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/amazing-cannon-99k2q8`
**Area:** `blender/web3d.py` (the motion), `fr_page.js`, Export…'s tick

The keys of 0839 and 0840 go along, thinned. The view can stay where it is or go with the ship: a small choice on the page. Slices, the measuring tool and clicking a part work on a ship that sails. The switches above.

## Report – 0844b (26 Dec 2026)

**What changed**
- 5 Scene & Render > Web 3D model > Surroundings on the page: the tick **Sailing vessels** (**Floating things** when nothing sails),
  only when the project has them and Vessel motion is on; it needs Sea, Vessel motion and Animation. Off = nothing of it in the file.
- On the page every vessel goes her line, heels and pitches on the waves she met in the app, what stands on her goes along; a
  floating thing drifts from the moment it is let go. Hoses and cables to a sailing ship and a film camera that rides on her go along.
- In the page's settings: **The view** – Goes with a vessel / Stays where it is (starts with the main vessel) – and the switch
  **Sailing vessels**: off, every vessel lies where she was put, on the waves. The Film always shows them sailing.
- Clicking a part, measuring and slices work on a vessel under way.
- With it: PC-check line `web3d.sail`, tour stop `web3d_sail`, function entry, guide section "Vessels that sail and things that float
  on the page", notes in `tasks/layout/0844b.md`.

**Measured** (web machine, 4 cores, no graphics card)
- Places against the app: two ships within 1 mm at nine moments of a 12-second film; the four floating things of the float model within
  1.5 mm; a hose on a sailing ship within 0.6 mm at its fittings; the film's camera within the film's usual limit (23 mm on a
  scene 170 m wide).
- File: 40 kB more for two vessels and 20 s, 34 kB for a boat and three containers.
- Speed (software drawing, 640 x 420, Phone quality): 3.9 pictures a second sailing, 3.9 switched off, 3.9 in a page without.
- Pages without vessels that sail: the 16 kinds of page compared with the code before are the same byte for byte.
- In a real browser (Chromium): no script error; view, switches, Film, click, measure points and slice at two moments.

**A fault found on the way:** lines meant for a page with a riding hose *and* a sailing vessel stayed in pages without one and stopped
them. Fixed before the first push; the pages' own tests and the new ones hold it.

**Runs:** one `[full run]` (51955233131, commit 955d3b9), green after one re-run of a single piece: `test_library_keep.py::test_mine_has_the_two_folders`, which
this task does not touch, was red once (31 of 31 green three times on the web machine; the same failure as in 0883b on 25 Dec). It has now
hit two tasks: worth a small fix.

**Open points**
- No wake along a sailing vessel's line yet: the app itself draws none until 0839d. The page takes it along by itself then.
- With the page's own Calm or Rough sea instead of the project's ocean type the vessels still ride the project's waves.
- While vessels sail the sea stops with a paused film; it also stands still while a motion slider is moved.
- With Vessel motion off in the project, floating things move on the page as before, without a switch of their own.
- `test_web3d_film_blender.py::test_the_page_shows_blenders_camera` fails on a machine with a browser, also without this task (the
  camera is 1° off at frame 13); GitHub skips it, it has no browser there. Not looked into.
- Speed on a PC with a graphics card and on a phone: not measured. No independent checker ran; the second AI's review after the
  merge is the check.

**Model and effort:** Opus · Medium – right; long, because three clocks (film, sea, sliders) had to be told apart.

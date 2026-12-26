# 0916 – Test drive: a vehicle on a drive ground with one click (0916a, b)

**From the owner, 26 Dec 2026:** he wants to try driving with his game controller: "spawn in a vehicle + terrain". Today the way there is long: a tour stop with a small trolley, or a vehicle of one's own set up by hand on a terrain made by hand. **And the wheels stand still while one drives:** `drive_live.py` moves the vehicle as one block; wheels, steering and springs come only in the film after Build.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | The drive ground and the button | Opus · Medium | **now** |
| **b** | Wheels, steering and springs move while you drive | Opus · High | **now**, beside a |

One owner per file: **a** never touches `drive_live.py`, `ops_drive_live.py`; **b** never touches a's new files. Neither touches `core/vehicles/` or `blender/vehicles.py` (0915 runs there), nor the trailers' files of 0884c.

---

# 0916a – The drive ground and the button

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, queued for the merge train · **Branch:** `claude/quirky-einstein-wk8thx`
**Area:** new `blender/test_drive.py`, `ops_test_drive.py`; one row in 4 Motion > Drive along a path and one on Fresing Settings > Controllers; tests, a real-app test, tour stop, PC check, guide (beside `088-drive-controller.md`)

1. **Test drive…** opens a small window: a picture per vehicle and per ground, the blue **Start driving**. One click later one sits at the wheel: vehicle on the ground, view behind it, keys and controller live. The open project is asked about first (save / don't / cancel), as the tour does; the test drive is a new, unsaved project.
2. **Vehicles, only what is on `main`:** the test car, the test truck, the AT-40 crane ready for the road, a tracked machine, the trolley. Made through their presets, never set up by hand here. The list is found by name, so that the vehicles of 0915 and a truck with trailer (0884c) join with one line each.
3. **Grounds:** *Drive ground*, about 200 × 200 m: asphalt with a painted figure of eight and a parking bay between cones; a gravel road up and over a hill; a ramp and the plank deck; a wavy field; a side slope. *Flat yard* for a slow PC. Invented, made in code or with the terrain maker, looks from the app's own library, a calm daylight.
4. **Change the vehicle** and **Back to the start** without going through the window again. When a drive is kept: **Add to animation** and **Build & play** work as always.
5. **Quick:** ready to drive within about 10 s on the web machine, the ground light enough for a smooth picture; measured, and said that his PC is not measured.
6. Works with the keys alone. No controller plugged in: one grey line says so, nothing is refused.

**Done when:** each vehicle starts on each ground, stands on its wheels and drives 50 m with made-up keys and the made-up controller of 0846e, nothing sinks in or floats · a real-app test from the button to Enter · **a clip or five pictures for the owner's OK ("WAITING FOR YOU:")** · one green `[full run]`, `changes/0916a.md`, report with numbered steps for his try with a real controller, queued.

## Report of 0916a (26 Dec 2026)

**Built.** 4 Motion > Drive along a path > **Test drive…** (also Settings > Controllers): five vehicles and two grounds with pictures, blue
**Start driving**. The open project is asked about; then a new project opens and one sits at the wheel. **V** = another vehicle, **H** = back
to the start, both also as buttons in the panel. A new vehicle joins with one line (`TEST_VEHICLES`, `tasks/layout/0916a.md`).

**Tested (4-core web machine, no graphics card):**
- Every vehicle on both grounds: stands within 10 mm of the ground, 25 m with made-up keys and 25 m with the made-up controller, the lane
  stays flat to the end, then it stands at its start again. The car also over the plank deck and along the side slope (8.5°), kept, built.
- Real app, 21 checks: the window, Cancel, Start driving, keys, H, a controller, Enter, Add to animation, Build & play, back to the start, V,
  the crane, Esc, the Settings page. The test of Drive it yourself (37 checks) passes unchanged.
- PC check line, tour set "Test drive" (built and checked), guide section, function entry.

**Measured there:** from the answer to the question until one can drive, in the real app: car 6.6–7.0 s, crane 9.9–10.3 s. The very first time ever
the car's model is read, before the app has its copy, it took 17.8 s. One step of the drive takes 0.25–0.32 ms for every vehicle (4 ms with the
view in the real app). **How smooth the picture is was not measured:** this machine draws without a graphics card, about 2 pictures a second.
**His PC is not measured.**

**Found in the real app only:** the drive never began, though every test had passed (a place in Blender's memory that is empty right after a
new project). Repaired; notes in `tasks/layout/0916a.md`.

**Known / open:**
- The wheels stand still while one drives: 0916b.
- The crane and the machine on tracks are drawn as the simple stand-in of 0846d while they move.
- "Save" in the question was not pressed in the test: it is the app's own question, as for opening a project.
- 0915's vehicles and 0884c's truck with trailer are not in the list yet: one line each in their tasks.

**The owner's OK** on the pictures (26 Dec): "Looks ok. Later also addmore detailed terrain and testing grounds."
Pictures: `tasks/img/0916a_car.jpg`, `_truck`, `_crane`, `_tracks`, `_trolley`, driven there with made-up keys and rendered.

**For the lead – his wish for later:** more detailed terrain and more testing grounds (no task yet). A new ground = one entry in `GROUNDS`
of `blender/test_drive.py`, its numbers beside those of `core/drive_ground.py`, and a picture `data/test_drive/<key>.png`.

**Try it with a real controller (after the update):**
1. Plug the controller in. Open Fresing Render.
2. Open **4 Motion**, then **Drive along a path**, and press **Test drive…**. The grey line at the bottom of the window names your controller.
3. Click **Test car** and **Drive ground**, press **Start driving**. If you are asked about your project: **Save** or **Don't save**.
4. After some seconds the car stands before you, seen from behind. Pull the right trigger: it drives. The left stick steers, the left trigger brakes.
5. Drive the eight, then into the bay between the cones, over the plank deck, up the gravel road.
6. Press **H**: back at the start. Press **V** and click **AT-40 crane**: the crane stands on the same ground.
7. Press **Enter** to keep a drive, then **Add to animation** and **Build & play**: it plays as you drove it.
8. Tell the lead: is the picture smooth, does it steer too hard or too softly, how many seconds from Start driving to the wheel.

**Queued with `--as-merged`:** in `tests/data/compat/fields.json` the key `fr_kind` no longer names `blender/boats.py`. `main`'s list was out of
date there: that file (the same bytes on both sides) does not hold the key, and `compat_fields.py --record` takes it out. No setting is lost.
The new tour set has no line of its own in `tests/data/tour_set_seconds.json` yet (built in 4 s on the web machine).

**Model and effort:** Opus · Medium: right. **Full runs:** three (the third, 51979550095, after his OK: `main` had changed a test beside ours, and the tour's limit of 320 stops had to go up to 340, as in 0916b; green after two machines that hung while fetching the code were run again). The first (51958120568) was red for the tour stop's title, longer than the panel allows: repaired; two pieces ran out of time there (one planned too short, mended on `main`). The second (51961855539) is green after one machine that hung while fetching the code was run again.

---

# 0916b – Wheels, steering and springs move while you drive

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** the session's
**Area:** `blender/drive_live.py`, `ops_drive_live.py`, additive in `vehicle_drive.py`; tests, tour, PC check, guide. Read first: reports 0846d, 0847c, 0847g, `tasks/0847/RIG-API.md`, `tasks/0846/APP-API.md`

1. **While driving,** a vehicle on its wheels rolls, steers (each front wheel its own angle, the steering wheel too), and every wheel follows the ground; the body leans, dips and swings as in the film. The same sums as Build, not a second set.
2. **The film stays what was driven:** the kept take after Build equals what was seen, wheels within 5 mm and 1°.
3. **Crab and all-axle steering** as set up. Tracked machines: their tracks run too, if it is cheap; else say it.
4. **A big model** (the stand-in): its wheels turn when they are among the drawn parts; else nothing changes.
5. **Speed:** at most 3 ms a picture more for the test truck, alone and beside 11,500 parts, measured. Nothing is keyed or made while driving; joints only through `joints.set_value` or a way that costs less and leaves the same end state.
6. Esc, Enter, Backspace (5 s back), undo, saving, a controller pulled out: the wheels stand afterwards as before the drive or as the take says.

**An independent tester** drives with random keys and compares live against Build at 200 moments, on the flat, over the plank deck and on a slope.
**Done when:** the above for car, truck and all-terrain crane · a clip for the owner's OK · one green `[full run]`, `changes/0916b.md`, report, queued.

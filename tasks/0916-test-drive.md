# 0916 – Test drive: a vehicle on a drive ground with one click (0916a, b)

**From the owner, 26 Dec 2026:** he wants to try driving with his game controller: "spawn in a vehicle + terrain". Today the way there is long: a tour stop with a small trolley, or a vehicle of one's own set up by hand on a terrain made by hand. **And the wheels stand still while one drives:** `drive_live.py` moves the vehicle as one block; wheels, steering and springs come only in the film after Build.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | The drive ground and the button | Opus · Medium | **now** |
| **b** | Wheels, steering and springs move while you drive | Opus · High | **now**, beside a |

One owner per file: **a** never touches `drive_live.py`, `ops_drive_live.py`; **b** never touches a's new files. Neither touches `core/vehicles/` or `blender/vehicles.py` (0915 runs there), nor the trailers' files of 0884c.

---

# 0916a – The drive ground and the button

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** new `blender/test_drive.py`, `ops_test_drive.py`; one row in 4 Motion > Drive along a path and one on Fresing Settings > Controllers; tests, a real-app test, tour stop, PC check, guide (beside `088-drive-controller.md`)

1. **Test drive…** opens a small window: a picture per vehicle and per ground, the blue **Start driving**. One click later one sits at the wheel: vehicle on the ground, view behind it, keys and controller live. The open project is asked about first (save / don't / cancel), as the tour does; the test drive is a new, unsaved project.
2. **Vehicles, only what is on `main`:** the test car, the test truck, the AT-40 crane ready for the road, a tracked machine, the trolley. Made through their presets, never set up by hand here. The list is found by name, so that the vehicles of 0915 and a truck with trailer (0884c) join with one line each.
3. **Grounds:** *Drive ground*, about 200 × 200 m: asphalt with a painted figure of eight and a parking bay between cones; a gravel road up and over a hill; a ramp and the plank deck; a wavy field; a side slope. *Flat yard* for a slow PC. Invented, made in code or with the terrain maker, looks from the app's own library, a calm daylight.
4. **Change the vehicle** and **Back to the start** without going through the window again. When a drive is kept: **Add to animation** and **Build & play** work as always.
5. **Quick:** ready to drive within about 10 s on the web machine, the ground light enough for a smooth picture; measured, and said that his PC is not measured.
6. Works with the keys alone. No controller plugged in: one grey line says so, nothing is refused.

**Done when:** each vehicle starts on each ground, stands on its wheels and drives 50 m with made-up keys and the made-up controller of 0846e, nothing sinks in or floats · a real-app test from the button to Enter · **a clip or five pictures for the owner's OK ("WAITING FOR YOU:")** · one green `[full run]`, `changes/0916a.md`, report with numbered steps for his try with a real controller, queued.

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

## Report 0916b (26 Dec 2026)

**What changed.** A vehicle on its wheels moves while somebody drives it, as it does in the film: every wheel rolls and follows the ground, each front wheel
steers with its own angle, the steering wheel goes along, the body leans, dips and swings. A crane with crab steering turns all its axles. The tracks of a machine
on track sets run (they cost nothing extra); how its sets tilt over a bump stays Build's, because it is worked out over the whole way. Wheels turned over while it
stands are kept in the take, so the film shows them. The stand-in of a big machine turns its wheels too. Tyres that squash (0847e) stand and roll the same; the flat
is drawn after Build only.

**How.** The sums are Build's: `core/vehicle_live.py` carries the same springs and the same rolling on from picture to picture
(notes: `tasks/layout/0916b.md`). Nothing is keyed or made while driving.

**Live against the film**, wheels, read from Blender's own places (web machine):

| | flat | slope 9 % | plank deck |
| --- | --- | --- | --- |
| car | 1.2 mm · 0.5° | 2.2 mm · 0.5° | 2.7 mm · 0.4° |
| truck | 1.5 mm · 0.1° | 2.3 mm · 0.2° | 0.9 mm · 0.1° |
| all-terrain crane, road | 1.5 mm · 0.1° | 1.8 mm · 0.1° | 1.4 mm · 0.1° |
| all-terrain crane, crab | 1.5 mm · 0.1° | 1.4 mm · 0.1° | 1.4 mm · 0.1° |

@@TESTER@@

@@SPEED@@

**Clip for the owner's OK:** `tasks/0916/live_clip.mp4` – left while driving, right the film after Build.

@@REST@@

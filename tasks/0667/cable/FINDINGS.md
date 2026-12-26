# 0667 – cable-lay merges (reviewed by the worker session)

Merges: **0532b** a lay line drawn with plain clicks (0.2.403), **0551h** joint arrows keep their angle + one bend-radius
field (0.2.436), **0532c** tensioners grip the cable (0.2.477), **0535** lesson "Lay vessel" (0.2.523). Measured on the
4-core web machine, Blender 5.2.3 as a Python module (the venv's `bpy`), the test lay line `tests/data/test_lay.step`.

#### 0532c tensioners grip the cable (0.2.477)
1. **W** `blender/grips.py` (`_cable_edited` → the grips close again) with `paths_sea.solve`: once the cable grips, a
   change of its **Water depth** leaves the touch-down off the typed **Layback** for good – typed 30 m at 40 m of water
   shows 29.633 m, 39 m at 50 m shows 38.652 m, and back at 20 m a typed 26 m stays 25.895 m; typing the layback
   again moves it 1 mm per try. The same line without grips, or made fresh at 40 m with grips, gives the typed layback
   to 1 µm. The top tension follows the wrong layback (7.62 instead of 7.66 kN). Proven (`proofs/layback_typed.py`
   with and without `--tracks`, `proofs/layback_fresh.py`). Likely cause (not traced): the sea end is solved before the
   pads close on the edit and is not solved again from the new hang-off.

Checked and fine: the grips' tension shares (`core/grip.tension_steps`: 2.00 → 4.06 → 6.12 kN with back tension 2 kN
and two grips, even steps, as the owner's answer 2 says); GRIP is the enum's last item (4); `back_tension` is shown in
the user's force unit (`props.py:7272`); a model update keeps the grips (`tests/test_grips.py::test_a_model_update_keeps_the_grips`).

#### 0535 lesson "Lay vessel" (0.2.523)
1. **K / W (documented by the author)** `blender/lessons/lay.py`: step 7 is Build & play, step 8 makes the camera
   "Touch-down". Build remembers the camera of the FIRST Build (CLAUDE.md section 8), so after Save → Open → Build the
   lesson's touch-down camera is replaced by the import's camera; the report and the guide tell the user to pick
   Touch-down again. A lesson should not teach an order the app undoes: make the camera before Build (swap steps 7 and
   8) or let the camera step clear the remembered camera. Reading + the task's own report.

Checked and fine: the lesson's model is a byte copy in both places (test); the lesson's numbers (layback 30.00 m, top
6.12 kN) are the catenary's (below).

#### 0532b lay line with plain clicks (0.2.403)
Checked and fine: the sea numbers against the hand catenary (below); the whole-scene updates per drawn cable were halved
(6 → 3, 10 → 5, the author's count) – still 7.2–7.5 s for a cable drawn beside the 11,228-part stress model, the
known cost of a pose of the model, not new.

#### 0551h joint arrows + one MBR field (0.2.436)
1. **K (open since 0551h)** `props.py` `FRCable.mbr` / `mbr_m`: "0" still means two things – no bend check for a cable
   on deck, 10 × Ø for a sea cable. The task left it for the lead / owner (making it 10 × Ø everywhere failed 27 tests
   and would add warnings to old projects). → a question for the owner below. Reading.

### Hand calculations – the sea end's numbers

A catenary from the touch-down (slope 0) up to the hang-off: H = a·w·g, top = H + w·g·h, layback x = a·acosh(1 + h/a)
(w = weight in water, h = the hang-off's height over the cable's middle on the seabed). `proofs/lay_numbers.py`.

| Case | App | Hand | |
| --- | --- | --- | --- |
| Lay line, 20 m of water, layback 30 m, Ø120 → w 13.68 kg/m (38 kg/m × (0.12/0.2)²) | h 22.965 m, bottom 3.038 kN, top 6.120 kN, layback 30.000 m | (top − bottom)/(w g) = 22.965 m; a acosh(1 + h/a) = 30.000 m | agrees |
| Same line with its grips, 40 m, layback 45 m, typed 30 kg/m | bottom 8.457, top 21.019 kN, layback 44.839 m* | H + w g h = 21.019 kN; a acosh(1 + h/a) = 44.839 m | formulas agree (*typed 45 m: see 0532c #1) |
| Lay line, 20 m – the 2.99 m of cable above the water | top 6.12 kN | at its dry weight (13.68 + 1025·π/4·0.12² = 25.27 kg/m) above the water: 6.46 kN | **app 5.3 % low** |

2. **W (older than this range, shown by the lesson)** `core/catenary.tensions` / `paths_sea`: the whole hanging cable is
   weighed at its weight **in water**, also the part between the chute and the water (3 m on the test line). The top
   tension the panel, the labels (`{top}`) and the lesson print is 5.3 % low here; for a chute 8 m above the water it is
   ~1.1 kN low. Fix: the part above the waterline at the dry weight (wet + displaced water), or say "in water" in the
   label. Proven (`proofs/lay_numbers.py`).

### Fix rows
| Fix | Files | Findings | Model · effort |
| --- | --- | --- | --- |
| Sea end after a grip edit + the part above water | `blender/grips.py`, `blender/paths_sea.py`, `core/catenary.py` (`tensions`), `tests/test_grips.py`, `tests/test_paths_sea*.py` | 0532c #1, catenary #2 | Opus · Medium |
| Lesson camera order | `blender/lessons/lay.py`, `blender/tour_sets/lay.py`, `tests/test_lesson_lay.py`, guide 030-learn.md | 0535 #1 | Sonnet · Medium |

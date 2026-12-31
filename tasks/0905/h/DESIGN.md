# 0905h – design: a metro and a tram one can stand in, and what drives them

**The level.** "Inside" is the level **Full** that the trucks brought (1017a): `v.full` is True and `v.close` / `v.near` are True as well. Never in the
distances; a car shows it when it is asked for (its `quality`) or when the film's camera stands in it. `train_frame.BUDGET.full` = its limits:
body 1,500,000 · head 420,000 · bogie 200,000 · set 45,000 · thing 60,000 triangles. Module says `full=True` and draws behind `if v.full:`.
What the other four distances draw stays as it was, except where a fault of the reading is mended (then small, inside the old limits).

**Who owns which file**

| Part | Files |
| --- | --- |
| Saloon (session) | `train_frame.py`, `_look.py`, `body_metro.py`, `body_tram.py`, `body_car.py`, `_city.py`, `inside_city.py`, `saloon/__init__.py`, `_room.py`, `floor.py`, `walls.py`, `roof.py`, `seats.py`, `posts.py`, `doors.py`, `signs.py`; the app (`ops_train_page.py`, `ahead.py`, …); page, texts, `TASKS.md` |
| Drive (helper 1) | `gear_city.py`, `gear_coach.py` (only what the metro uses, coaches keep their shape), new `gear_parts.py`, `train_space.py`, `roof_city.py`, `roof_loco.py`, `tests/test_city_drive.py`; faults 1, 2, 5, 6, 7 (spring tops, guard), 8, 9 (pull rod), 10, 11, 14 |
| Materials, people, cab, passage (helper 2) | `core/vehicles/looks/saloon.py`, new `blender/vehicle_room.py` + its hook in `blender/vehicles.py` `material()`, `saloon/people.py`, `saloon/cab.py`, `desk_city.py`, `cab_*.py`, `end_gangway.py`, `tests/test_city_cab.py`; faults 12, 15 |

**Looks of the inside** (`looks/saloon.py`; the shader by kind in `blender/vehicle_room.py`; place = the attribute "rest", so patterns are true to size;
new → worn by the vehicle's own dirt and age sliders; they hold at 0.5 m):
`room_wall` light laminate · `room_panel` white glass-fibre panel · `room_dark` dark grey plastic · `room_floor` grey sheet floor with flecks · `room_lino` brown-grey ribbed
floor of the old tram · `room_grit` yellow gritty edge at doors and steps · `room_cloth` woven pile, blue with a small pattern · `room_cloth_b` the same in red-brown ·
`room_shell` grey seat shell · `room_steel` brushed stainless, dull where hands go (1.0 – 1.8 over the floor is not known: use noise) · `room_yellow`, `room_red`, `room_blue` powder-coated posts ·
`room_rubber` · `room_alu` anodised · `room_pane` clear glass or polycarbonate with fine scratches and smears, seen from both sides (as "pane") · `room_paper` printed sheet, white ·
`room_ink` print, near black · `room_wood` wood laminate · `room_screen` black glass of a display · `room_lit_white`, `room_lit_amber`, `room_lit_green`, `room_lit_blue`, `room_lit_red` what a display shows (it glows) ·
`room_cap` coloured push cap green · `room_dirt` dark grey-brown of joints.

**People:** `saloon/people.py` `sitting(k, reach=None)`, `standing(k, hold=None)` -> parts looking to +x, feet at z = 0 (sitting: the seat's foot at x = 0, seat top at z = .455), as `_inside.person` and
`_city.standing` have them; `k` chooses build, clothes, hair, what the hands do. From the app's own figures (`props_detail`, `person_rig`, `boats/boat_crew`), city clothes, about 6,000 – 9,000 triangles each. `hold` = (x, y, z) a hand's place.

**The cab at Full:** `saloon/cab.py` called from `desk_city` when `v.full`.

**Rules for all:** real thickness, edges rolled, no part in the air, no two parts through each other; names in capitals; no maker's, line's or company's name or colours;
sizes from `tasks/1024/f/REF.md`; nothing of the coaches changes. Look with `tools/coach_sheet.py … --level full`.

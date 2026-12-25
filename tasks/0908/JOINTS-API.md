# Excavators you put together: the joints (task 0908a, for 0908b – f)

No Blender. Read `tasks/0891/MACHINE-API.md` first; this is what came on top. **State:** part 1 is built, parts 2 – 5 are being built on
`claude/brave-darwin-9wmb4m` with exactly these names (a line here says so when one is done).

## 1. What sits between arm and tool – built

`stick → coupler → tilt → under → tool`, each may be missing (`machine_frame.CHAIN`). A choice each: `sp["coupler"]`, `sp["tilt"]`, `sp["under"]`, `sp["tool"]`;
`sp["thumb"]` sits on the stick. "none" = not there. **A text without these words is the machine it was, to the bit.**

| Choice | Ids (module in `machine_parts/tilt_heads.py`) | Numbers of the pose |
| --- | --- | --- |
| `tilt` | `rotor_two`, `rotor_one`, `rotor_none` (two, one, no tilt cylinders), `tilt_only` (tilts, does not turn) | `to_tilt_head` ± 45 / 40 / 50 / 45°, `to_rotor` ± 180° |
| `under` | `low`, `gripper` | `to_grip` 0 – 40° |
| `thumb` | `thumb` | `to_thumb` 0 (folded back) – 110° |

- **To give a machine type the choice:** `has={…, "coupler": ("", "hitch"), "tilt": ("", "rotor_two", …), "under": ("", "low", "gripper"), "thumb": ("", "thumb")}`; `""` first = it has none by default.
- **A module of the chain** is a `Coupler`, `TiltHead` or `Under`: either rigid (`make`, `ahead(v)`) or with `rig(v, base, at)` as a tool has. `Rig.head` =
  (node, point) is where the next one hangs. `fits(v)` → sentences; `heads=("pins",)`.
- **The frame they share** (joints at zero, `s = dig_scale(v)`): 0 = the pin at the stick's end, x on along the stick, the link's pin at (.02 s, .42 s), the tool opens to –z. Everything under a
  head has the same two pins again, further along x. It tilts about z (the line through the two pins) and turns about x through z = .21 s.
- **A tool needs to know nothing of it.** Its `rig(v, base, at)` gets another `base` (`"bucket"` = on the stick itself, else `"rotor"` / `"tilt_head"`). Two things to use from
  `machine_tools`: oil comes from `digger_tools.oil(base)` (`feed` and `fed` do it), and what hangs straight down asks `_kit.plumb(id, name, base, at)` when `base` is not `"bucket"` (two hinges), else `level(…)`.
- **A tool's own move ids** must not be `tilt_head`, `rotor`, `grip`, `thumb`.
- **Where it works:** `Tool(tip=lambda v: (x, y, z))` = the middle of its edge or its point, in the frame above; without it the middle of the far side of `box`. `reach` brings that point to a place.
- **Sizes:** `tilt_heads.SIZES` – six classes, 1.5 to 35 t, with weight, scale and seconds a turn; `sp["tilt_size"]` = `"fit"` or a class. Too big or too small says so. (Start values; REF-excavators.md part 4 corrects them there.)
- **Its real look (e):** redraw the pieces `upper`, `housing`, `rotor`, `tongue`, `cassette`, `finger`, `thumb…` of the shape `tilt_heads`; the places come from `places(s, c)`, `LUG`, `WING`, `AHEAD`: keep them and every cylinder still fits.
- **`Rig(groups=[("a", "b")])`:** numbers that move cylinders and hoses of their own only (a leg, a tilting head). They are measured apart from the arm, so a machine with twenty numbers stays quick.

## 2. More arms – `machine_parts/digger_arms_more.py`

`Arm` modules with `head="pins"`, so every tool and head goes on them: `digger_swing` (boom swings at its foot, small machines), `digger_three` (three pieces), `digger_long`, `digger_high`
(demolition), `digger_slide` (stick slides out), `digger_tele` (telescopic boom), `digger_shovel` (front shovel). New numbers: `to_swing` (left +), `to_knee`, `to_knee_2`, `to_slide`, `to_out`. An arm that carries
smaller tools than its machine could says `tools=lambda v: .6`: tools, heads and couplers on it are then drawn and checked as for that much smaller machine.

## 3. A walking excavator – `machine_kinds/walkers.py`, `machine_parts/walker_legs.py`

Machine `walker` (`offered=False`), arm `digger_slide`, legs `walker`. Four legs; k = `fl`, `fr`, `rl`, `rr`:

| Number | What | |
| --- | --- | --- |
| `to_lift_<k>` | the leg up (–) and down (+) | ° |
| `to_side_<k>` | the leg out to its side (+) | ° |
| `to_turn_<k>` | its wheel steered, left + | ° |
| `to_foot_fl`, `to_foot_fr` | the front feet slid out | m |

`Legs.feet(v)` → `[machine_stand.Leg, …]` = what of each leg can stand on the ground; `Legs.axles(v)` = its wheels. A machine whose legs give `feet` can `stand`.

## 4. Standing, walking – `machine_stand.py`

A ground is `ground(x, y) -> z` in metres, for whole arrays. World: x forward at heading 0, y left, z up.

```python
S = stand(sp, ground, at=(0, 0), heading=0.0)      # -> Stand
S.pose      # {"to_lift_fl": …}: put it into the machine's text
S.place     # (x, y, z) of the machine's 0 (between its front wheels, on its own road), S.heading, S.pitch (front up +), S.roll (left up +): degrees
S.matrix()  # 4 x 4, machine -> world
S.feet      # [Foot(leg, on, gap, at)]: does it stand, how many metres over the ground
S.level, S.words      # is the upper part level; what could not be done, in sentences with the numbers

W = steps(sp, (0, 0), (30, 0), ground)             # -> Walk: W.rows, W.words, W.why
Row: t, place, heading, pitch, roll, pose, wheels {leg: degrees rolled}, down (the legs that stand), bucket (it holds the ground), what ("front legs up", …)
```

Between two rows every number runs evenly, so rows are keys: put them on the time line as they are.

## 5. The tool at a place – `reach`

```python
R = reach(sp, (x, y, z), edge=(0, 1, 0), into=None, before=pose, stands=S)     # -> Reach
R.pose, R.off (metres), R.turned (degrees), R.words
```

`place` in the world when `stands` is given, else in the machine's own coordinates. `edge` = the direction the bucket's edge lies along (either way round), `into` = the way the tool points; both may be
left out. `before` = the pose it comes from: the answer nearest to it, never a jump. `free=("raise", …)` = only these may change. To pull a flat slope: walk `place` down the slope in steps of 5 – 10 cm, `edge` along it, each time `before` = the last answer.

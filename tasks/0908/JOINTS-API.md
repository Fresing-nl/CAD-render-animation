# Excavators you put together: the joints (task 0908a, for 0908b – f)

No Blender. Read `tasks/0891/MACHINE-API.md` first; this is what came on top. **State:** all five parts are built and tested on
`claude/brave-darwin-9wmb4m` (start from it, or from `main` once 0908a is there); what the independent tester found is mended, names and numbers stand.

## 1. What sits between arm and tool – built

`stick → coupler → tilt → under → tool`, each may be missing (`machine_frame.CHAIN`). A choice each: `sp["coupler"]`, `sp["tilt"]`, `sp["under"]`, `sp["tool"]`;
`sp["thumb"]` sits on the stick. "none" = not there. **A text without these words is the machine it was, to the bit.**

| Choice | Ids (module in `machine_parts/tilt_heads.py`) | Numbers of the pose |
| --- | --- | --- |
| `tilt` | `rotor_two`, `rotor_one`, `rotor_none` (two, one, no tilt cylinders), `tilt_only` (tilts, does not turn) | `to_tilt_head` ± 45 / 40 / 50 / 60°, `to_rotor` ± 180° |
| `under` | `low`, `gripper` | `to_grip` 0 – 40° |
| `thumb` | `thumb` (not with a tilting head, a front shovel, a sliding stick or a telescopic boom) | `to_thumb` 0 (folded back) – 110° |

- **To give a machine type the choice:** `has={…, "coupler": ("", "hitch"), "tilt": ("", "rotor_two", …), "under": ("", "low", "gripper"), "thumb": ("", "thumb")}`; `""` first = it has none by default.
- **A module of the chain** is a `Coupler`, `TiltHead` or `Under`: either rigid (`make`, `ahead(v)`) or with `rig(v, base, at)` as a tool has. `Rig.head` =
  (node, point) is where the next one hangs. `fits(v)` → sentences; `heads=("pins",)`.
- **The frame they share** (joints at zero, `s = dig_scale(v)`): 0 = the pin at the stick's end, x on along the stick, the link's pin at (.02 s, .42 s), the tool opens to –z. Everything under a
  head has the same two pins again, further along x. It tilts about z (the line through the two pins) and turns about x through z = .21 s.
- **A tool needs to know nothing of it.** Its `rig(v, base, at)` gets another `base` (`"bucket"` = on the stick itself, else `"rotor"` / `"tilt_head"`). Two things to use from
  `machine_tools`: oil comes from `digger_tools.oil(base)` (`feed` and `fed` do it), and what hangs straight down asks `_kit.plumb(id, name, base, at)` when `base` is not `"bucket"` (two hinges), else `level(…)`.
- **A tool's own move ids** must not be `tilt_head`, `rotor`, `grip`, `thumb`.
- **Where it works:** `Tool(tip=lambda v: (x, y, z))` = the middle of its edge or its point, in the frame above; without it the middle of the far side of `box`. `reach` brings that point to a place.
- **Sizes:** `tilt_heads.SIZES` – eight classes, 1 to 33 t, with weight, scale and seconds a turn; `sp["tilt_size"]` = `"fit"` or a class. Too big or too small says so.
- **Its real look (e):** redraw the pieces `upper`, `housing`, `rotor`, `tongue`, `cassette`, `finger`, `thumb…` of the shape `tilt_heads`; the places come from `places(s, c)`, `LUG`, `WING`, `AHEAD`: keep them and every cylinder still fits.
- **`Rig(groups=[("a", "b")])`:** numbers that move cylinders and hoses of their own only (a leg, a tilting head). They are measured apart from the arm, so a machine with twenty numbers stays quick.

## 2. More arms – `machine_parts/digger_arms_more.py`

`Arm` modules with `head="pins"`, so every tool and head goes on them. New numbers:

| Arm | Machines | What is new |
| --- | --- | --- |
| `digger_swing` | up to 10 t | `to_swing` –50 … 60° (left +): the boom swings at its foot |
| `digger_three` | 12 – 40 t | `to_knee`, `to_knee_2` –40 … 5°: three pieces |
| `digger_long` | 14 – 100 t | tools of a machine .70 as large |
| `digger_high` | 35 – 100 t | `to_raise` up to 85°, `to_knee` –55 … 10°; tools .62 |
| `digger_slide` | 2 – 40 t | `to_out` in **metres**: the stick slides out |
| `digger_tele` | 12 – 40 t | `to_out` (m), `to_roll` ± 110° (the whole boom turns about itself), no stick |
| `digger_shovel` | 45 – 400 t | front shovel, its bucket opens forwards; no oil along its stick, so no hammer or grab (it says so) |

An arm that carries smaller tools than its machine could says `tools=lambda v: .6`: tools, heads and couplers on it are drawn and checked as for that much smaller machine.
A tool that hangs (a grab) stays plumb also when the boom rolls, up to 45°; past that the machine says so.

## 3. A walking excavator – `machine_kinds/walkers.py`, `machine_parts/walker_legs.py`

Machine `walker` (`offered=False`), arm `digger_slide`, legs `walker`. Four legs; k = `fl`, `fr`, `rl`, `rr`:

| Number | What | |
| --- | --- | --- |
| `to_lift_<k>` | the leg up (–) and down (+), −28 … 61; its cylinder `lift_<k>` lies **on top** of the leg since 0908b round 3 (`EAR`, `INTO` in `walker_legs.py`: 0.63 – 1.02 m long, lever 0.16 – 0.28 m) and gets longer to press the leg down | ° |
| `to_side_<k>` | the leg out to its side (+) | ° |
| `to_turn_<k>` | its wheel steered, left + | ° |
| `to_foot_fl`, `to_foot_fr` | the front feet slid out (+), drawn up (–, to –.36) | m |

A number `to_turn_<k>` that turns the wheel more than 10° into its own leg is refused in a sentence, a front wheel more than 70° the other way (its foot) too. A foot is drawn up by `stand` and `steps` where the ground beside its wheel is higher (a side slope).
**How it drives** is the machine's own: `Machine(drives={"raise": …, "stick": …, "curl": …})`, from where the arm goes up until its tool is clear of its legs. A tool or boom in its own legs, or (under a tiltrotator) in its own boom, is refused. `m.steers == "each"` = every wheel has its own number, there is no `to_steer`.

`Legs.feet(v)` → `[machine_stand.Leg, …]` = what of each leg can stand on the ground; `Legs.axles(v)` = its wheels. A machine whose legs give `feet` can `stand`.

## 4. Standing, walking – `machine_stand.py`

A ground is `ground(x, y) -> z` in metres, for whole arrays. World: x forward at heading 0, y left, z up.

```python
S = stand(sp, ground, at=(0, 0), heading=0.0)      # -> Stand; ``at`` = where the middle of its frame stands (between the four legs)
S.pose      # {"to_lift_fl": …}: put it into the machine's text
S.place     # (x, y, z) of the machine's 0 (between its front wheels, on its own road), S.heading, S.pitch (front up +), S.roll (left up +): degrees
S.matrix()  # 4 x 4, machine -> world
S.feet      # [Foot(leg, on, gap, at)]: does it stand, how many metres over the ground
S.level, S.words      # is the upper part level; what could not be done, in sentences with the numbers

W = steps(sp, (0, 0), (30, 0), ground)             # -> Walk: W.rows, W.words, W.why
Row: t, place, heading, pitch, roll, pose, wheels {leg: degrees rolled}, down (the legs that stand), bucket (it holds the ground), what ("front legs up", …),
     at (where the bucket holds, world), middle (x, y of the middle of its frame), matrix()
```

Between two rows every number runs evenly, so rows are keys: put them on the time line as they are (thin them with `core/thin_keys.py`). The upper part, the arm and the legs are in `pose`; how
steep the legs' slopes are and how the feet stand is as in the text (wheels straight, legs beside the frame as far as the slope asks). **What it does:** up to 20° on even ground it rolls. Steeper up: bucket in the ground ahead,
front legs up, the arm pulls while the rear wheels roll (2.3 m at most), front legs down. Down: the upper part turned round, the bucket holds it from above. Over a hole: the front legs over it with
the arm pulling, then the rear legs with the upper part turned round and the arm pushing – a ditch up to about 2.3 m. `W.why` = "" when it came there, else why not and after how many metres; `rows` go as far as it came.
A ground without a height somewhere gives NaN there (a hole; a wheel is put on neither side of it). A walk of 20 m takes 3 – 8 s to work out: do it when asked, not at every redraw; a `stand` .01 – .6 s, a `reach` with `before` about 3 ms.
Its legs level it up to 24° along with the front uphill, 30° with the front downhill, 45° and more across; steeper it leans, and says how much.

## 5. The tool at a place – `reach`

```python
R = reach(sp, (x, y, z), edge=(0, 1, 0), into=None, before=pose, stands=S)     # -> Reach
R.pose, R.off (metres), R.turned (degrees), R.words
```

`place` in the world when `stands` is given, else in the machine's own coordinates. `edge` = the direction the bucket's edge lies along (either way round), `into` = the way the tool points; both may be
left out. `before` = the pose it comes from: the answer nearest to it, never a jump. `free=("raise", …)` = only these may change. To pull a flat slope: walk `place` down the slope in steps of 5 – 10 cm, `edge` along it, each time `before` = the last answer. `R.anew` = it could not come from `before` without a jump: another pose was looked for.

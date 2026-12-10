# Multi-crane lifts – the core's calls (task 0609, for 0610 / 0611 / 0612)

`fresing_render/core/lifting_multi.py` (as `MM` below) – plain Python + NumPy, no Blender. Tests:
`tests/test_lifting_multi.py` (the examples below are taken from it), `tests/test_lifting_multi_indep.py`.

**Units.** World in **m**, z up. Mass in **kg**. The slider in **%** (0 … 100). A crane's joint values are **its
file's degrees / mm** (as `lifting_reach` and `lifting_path.Checks` take them) – the app's joints are rad / m:
**0610 converts both ways** when it writes the proposed lead motions into the project and when it plays them back.
A crane's file frame is mm; `Crane.world` (4 × 4, file frame in m → world) says where it stands.

## 1. The objects

```python
c1 = MM.Crane("Crane 1", data, charts, world=M4,          # or place=(x, y), heading=degrees
              plan=lifting_path.Plan(...),                # hook block, counterweight, spread, ground, line pull
              start={joint: value},                       # the joints before the lift (default: the file's "Working")
              limit=0.75, limit_by="J. Smit")             # the tandem limit ENTERED for this crane; None = none entered
c1 = MM.Crane.from_item("Crane 1", "<library item folder>", place=(24, -14), limit=0.75, limit_by="J. Smit")

load = MM.Load("Column C-24", mass=20000.0, cog=(12, 0, 1.8),          # as it stands before the lift (world, m)
               supports=[MM.Support((4, 0, 0.3), "saddle 1"), MM.Support((20, 0, 0.3), "saddle 2"),
                         MM.Support((0, 0, 0.3), "base edge 1", at="end"), ...],
               stands_on="saddles",                                     # the word in "Off the saddles"
               give=0.05)                                               # m, see "Supports" below

holds = [MM.Hold("Crane 1", (22.5, 1.3, 1.5), 6.0, "trunnion L"),       # crane, lift point at rest (world), length
         MM.Hold("Crane 1", (22.5, -1.3, 1.5), 6.0, "trunnion R"),      # hook → point with every shackle in it
         MM.Hold("Crane 2", (0, 0, 2.4), 4.0, "tail lug")]

lift = MM.Lift("Upend Column C-24", load, [c1, c2], holds,
               plumb_limit=2.0, plumb_by="J. Smit",                     # rope off plumb, entered; None = not entered
               apart_m=3.05, apart_by="J. Smit")                        # distance the cranes must keep; None = not entered
```

- **A spreader beam between cranes:** `spreaders=[lifting_hang.Body(mass, cog_at_rest, name)]` are bodies 1, 2 …;
  a `Hold(..., body=1)` hooks a crane to the beam, `links=[MM.Link((1, point), (0, point), length, name)]` are the legs
  between bodies. The points are where everything is **before the lift with every leg just tight**.
- **Refused with `MM.LiftError`** (its text is the sentence for the user): 4 or more cranes (`MM.refused_words(n)`), a
  crane that holds no point, a hold of an unknown crane, two cranes of one name, a load without mass.
- `Crane.plan.load_kg` is set by the core at every moment (the crane's share) – everything else in the `Plan` is
  0348's (contingency, hook block, counterweight, spread, `allowable_pa`, `mat`, `line_pull`, `limits`).

### Supports (what the load rests on)

`Support(point, name, at)`: a point of the load (world, at rest) that only **pushes up**. `at="start"`: it rests there
as the load stands; `at="end"`: where the plan's last pose puts it (the set-down place – known once `propose` ran); or
a 4 × 4 pose of the load. Give the points the load really touches (a footprint's corners, two saddles).

The supports **give way over `Load.give` metres** (5 cm unless entered: the rope stretch and boom deflection statics
does not know). So the shares ramp up from 0 while the hooks rise those 5 cm, "Off the saddles" is where the supports
carry nothing any more, and the shares at that moment and after are plain statics. **0611 should say so beside the
share curve** ("the first 5 cm are a ramp, not a measurement"). Two details: supports on one line (two saddles) are
taken 0.5 m wide across it, and the give is shortened where a tall load on a small base would tip on springs that
soft (the column standing on its base: 1 cm).

## 2. Propose: the load's poses → each crane's lead motions + the master Sequence (picks 2, 3)

```python
poses = MM.upend_poses(lift, "Crane 1", "Crane 2", move=-14.5, lift_off=0.5, set_down=1.2, foot=(0, 0, 1.5))
poses = MM.tandem_poses(lift, lift_by=1.0, travel=(2.0, 1.0), turn_deg=10.0, set_down=None)
poses = [MM.Pose("Lift", MM.shift(0, 0, 1.0), span=15), MM.Pose("Travel", M4, span=70), ...]     # by hand

pr = MM.propose(lift, poses)            # raises LiftError("In “Upend” at 62 % of the slider: Crane 2 cannot put …")
pr.machines      # {crane: {lead motion name: lead_motions.LeadMotion}}  – one per phase, the crane's own joints
pr.seq           # lead_motions.Sequence: rows ChildRow((crane, name), start %, end %)
pr.start_values  # {crane: {joint: value}} at 0 %
pr.keys          # {phase: [slider % of its keys]} – as many as the rope's 1° needs, never a count
pr.rope_deg      # the most a rope is off plumb between the keys
pr.lowered       # {crane: m its hook is lowered when it lets go} – further than everything that follows
pr.notes, pr.problems
```

- `Pose(name, matrix, span, via, release, about, path, names)`: `matrix` = 4 × 4, the load **at rest → this pose**
  (None = stays where it is); `span` = the phase's weight on the slider; `via=True` = a point on the way, no phase ends
  there; `release=("Crane 2",)` = these cranes let go in this phase (their hooks are lowered); `about` = the point of
  the load that moves in a straight line (default its CoG); `names={"Crane 2": "Follow in"}` = that crane's name for
  its lead motion of the phase.
- The lift **takes the proposal over** (`lift.machines`, `lift.seq`, `lift.start_values`, `lift.plan`). To play motions
  the user changed by hand (Record): `lift.set_motions(machines, seq, start_values)` – the plan stays for the dashed
  "planned" share.
- A phase with two keys is one SMOOTH row per joint; more keys are LINEAR rows between them (as 0572's rows).
- **What 0610 saves:** `MM.plan_to_data(poses)` → a JSON list (a recipe's curve is written out as via poses),
  `MM.plan_from_data(data)` → poses again. The lead motions and the Sequence: `lead_motions.to_data` (below).

## 3. Play and check

```python
m = lift.moment(p)                  # live: ~4 ms for two cranes in one plane, ~30 ms otherwise (4-core web session)
m = lift.moment(p, exact=True)      # the 3-D hang (lifting_hang.solve, hooks as fixed tops, started from the live pose)
m.share        # {crane: kg} – PLAYED: from where the hooks really are
m.plan_share   # {crane: kg} – by the plan (plumb ropes at the planned pose); None without a plan → the dashed curve
m.angle        # {crane: degrees its rope pulls off plumb}
m.resting      # kg the supports carry
m.rows         # {crane: [lifting_path.Row]} – its own checks with its share + the rows below, in MM.ORDER
m.row(crane, "TANDEM")
m.hooks, m.values, m.poses (per body: 4 × 4 rest → now), m.tilt, m.apart, m.per_10cm, m.method, m.notes, m.problems

ck = lift.check()                   # ~2 s for two cranes, ~7 s for three (4-core web session)
ck.events      # [lead_motions.Event] – also in lift.events and lift.seq.events
ck.bands       # [MM.Band(start, end, most_kg, words)] – pick 7
ck.worst       # {crane: lifting_path.Found}
ck.rows        # {crane: [Row]} – each check's worst moment (Row.t = the slider %), table order
ck.problems, ck.notes               # sentences for the user: red rows with their place, the band's warning
lift.stops()                        # the events as lead_motions.Stop (+ "Start" / "End")
lift.rename("handover:Crane 2", "Tail free")      # pick 6: the user's name, kept by the event's id
lift.sheet_words()                  # the sheet's sentences (below)
```

**Events** (`Event.data["id"]`, default name, `data["text"]`): `off` "Off the {stands_on}" · `handover:<crane>`
"Handed over to {the crane left}" (two left: "{crane} lets go") – its share fell below 1 % of the load while the load
hangs · `slack:<crane>` "{crane}'s rope slack" · `down` "Set down" – the load touches its end supports. A second event
of one kind gets `#2`. `lift.names` = {id: the user's name} is what 0610 saves beside the Sequence.

**The live hang** is exact statics in the plane for two cranes whose ropes and the load's CoG lie in one upright plane
(one leg, or two mirrored legs, per crane). Every other lift (three cranes, a spreader, cranes outside the load's plane)
uses the 3-D hang at once: about 30 ms a step – **0611: while the slider is dragged show `m.plan_share` and call
`moment` when the mouse rests (or every third step)**; `moment(p, start=previous.poses)` starts from the moment before.

## 4. The rows and their words

All are `lifting_path.Row` (`id`, `title`, `status`, `use`, `value`, `limit`, `words`, `t`). Titles: `MM.TITLES`.

| id | Title | Green | Amber | Red |
| --- | --- | --- | --- | --- |
| `TANDEM` | Tandem limit | "Crane 1 at 58 % of its chart with its share of 20.00 t – within the tandem limit of 75 % entered by J. Smit – green." | none entered: "… – no tandem limit entered: enter the share of its chart this crane may use in a multi-crane lift – amber." | "… – above the tandem limit of 50 % entered by A. de Vries – red." |
| `PLUMB` | Rope off plumb | "Crane 1's hoist rope pulls 0.7° off plumb – within the limit of 2° entered by J. Smit – green." / "Crane 2's rope is slack – …" | none entered: "… – no limit entered for the rope's angle – amber." | "… – above the limit of 2° entered by J. Smit – red." |
| `APART` | Between the cranes | "Crane 1's boom and Crane 2's boom are 15.87 m apart (centre lines) – green: 3.05 m needed, entered by J. Smit, amber below 4.07 m." | nearer than needed ÷ 0.75, or none entered: "… – no distance entered that the cranes must keep – amber." | nearer than needed |
| `LETGO` | After the hand-over | "Crane 2 has let go and carries nothing – green." (only from where it let go) | – | "Crane 2 takes 17.35 t of the load again after it let go: lower its hook further before the load is set down – red." |

- `TANDEM.use` = the crane's chart use ÷ its entered limit; **no default limit exists in the core** (0610 offers 75 %
  in the field, the user enters it). Green up to the limit, red above – no amber zone below an entered limit.
  It applies through the whole lift, also while the crane carries alone (after a hand-over).
- `PLUMB` measures the angle of the pull of all of a crane's legs together against plumb.
- `APART`: booms (and jibs), ropes and hook blocks as centre lines – like 0349's clearance row, no mesh clash.
- Not a row, a problem sentence (`m.problems`): three hooks on one line; a load "not steady between its hooks" (its
  CoG above the line between its lift points); "The hang could not be worked out exactly at this moment …".
- **The band's warning** (`Band.words`, also in `ck.notes`): "Between 70 % and 84 % of the slider a few centimetres
  move tonnes: 10 cm of hook place moves a crane's share by up to 7.6 t. Crane 2 lets go at 85 %."
- **4 or more hooks** (`MM.refused_words(4)`): "With 4 hooks the shares depend on how stiff the ropes and the load are –
  statics cannot say. Use a spreader or equaliser, or ask the engineer."
- **The sheet** (`lift.sheet_words()`): "Shares from statics with ropes as the plan places them; the limit per crane
  (75 % of its chart) entered by J. Smit." (different limits or names: "…; the limit per crane: 75 % for Crane 1,
  entered by J. Smit; 50 % for Crane 2, entered by A. de Vries.") · "A multi-crane lift is a planned, directed lift:
  name the person who directs it." · "Lift directed by: ____"
- No text says "safe", "approved", "certified", "compliant" (`lifting.FORBIDDEN_WORDS`; a test reads every sentence).

## 5. What a multi-crane lift item holds (0610's saved fields)

| What | Kind | From / for |
| --- | --- | --- |
| the lift's name (= the Sequence's name) | choice | `Lift.name` |
| the cranes in order, each: which crane, its tandem limit (none = not entered) and who entered it | choice | `Crane.key`, `.limit`, `.limit_by` |
| which crane holds which lift point, each leg's length and name (or: which sling set → 0610 reads the legs from it) | choice | `Hold` |
| spreader bodies and the legs between bodies | choice | `spreaders`, `Link` |
| the rope-off-plumb limit + who, the distance the cranes must keep + who | choice | `plumb_limit`, `plumb_by`, `apart_m`, `apart_by` |
| the supports (point, name, start / end) and the word "saddles" / "ground"; the give if entered | choice | `Support`, `Load.stands_on`, `Load.give` |
| the load's poses | choice | `plan_to_data(poses)` |
| the users' names for events | choice | `lift.names` |
| each crane's generated lead motions, the master Sequence with its events | derived from the poses until the user edits one (then a choice) | `lead_motions.to_data` |
| events, bands, worst moments, rows | derived – never saved | `check()` |

## 6. The two small additions other files got

- `lifting_hang.solve(bodies, legs, hook, start=None, supports=(), several_hooks=False, tol=1e-10)` – a start pose per
  body (4 × 4, rest → start); `lifting_hang.Support(name, (body, point), height, stiffness)` – push-only, result in
  `Hang.supports` (`SupportResult`: force N, sunk m); `several_hooks=True` – the words for a load between hooks (nothing
  about "hangs tilted"; "not steady between its hooks"); `Hang.residual`. Calls without these arguments give what they
  gave before.
- `lead_motions.to_data` / `from_data` keep a Sequence's events: `"events": [{"at", "name", "data"}]` – written only
  when there are events; data with events reads as a `Sequence`, data without as before (a `LeadMotion`).
  `lead_motions.stops_at_events(seq, ends=True)` → the stops at the events under their own names.

## 7. Limits of the model (say them where they matter)

- Hooks are the points the cranes' joints put them at; a rope pulled off plumb is **reported** (the row), the hook is
  not moved sideways for it, and no side load on the boom is worked out.
- Shares are statics with stiff ropes and a rigid load. Four hooks: refused. Dynamics (swing, wind, a crane that
  starts late) are not in it – the tandem limit the engineer enters is what covers them.
- In the plan a spreader moves with the load as one piece; the played hang then lets it hang as it does.
- The supports' 5 cm ramp is a model, see above.

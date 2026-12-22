# 0803 – Loads that swing on the hook: design (prep P0803, 22 Dec 2026)

Prototype: branch `prep/0803-loads-that-swing` (never merged). Clips: `clips/` in this folder. Draft brief: `BRIEF-DRAFT.md`.
Everything measured here was measured on the 4-core web machine, Blender 5.2.3 as a Python module.

## 1. In short

- **It works on every crane tried** with ONE object per crane getting keys: the workshop crane, a placed AT-40 with a
  load in four slings, the public demo's ship crane in a rough sea. Hook block, falls, slings and load follow by
  themselves; nothing runs while playing.
- **One setting per crane: Load swings – None / Calm / Lively.** Worked out at Build. None writes nothing.
- **Films run faster than cranes**, so real physics alone is not usable: 60 m of boom slewed 90° in 4 s moves its head at
  24 m/s on average and would throw a real load over the top. The timing is real physics; the *size* is held to the style.
- Left straight on purpose: a load on two cranes. Guided straight: the last metre above where the load stands.

## 2. What must follow, and how (brief item 1)

A crane's hoist is a SLIDE joint: its **frame** empty stands at the rope's top, its **motion** empty goes down with the
hook. Everything on the hook already hangs on that motion:

| Part | How it hangs today | With the swing |
| --- | --- | --- |
| Hook block | child of the hoist's motion | follows |
| Falls of a placed crane (`lifting_rope.py`) | Hook modifiers: points of the head / block groups | block group follows, head group stays on the sheaves – the falls lean |
| Slings, shackles, spreader, master link (`lifting_rig.py`) | children of the hoist's motion / of "FR hang" | follow, rigid with the hook |
| The load | Child Of on "FR hang", a child of the hoist's motion | follows |
| Slings round a part (`lifting_wrap.py`) | children of their part | follow (same parenting; not tried here) |
| Falls of the workshop crane | shape key "Lower", straight down only | **changed**: a Hook modifier, as the placed cranes have |
| The ship's hoist wire (a cable, `paths.py`) | its end sits on the hook block, solved at Build | follows (seen in the clip) – the swing is written before the cables are solved |
| Camera that rides along | reads the part at every frame during Build | follows (0.0005 mm) – the swing is written before the camera |

So Build keys only the **frame's delta rotation** (and delta location where the rope hangs from a point above the joint's
start). Why the deltas: they stand at 0, so the joint, its value, limits and CAD pose are untouched and Stop sets them
back to 0. Where the rope hangs from is the frame itself on placed cranes; the workshop crane and the ship's crane need a
height above it (`swing_top`: 0.16 … 1.8 m).

**Place in Build** (`animation._bake`): after the keys of joints, mechanisms and parts; before camera, trails, hoses,
cables, drums and people.

**The model** (`core/swing.py`, plain Python): a point mass on a rope of changing length, exact equation (no small-angle
shortcut), Runge-Kutta at 240 steps a second or more. Input: where the rope hangs from at every frame, read once from
Blender (so ships, mechanisms and cranes that drive along work the same), joined by a smooth curve, plus the rope's length
to the load's centre of gravity. 0680's `swing.py` was not taken over: it is 0.3 % off on the period and its speed is
only needed live.

## 3. The setting (brief item 2)

| | None | Calm | Lively |
| --- | --- | --- | --- |
| In words | always straight | a good crane driver: a small swing that soon dies out | a clear swing that goes on for a while |
| Largest angle | – | 3° | 8° |
| Left after one swing | – | 47 % | 73 % |
| 5 m rope: down to a tenth after | – | 14 s | 33 s |

- Below about half the largest angle nothing is held back: exact physics.
- The size is held by limiting the *push* softly, then the angle; the swing time is never changed. A 5 m rope swings in
  4.5 s, a 20 m rope in 9 s, a 60 m rope in 15.5 s – long, slow and correct.
- **Default (proposal):** a crane made or placed from this version on gets Calm; cranes in existing projects stay None
  (a project never changes by itself).
- **Where it is stored:** on the hoist joint (`FRJoint.swing`, `swing_top`), so one place serves every kind of crane,
  also an imported one. `joints.to_specs` / `rebuild_from_specs` must carry both, or a model update loses them.
- **Where it shows:** the crane's own box – 8 Lifting plan > Equipment, the Workshop's step 6 Cranes, and 4 Motion for a
  hoist joint of the user's own.

## 4. Special cases (brief item 3)

| Case | What it does | State |
| --- | --- | --- |
| Load on two or three cranes | **straight**, Build says so in one line. Two ropes on one load are another problem (the load turns, the ropes share the pull) and `lifting_multi`'s table solves its place exactly | tested |
| Load stands on the ground, a trailer, a deck | hands guide it: over the last 1 m above that place the swing fades to nothing, so it sets down exactly where it does today | tested: same place to 0.1 mm |
| Bare hook that goes down to a load | not guided; it only swings | – |
| Ship rolls under her crane | the load hangs **plumb to the world** and swings; with None it stays square to the ship, as today | tested on the demo ship |
| A pose in no time (a jump) | the swing starts again from rest | tested |
| Slewing: the load's own turn | turns with the boom as today (in reality a tag line does that) | left out |
| Wind, load hitting something | not worked out; the clash check says if it touches | left out |
| Lead motion slider moved by hand; the 3D web page's sliders | straight (no Build, no film time). The page's Film should swing: its reader steps through the built frames – to be tested | open |

**On a ship the start** is the load hanging plumb and still at frame 1.

## 5. The checks (brief item 4)

- **Clash check:** sees the swinging load, nothing to change. A post 25 cm beside the still load: no row with None, a
  clash with Lively. Time, on the AT-40 lift: 2.4 → 4.9 s with other work running at the same time (indicative only).
- **Lifting plan:** its numbers come from the joints, not from the picture. The read-out at 5 moments of a built film is
  letter for letter the same with None and Lively. Text for the plan sheet, only when a crane swings: *"The film shows the
  load swinging. All numbers on this plan are for a load that hangs still."*
- One row reads the picture: the live "above the ground" row. It must read the still load too (piece B).
- **Found on the way, today's app:** a load made with **Box…** is not a model part, so the clash check never looks at it –
  swinging or not. Loads from a STEP file are checked. Worth a small fix of its own.

## 6. Measured

| What | Result |
| --- | --- |
| Period against theory, ropes 2 / 5 / 20 / 60 m, let go at 1° / 8° / 40° (exact formula) | within 0.01 % |
| Energy without damping | first angle kept within 0.01 % |
| Damping per swing against theory, Calm and Lively | within 0.2 % |
| Rope shortened 20 → 5 m while swinging: the swing grows as L^-0.75 | within 3 % |
| 24 / 30 / 60 frames per second, smooth and sudden starts | test allows 3 %; workshop crane in Blender: 0.0001° of 7.77° |
| Two Builds | the same to the last bit |
| Working out 60 s of film | 0.13 s |
| Build of the demo (1,489 frames, 1,028 objects) | 11.1 s with None, **32.7 s with Calm** (one crane): 14.9 s is the swing's pass through the frames, ~7 s is spent elsewhere in Build – not looked into. Too slow: section 9 |

Tests on the prototype: `tests/test_swing_core.py` (24), `tests/test_swing_app.py` (9), all green. Two tests of 0617 check the workshop
rope's old shape key and must be rewritten with it (`test_the_ropes_driver_runs_with_scripts_off`,
`test_single_and_double_girder_swap_only_their_own_pieces`); the other 141 of its two files pass. No full run was made (a prep never makes one).

## 7. Clips

`clips/workshop.mp4`, `clips/mobile.mp4`, `clips/ship.mp4` – each None | Calm | Lively side by side, 10 s, invented
models. `make_clips.py` makes them on the prototype branch.

| Clip | What happens | Rope to the load's middle | Largest angle, Calm / Lively |
| --- | --- | --- | --- |
| workshop | a 10 t overhead crane drives 6.5 m in 3.5 s and stops | 3.2 m | 2.8° / 7.8° |
| mobile | AT-40 slews 3 t through 70° in 4.5 s and stops | 4.1 – 6.0 m | 2.7° / 7.6° |
| ship | the demo ship's own deck crane stands still, rough sea, she rolls ±3.9° | 11.2 m | 2.9° / 7.1° |

`overview.jpg`: three moments of each. To see in them: with None the ship's load stays square to the ship.
The ship clip has 12.5 pictures a second (render time); the loads in the workshop and ship clips are plain boxes on the
hook, the mobile one is a real load of the lifting plan with its slings.

## 8. Files the build touches

| File | What | Shared? |
| --- | --- | --- |
| `core/swing.py`, `blender/swing.py` | new | – |
| `blender/animation.py` | one call in `_bake`, one in `clear_keys` | yes |
| `blender/props.py` | 2 fields at the end of `FRJoint`; `fields.json`: `swing`, `swing_top` = choice | yes |
| `blender/joints.py` | specs carry the two fields | yes |
| `blender/workshop_crane.py`, `core/workshop_crane.py` | the rope's Hook modifier | Workshop lane |
| `blender/lifting.py`, `setup_crane.py`, `ui_lifting.py`, `ops_maker_cranes.py`, `ui_motion.py` | default + the row | Lifting / Workshop lanes |
| `blender/lifting_rig.py`, `core/lifting_sheet.py` | the live ground row, the plan's sentence | Lifting lane |

## 9. Risks

- **Build time** (the biggest open point, 0803a): the pass through the frames is two thirds of the extra time. Build already makes such a pass for hoses and
  cables, but after the swing, so it cannot be shared. Cheaper: work out cranes that only joints move from the joints' keys, without a pass; keep the
  pass for ships, tables and mechanisms.
- **The sea is "the ground"** for the touch test when a load dips into it: leave the sea out (`surface_at`'s ignore list).
- **On a ship every wave makes a "lowest point"** and each costs a few rays (8 in the demo film). Look at the hoist's own
  movement instead of the height in the world.
- **Projects with the old workshop rope:** opened and not remade they keep the shape key and the rope stays straight while the hook
  leans. The new rope has to be put on at Build.
- **A long film on a 60 m rope** is still swinging at the end of its shot. That is right, but looks "unfinished": Calm.

## 10. Questions for the owner

1. **Are Calm and Lively right in the clips?** ★ keep 3° and 8°.
2. **What does a new crane start with?** ★ Calm; cranes you already have stay None.
3. **The last metre above the ground is guided by hand, so the load sets down without swinging.** ★ yes.
4. **A load on two cranes hangs straight in this version.** ★ yes, and Build says so.
5. **Ship: with None the load stays square to the rolling ship, as today. Should it hang plumb instead, also with None?**
   ★ no – None changes nothing.

## 11. Prep report

- Prototype on `prep/0803-loads-that-swing`; app code never on `main`. Model · effort: Opus · Medium, right for this.
- **Tested:** section 6, and the special cases marked "tested" in section 4.
- **Not tested:** the web page, slings round a part, the render queue, undo, the real app's panels (there is no button yet), Windows,
  crawler and knuckle cranes, an old project's workshop rope. The ship's wire end was only looked at in the clip, not measured.
- **Simplified:** hook, slings and load swing as one stiff piece about the rope's top; no second swing of the load under
  its hook, no twist.

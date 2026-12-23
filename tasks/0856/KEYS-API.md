# Key states – the hand-over note (task 0856a, for b, c, d, e and g)

`fresing_render/blender/key_states.py` puts things on the time line at a moment, moves and removes them.
`fresing_render/core/key_states.py` holds the rules without Blender (whole frames). Nothing uses them in the app yet.

## In one picture

A state at a moment is an ordinary step whose **end** is that moment. The move into it starts where the state before it
on the same track ended. **Nothing new is saved**: "At a time" + "Own time", the start and the duration say it all.

```python
from fresing_render.blender import key_states as ks

ks.drop(scene, anim, ks.pose("Lifted"), 3.0)        # a Go to pose step 0 – 3 s
ks.drop(scene, anim, ks.pose("Home"), 10.0)         # 3 – 10 s
r = ks.drop(scene, anim, ks.pose("Reached"), 6.0)   # 3 – 6 s; the way Home is now 6 – 10 s: r.changed == {1: (6.0, 10.0)}
ks.move(scene, anim, r.index, 7.0)                  # drag its key; it stops at its neighbours
ks.remove(scene, anim, r.index)                     # Home's move starts at 3 s again
```

## The calls

| Call | Does |
| --- | --- |
| `drop(scene, anim, thing, t, mode=None)` | at the frame nearest to `t` (half a frame goes up); on a key of the same track: that key takes the new state (`replaced`), its own move length, easing and the rules of its times stay; everything else is new, its own Label goes (said) |
| `preview(…)` / `preview_move(scene, anim, index, t)` | the same `Result`, no step written: the ghost bar, the red cursor |
| `move(scene, anim, index, t)` | a state's end, anything else's start; never past a neighbour |
| `remove(scene, anim, index)` | also tidies a camera path's line and a sequence's trail lines |
| `keys(scene, anim)` | every switched-on step as the bars draw it: `index, kind, label, role, track, start, end, instant, held, .at` |
| `sized(scene, anim, thing)` | the thing with its length read (a G-code program, an Assembly sequence, a drive). **A drag calls it once at its start** and passes the answer to `preview` / `drop`; `drop` reads it once more at its moment, because a program starts from where the axes stand there – it may end a little earlier or later than the ghost |

`Result`: `ok`, `refused` (words for the user), `index`, `role`, `track`, `start`, `end`, `replaced`, `changed`
{row: (start, end)} of every other bar that changes, `said` (sentences to show), `free` (seconds there are, when it is
too long).

**Undo:** no call makes an undo step. A button is an operator with `UNDO`; a drag writes once, at its release. Never call
`drop` / `move` at every mouse move – that is what the previews are for.

**Things:** `pose`, `home` (Back to CAD, whole), `camera(cam, cut=None)`, `orbit`, `view(name, percent)`,
`drive(name)`, `lead_to(name, percent / stop)`, `lead_whole(scene, name, back)`, `joint(scene, name, value)`, `program(path)`,
`show(ob, hide)`, `fade(ob, out)`. Every other kind: `Thing("WEATHER", {"wx_preset": "THUNDERSTORM"})` – the kind's id and the
fields of `FRAnimBlock` that differ from a new step's. A field a step does not have, or a value it cannot take, is a fault
of the caller: `ValueError`, before anything is written.

## What each kind is

Each file in `blender/steps/` says it with `Kind(time_line=OnTimeLine(role, track, …))`:

| Step | It is | Track |
| --- | --- | --- |
| Go to pose, Back to CAD | a state | `("motion",)`; also puts the parts of views and sequences back |
| Move joint, Move cylinder, Lift height | a state | `("motion", joint)` – the joint the cylinder or lift drives |
| Lead motion "From where it is" | a state | `("motion",)` |
| Lead motion from a typed % (the whole motion) | plays | `("motion",)` |
| Run G-code program | plays | `("motion",)` |
| Run motor | plays | `("motor", joint)` |
| Camera: Cut to, Move to | a state | `("camera",)` |
| Camera: Orbit, Ride along, Fly a path, Watch part | plays | `("camera",)` |
| Explode to view | a state | `("xview", view)` |
| Drive | plays | `("drive", the thing)` – two paths of one thing are one track |
| Assembly sequence | plays | `("parts", subassembly)` |
| Weather & time / Vessel at work | a state | `("weather",)` / `("vessel",)` |
| Fade out, Fade in | a state, 1 s of its own | `("fade", subassembly)` |
| Show, Hide, Screen | a mark | none |

A new kind without `time_line` is refused in words (`'Dance' does not say how it sits on the time line …`); in a list
it is left alone, and a drop beside it says so. A kind whose length follows from something (a program, parts) also
gives `read=` – `read(scene, b, before)`, `before` = the steps that start earlier –: it puts that length into the step's
`duration`.

## The rules

- **Related** steps never overlap: the same track, one under the other (a pose and one joint), or one that puts the
  other back (a full pose or Back to CAD and an exploded view). A pose saved as "joints only" does not touch the views.
- **Fill** (default): the move takes the whole gap. **Own time** (`mode="OWN"`, `thing.seconds`): held before it. Nobody
  stores which one it was: a state whose move starts where the one before ended *is* Fill (`Key.held` = False).
- **A drop between two states:** the later one starts at the new one from now on (one with its own time that starts later
  stays). The same state twice is a hold.
- **What plays is never cut or squeezed:** a drop inside it, or one too long for the gap, is refused with the seconds
  there are.
- **A state needs at least one frame to get there.** Dropped at 0 s it arrives one frame later, and says so: the start
  scene is the way to begin in a pose. A camera at 0 s is a cut (`cut=None`), anywhere else a move.
- **Two at the same moment:** a full pose and an exploded view may arrive together (the view starts one frame later, so
  Build plays it over the pose) – what g's saved scene needs. A pose and one joint at one moment are refused.
- **An exploded view's From %** follows what stands before it (0 % after a full pose), as long as it did before the edit;
  a jump somebody typed stays.
- **What the times cannot show is said** (`said`), never refused: two views or a view and a sequence at work at one time
  (a part in both follows only one), two fades likewise; a pose with parts moved by hand that a view moves on at its
  moment; a program that now starts from another place (Build works its length out again).
- **After a program or a sequence** the next move starts on the first whole frame after its last moment. Back to CAD less
  than 5 frames after an Assembly sequence arrives one frame late: Build sends the parts back one after another (open).
- **A pose and a view at the film's first two frames** cannot both be reached: from 0.08 s on it works. For g: the saved
  scene at the film's start is the film's **start scene**, not keys.
- **A running motor** and a pose may overlap (a spindle runs on): said, because a pose stores that joint too and the later
  one takes over – as Build has always done.

## Steps that start "after" or "with" another one

- A step the edit changes keeps its rule when the rule still gives the right moment; otherwise it becomes "At a time" /
  "Own time".
- **A step the edit does not change stays exactly where it stood.** When its rule would have moved it, the rule becomes the
  typed time, and `said` tells it: "'Orbit 90°' stays where it was: its “Lasts” is now Own time".
- "To the end" is allowed to follow a longer or shorter film (said: "… it now ends at 8 s"), except on the track that was
  edited, or when it would then run over what comes after it: there it keeps its time.
- A new step goes last in the list, so nobody's "one above" changes. One exception: a cut stands above the move that
  starts at the same moment, because Build takes steps with the same start in the list's order.

## Costs (4-core web machine, Blender 5.2.3 as a module, 25,036 objects, 20 – 40 steps)

| Call | Its own time, median (longest) |
| --- | --- |
| preview | 0.8 ms (2.0) |
| drop a pose | 1.4 ms (2.0) |
| drop a camera move | 2.0 ms (2.1) |
| drop a camera cut | 2.6 ms (2.8) |
| move a key | 2.3 ms (2.7) |
| drop on a key (replace) | 1.9 ms (2.0) |
| remove | 1.9 ms (2.0) |

The scene is never walked. **A camera cut costs one full scene update (0.14 – 0.18 s at 25,000 parts) after the call**, because
Blender works the whole scene out when a setting with an `update=` is written (`camera_mode`, a changed rule); the same
holds for the + button today. A pose, a view, a camera move, a drag: none.

## For the next parts

- **b:** `ks.drop(scene, anim, thing, seconds_of_the_playhead)`; show `refused` or `said`. `sized` is called for you.
- **c:** draw from `ks.keys`; a key is `Key.at`; drag with `preview_move`, write once with `move`. The lower bar end of an
  own-time state is a plain change of Start / Duration, not a call here. Bars of a kind with role "" cannot be dragged.
- **e (done):** see "Real speed" below.
- **g:** a saved scene = `preview` every state first, then `drop` them at one moment in one operator (one undo step). A new
  kind (labels, cards, music) = its own file with a `time_line`; what is no step (a music strip) does not go through here.

## Real speed (task 0856e; for b and c)

- **A step that lasts "At real speed"** keeps its length when its key is moved: it arrives at the new moment and starts as
  much earlier as the machine needs (`Span.own`). When there is no room, its Lasts becomes Own time and `said` names it.
- **"From the state before"** (Starts, `STATE`): the start is where the last related state or play before it ends
  (`related`, `covers` and "together" are the only judge, as above). A move or a drop beside it gives the rule up only when
  the start it asks for is another one.
- **The bars' colour / the diamond's words:** `real_speed.too_fast(scene, anim)` → `{row: Need}` of the steps with less time
  than the machine needs (`Need.seconds`, `.who`); empty and next to free while no joint has a speed. The words for one
  step: `real_speed.note(scene, anim, b)` → `(text, is it too fast)`. The answer is kept until something it was made from
  changes, so a draw may ask it.
- **Before a drop:** `preview(…).end - .start` against what the move needs is only known once the step is there; ask
  `too_fast` after `drop` and show the line then (nothing is refused, the owner's pick).
- **Every rule read in one place:** `animation.rules_of(anim)` (a `step_times.Step` per row, with its span and its real
  seconds) → `step_times.work_out(rules, fps)`. Never build those by hand.
- A new kind that moves joints says how far each goes: `ways(w, b)` in its file (`blender/steps/<kind>.py`, a
  `real_speed.Way`).

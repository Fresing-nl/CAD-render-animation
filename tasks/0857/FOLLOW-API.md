# How a joint follows – hand-over note (task 0857b)

A follower's value = numbers x its **top joints** (the ones at the end of its chain that follow nothing) + curves of such
sums. Before 0857b it was one number x one top, or one table. Everything below is in rad / m unless it says "as typed".

## Saved (`props.FRJoint`, additions only; nothing of an older project changes)

| Field | What |
| --- | --- |
| `curve` (`x`, `y` as typed: ° / mm) | the curve's points; empty = by `couple_ratio` |
| `curve_repeat` | after its last point (a turning leader: after a whole turn) it starts again, one step further when the last point is higher than the first |
| `follows2`, `ratio2` | a second leader and its number, added |
| `hold_at_limits` | it stops at its limits (when `use_limits` is on) |

`couple_offset_*` is added to a curve too. `couple_table` (tables the app writes: drums, cylinders …) is as it was and has
none of these.

## Set (`blender/joints.py`; each refuses with a `RuntimeError` in words and then changes nothing)

`set_curve(scene, j, points, repeat)` · `set_second(scene, j, name, ratio)` · `set_hold(scene, j, on)` · `set_follows` as
before (with a `ratio=` it drops the three). `more_of(j)` / `put_more(j, more)` = the three as plain data (copies, model
update, undo of a refused change).

A number typed in the panel (`typed(scene, j)`, called by the fields' updates) that `j` or a joint behind it cannot take
goes back to the last one that worked (`j["_good_follow"]`), with the reason in `_follow_error`. A leader that is removed or
becomes another type can leave a joint with too much at once: `refresh_couplings` then lets it go and says so.

## Ask – never `j.follows` or `chain_affine` alone

| Call | Gives |
| --- | --- |
| `tops(scene, j)` | the joints that move it, one or more |
| `value_of(scene, j)` | `follow_curve.Value`: call it with `{top: value}` |
| `map_from(scene, j, top)` | its value as a function of that one top while the others stand still |
| `worked_out(scene, j, {top: array})` | its value there |
| `played(scene, j, frames)` | its value per frame, from the tops' keys (for whatever Build writes) |
| `reach_of(scene, j, {top: (lo, hi)})` | lowest and highest value |
| `leaders(scene, j)`, `followers(scene, name)`, `follows_any(…)` | one step up / down the chain |
| `leader_words(j)` | "'Sun' and 'Ring'" for texts |

## Drivers

At most two per motion (its value channel + the delta channel), each one simple expression that reads only top joints; the
curve is the driver's own F-curve, read x 1000 or more (Blender takes a place within 1e-4 of a key for the key) (straight keys so close together that they stay within ~1 µm of the smooth curve, whose
slopes – Steffen's – never overshoot), a repeat its Cycles modifier. A repeat
that goes on (a Geneva wheel) is a curve that comes back + an even slope in the second channel: Blender's "repeat with offset"
was now and then a whole round wrong at whole turns (`Value.channels`; `merged` = the same as one curve, to read). More than that is refused
(`follow_curve.TooMuch`): two curves added up at most, no curve of a curve with two leaders. A mechanism or cylinder drives as
before behind such a joint.

## The web 3D page

A follower of two joints that both move parts gets `"sum": [{"t": [[joint, number, its value in the file], …], "c", "xs",
"ys"}]` in `ST.lead.joints` when the clips of its two joints do not add up by themselves (planets on a carrier, stops, a curve
of a sum): `core/web3d_lead.sum_value`, its twin in `fr_page.js` (lines marked `// [two]`, only in a page that needs them).

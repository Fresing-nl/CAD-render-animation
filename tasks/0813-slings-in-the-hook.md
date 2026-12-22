# 0813 – Slings and links that really hang in the hook

**Who:** worker · **Model:** Opus · effort High (new shapes, and the lift's sums must stay right) · **Status:** running (22 Dec 2026) · **Branch:** `claude/exciting-pasteur-l57zkh`
**Started by:** lead, 22 Dec 2026 (owner, on 0807a's pictures: "The hooks looks good, but slings dont hook around it")
**Area:** `blender/lifting_rig.py` (`_draw`, `_draw_wrap_spreader`), `core/lifting_shapes.py` (additive), their tests, tour, PC check, guide picture
**Not:** the hooks themselves (`lifting_model/hooks.py`, 0807) · the gear window and its pictures · swinging (0803) · points and slings in one set (0656) · the rating of drops (0812)

## Goal

In a close shot you see how the load hangs: a link or sling eye lies **in** the hook, goes round its steel, and the legs hang from it. Nothing runs through steel.

## Background

- **What the pictures show** (`tasks/0807/a/hook_AT-40.jpg`, `hook_CC-300.jpg`): four straight bars run to one point inside the hook's steel. The link is a thin ring that disappears in the hook; on the double hook nothing goes round either horn.
- **Why:** `_draw` is the simple drawing from the first rigging task. It draws a bar per leg to `h.hook` and a ten-sided ring of a few centimetres. 0807a made a real hook, so it shows now. 0807a's report has the same point: a small load's master link lies inside a big hook's steel (61 mm, AT-250 with 6 t).
- **Good shapes exist already** in `core/lifting_shapes.py`: `master_link`, the quad set, `shackle_of`, `chain_tube`, `round_sling`, sewn web eyes; slings round a part (0603) already lay a bight over the hook. Use them.

## Do

1. **One leg or two soft slings:** the eye goes round the hook's bowl, flattened where it bears. **Three or four legs, or chain:** a master link (four legs: with two intermediate links) hangs in the bowl, each leg ends in it. **Double hook:** the legs are shared over both horns.
2. **The size fits the hook:** a link that is too small for the hook's steel is drawn as the next size that fits, and the words say that this hook needs a longer link or a shackle.
3. **The other end too:** each leg ends round its shackle's bow; the shackle's pin goes through the lift point.
4. **The sums stay the sums.** First find out whether the hang counts the link's length today. If not, say so with numbers (leg angle and force with and without it) and make the drawing and the sums agree; a changed number goes in the changes text.
5. Every way to hang: the built-in gear, a set from the gear window, a spreader, slings round a part, two cranes on one load, the workshop crane, ball hooks. The slings follow the hook in a lift path, and the 3D page shows the same.
6. **Near and far:** the full shape near the camera only.
7. **Pictures for the owner's OK before queueing** (`tasks/0813/`, before beside after): AT-40 with 4 chains, with 2 round slings, CC-300's double hook, a ball hook with one web sling, the spreader, the shackle at the load.

## Done when

- [ ] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [ ] a test finds no sling, link, shackle or hook inside another (more than 1 mm) on the smallest and largest crane of each kind, with 1 – 4 legs
- [ ] forces and angles as before, or each difference explained in a table
- [ ] placing a load costs at most 0.1 s more
- [ ] a subagent that did not write it tried to break it (sizes, two cranes, undo, save and open)
- [ ] `changes/0813.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**State:** built, waiting for the owner's OK to the pictures (`tasks/0813/`); no full run yet.

### Design (as built)

- `core/lifting_hook.py` (no Blender): `measure` reads the hook's real steel from its mesh (any crane), `arrange` says what hangs in it
  (eye · link · master link with two links · both horns · a shackle in a double hook's hole) and how far below the hook point the legs
  start (`Plan.drop`), `hang_on` draws links, legs and shackles, near and far.
- `blender/lifting_inhook.py`: the same in the scene (one place for the gear's sizes, the hang and the drawing); `lifting_rig._draw` uses it.
- Slings round a part: `lifting_wrap.in_hook`; under a spreader `in_shackles` (a shackle in each bottom eye).
- Two or three cranes: `blender/lifting_multi_gear.py`. Hooks and load move against each other there, so a leg is stretched between its
  link and its pin (0.0 mm off along the slider, not stretched more than 0.3 %). On the 3D page those legs are lines that ride on both ends.
- Saved: one new field `FRMultiLiftCrane.drop` (worked out, not a choice).

### The sums (Do 4)

**The hang did not count the link before:** every leg ran straight from the hook point. Now a leg starts under the link. Measured with the
old and the new app (box, legs of 3 m):

| Lift | Leg angle · force before | now | Load lower by |
| --- | --- | --- | --- |
| AT-40, 1 chain, 4 t | 0.0° · 4.00 t | the same | 0.21 m |
| AT-40, 2 chains, 8 t | 25.7° · 4.44 t | the same | 0.21 m |
| AT-40, 2 round slings, 6 t | 25.7° · 3.33 t | the same | 0 |
| AT-40, 3 chains, 6 t | 29.4° · 1.85 t (2x), 17.2° · 2.90 t | the same | 0.36 m |
| AT-40, 4 chains, 8 t | 30.6° · 2.32 t | the same | 0.37 m |
| AT-40, spreader SB-10, 6 t | top 11.5° · 3.24 t, bottom 0.0° · 3.00 t | the same | 0.21 m |
| CC-300 (double hook), 1 chain, 4 t | 0.0° · 4.00 t | the same | 0.53 m |
| CC-300, 2 chains, 16 t | 25.7° · 8.87 t | 23.1° · 8.70 t | 0.35 m |
| CC-300, 3 chains, 12 t | 29.4° · 3.70 t (2x), 17.2° · 5.81 t | 26.6° · 3.72 t (2x), 9.0° · 5.42 t (tilt 10.0°, was 9.1°) | 0.39 m |
| CC-300, 4 chains, 16 t | 30.6° · 4.64 t | 27.0° · 4.49 t | 0.41 m |

- Double hook: the difference is the distance between the horns. The app keeps the hook as the crane model has it; on site it turns on its
  shank. The planned forces (C2 / C3, two legs carry) stay the rules they were.
- The other choice – a leg's length *with* the link in it – would change every angle (3 m legs would stand flatter); a sling set's length is
  given without its link, so the length is the leg's own.
- Shackles: a leg's length runs to the shackle's pin, as before, so the drawn chain is shorter by the shackle.
- With two intermediate links the drawn legs are up to 3 cm shorter than the sum (≤ 1°): the sum lets all four legs start at one point.


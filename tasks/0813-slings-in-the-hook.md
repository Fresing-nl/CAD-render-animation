# 0813 – Slings and links that really hang in the hook

**Who:** worker · **Model:** Opus · effort High (new shapes, and the lift's sums must stay right) · **Status:** done (22 Dec 2026) · **Branch:** `claude/exciting-pasteur-l57zkh`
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

- [x] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [x] a test finds no sling, link, shackle or hook inside another (more than 1 mm) on the smallest and largest crane of each kind, with 1 – 4 legs
- [x] forces and angles as before, or each difference explained in a table
- [x] placing a load costs at most 0.1 s more
- [x] a subagent that did not write it tried to break it (sizes, two cranes, undo, save and open)
- [x] `changes/0813.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**State:** built, `main` merged in (with 0816 and 0817), `[full run]` green at 1d59caba3; the owner's OK to the pictures (`tasks/0813/`) 22 Dec: "Looks good"; queued for the merge train.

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
- Three or four legs on a single hook: the sum lets all legs start at one point, the drawn intermediate links lean. The drawn legs are 8–21 mm
  shorter at 30° (4 m legs) and 27–70 mm (up to 2.6°) at 55° (3 m legs). The sums are the usual ones and stay.

### The independent tester (a subagent that did not write it)

All 12 cranes, 9 made cranes, 1–4 legs, chain / wire / round / web, 5–60°, up to 150 t, two and three cranes, undo and redo in the real app,
save and open, an older lift: **no crash, nothing left behind, no undo damage.** Fixed from its findings, each with a test:

- Two-crane lift: a changed sling, leg length or lift point was not noticed (drawn legs stretched) → "… were changed: Propose again".
- Two-crane lift: a removed crane or load left slings in the air → they go.
- A hook whose steel is not at its hook point → one line says so (six ways of moving the steel by 30–80 mm; before: silent).
- A thick chain on a light load got a shackle thinner than its links → the smallest shackle it fits in. Slings far too thick for a hook → said.
- A lift point whose part is gone: "Eigenvalues did not converge" → the point is named.

Left open (small, or outside this task):

- Web slings of 8 t at only 5° from plumb lie 8–10 mm in the link; a few sizes at steep angles 1.3–2.7 mm.
- A lift point put on a plain box, without an eye: the shackle stands 16–33 mm in the box (the pin goes through the point, as asked). Before it
  was half the pin.
- A two-crane lift whose **load is moved** after Propose: its legs are stretched by up to 26 mm until Propose again.
- A double hook does not turn on its shank: a load across the horns gets forces about 6 % too high (safe side).
- The ground check misses a load that would sink entirely below a raised surface (as before this task).
- No lifting plan hangs a load on the workshop crane yet; its hook's shape is tested with the same functions.

### Measured (4-core web machine)

- Nothing deeper than 1 mm: 9 cranes (smallest and largest of each kind and the double hooks) x 1–4 legs x chain, wire, round: 108 cases.
- Hang on the hook, before → now: AT-40 four chains 70 → 136 ms, two round slings 64 → 86, spreader 94 → 157, CC-300 four chains 228 → 320 ms: at
  most 0.1 s more. The first hang on a crane also measures its hook once: up to 0.4 s more (CC-300, two round slings: 155 → 534 ms).
- Dragging a hook with a load: 0.85 ms more a step (1.2 → 2.1 ms). `test_lifting_path_app.py`'s drag check gave another answer on a busy machine
  (also with the old code): it now counts a look's share of the time between two looks, limit 4 % instead of 5 %; it fails with looks 2.5 x as often.

**Model:** Opus · High – right (new shapes, the sums). **Subagents:** one, the tester above. **Sent back twice (22 and 23 Dec), queued again 23 Dec:** first the train was red in the crash-restart test (not this task's; 0832 has made
it steady since), then a conflict with 0803a (swinging loads) in `lifting_rig.py`. `main` merged in twice (0803a, 0824, 0833a, 0818a …); the
guide keeps both texts about a lift with more than one crane (the slings are drawn; Check does not check them). Found and fixed on the merged code: Propose
on a leaning deck could turn a shackle over an upright leg 60 – 95 degrees round, off the padeye's hole (new test, red before). The speed check
of a hang now leaves out Python's tidying up after earlier tests: 132 ms, limit 170. 108 lifting / gear / swing test files green locally, then a third `[full run]`, green at 94ad5ca51 (22 min).

**Runs before that:** two full ones. The first (a push meant as a lane run, but shared files made it full) was red: four checks still wanted 2 lines
on the 3D page of a two-crane lift (now 2 hoist ropes + 2 slings), one page check 6 pieces of gear (now 8: a shackle at each top eye of the spreader), one
rule on how numbers are stored; and `quiet`, a known flaky one. The second, `[full run]`, green. Found while merging 0817: a model update that draws the slings round a
part again forgot their place in the hook – kept with the sling now, tested both in the hook and under a spreader.

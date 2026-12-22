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

_Not started._


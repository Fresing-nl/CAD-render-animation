# 0300 – Study + prototype (findings only): soft and springy parts – rubber that squeezes, springs that compress – set up in a few clicks

**Who:** worker · **Status:** done 23 Nov (findings, report and page on the branch, not merged) · **picked 10 Dec 23:1x → 0648–0651** · **Branch:** `task/0300-study-soft-parts` (branch only, never merged;
every push `[skip ci]`)
**Started by:** lead, 23 Nov 2026 (owner's list, 23 Nov 19:39: "Simulated materials like rubber getting squished, spring
and such. And again, a way to add it with a few clicks or possibly a popup window with a few steps.") · **Model:** Opus ·
effort High
**Area:** findings only; prototype code in new files on the branch (e.g. `tools/soft_proto/`); reads `cylinders.py`,
`joints.py`, `flex.py`, `core/part_types_data.py` ("Springs", "Gas springs & shock absorbers"), 0282's `form_window.py`.
Clips and the page in `tasks/0300_page/`. Not a code slot.


## The owner's picks (10 Dec 2026 23:1x)

`0300 pick: A B C F` (the study's ★) – the owner cannot send example springs / bellows today, another day.
The report and the page stay on the branch `task/0300-study-soft-parts`.

**Agreed with the picks (lead's advice, 10 Dec 23:2x):** order A → B ∥ C → F; **D** not now; **E** (tyres) to the
Vehicles lane with 0598's picks; **G / H** later. Clips for the owner's OK before each claim. The spring reader was tried
on 4 invented springs only → 2–3 real catalogue springs / bellows from the owner (attached in a chat, never committed)
before A's design is fixed – the prep widens the invented set meanwhile. Finer rubber meshes only for parts set up as soft,
not a cache change for every model. A warning above a count of soft parts (≈ 0.1 s a frame for 200 on the web machine).
A prep session (**P0648**) re-checks the study (23 Nov) on today's app and drafts A's brief.
→ **0648** A springs and bellows · **0649** B rubber that squeezes · **0650** C gas springs and dampers as cylinders ·
**0651** F soft parts in the web 3D model.

## What to find out

A. **Kinds and how each moves:** coil springs (compression, extension, torsion – pitch changes, wire Ø and coil count
   kept; ground or closed ends), read from the CAD spring (outer Ø, wire Ø, turns, free length from its mesh) or typed;
   gas springs / dampers (two rigid parts like a cylinder?); rubber – bushings, buffers / bump stops, seals, mounts,
   bellows / gaiters (folding), tyres on the ground – squeezed with the volume kept (bulging) when two parts come closer.
B. **How in Blender** and the cost per frame on the 4-core machine, scripts off (CLAUDE.md 8: simple-expression
   drivers): a Geometry Nodes helix driven by the distance between the two seats, shape keys made at set-up, a GN
   squash with bulge, lattice / Simple Deform; what the clash check, the web 3D export, a model update and the render
   queue do with each.
C. **Set-up in a few clicks:** a function window with steps (0282) – pick the spring / rubber part → the two parts it
   sits between → Check → Done; found by itself from the part kind or name where possible.
D. **Prototype** on a small invented test model: a spring between two plates moved by a slide joint, a rubber buffer
   hit by a stop, a bellows on a cylinder rod – clips.
E. **Page:** a clip per kind, the cost, the set-up flow as a mock-up, ranked build tasks; pick ticks + Copy line.

## Done when

- [ ] Report + page on the branch; the lead publishes the page for the owner's picks → build tasks

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

# 0800, round 3 – still better, other ways, and quicker (lead, 22 Dec 2026)

**Owner on round 2's two pairs: "Better, but can still be even better, and look into ways of different ways and how to optimize it more."** Do not queue yet. Model for this round: **Opus · High** (performance work, and a choice between methods).

**What the lead sees** (`round2_2_sand_dirt.jpg`, `round2_3_gravel_grass.jpg`):
- The camouflage print is gone and the grounds have real detail now. Keep that.
- The sand still reads as a pale **stain or mist** on the dirt, not as sand that lies there: no thickness, no drift against a clod, no clean sand in a hollow.
- Gravel and grass fade through each other like glass. Real grass ends in tufts and runners, with single stones between the blades.
- From the crane the grass is one dull olive with a fine even speckle.

**The cost today:** 1.31 – 1.77 x `main`; every tile picture is packed into the project (6.6 MB). Already in: one look-up instead of two per picture (`toss`), and only the grounds of a tile are mixed.

## Step 1 – compare the ways (first, at most half a day; findings in `tasks/0800/WAYS.md`)

The same scene, two pairs, three cameras (eye, near, crane). For each way: a picture, render time, 3D view, memory, project size, what it cannot do. Look at how others do it, with links.

| Way | Idea |
| --- | --- |
| A · as now | everything worked out at every sample |
| B · **worked out once** | the mix (which ground, how thick) is painted once per terrain tile into a small picture, about 3 – 5 cm a point near the machine and coarser further away; a render only reads it. Made again when the paint changes |
| C · **real things on the border** | clods, stones, tufts and small sand heaps as light copies along the border (0628 has the rules, 0814 the grass), over a simpler ground |
| D · **real relief close by** | the ground near the camera gets true height from the tiles' height pictures, so sand fills hollows and stones throw shadows; flat further away |
| E · fewer look-ups | colour and height in one picture; at most two or three grounds a point; one colour far away; smaller pictures for far |
| F · ready-made borders | a few painted border strips per pair, laid along the line |

A mix is allowed. The lead's guess, to prove or drop: **B + C, with D only near the camera**, and E in any case.

## Step 2 – build the best one for sand – dirt and gravel – grass

1. **Sand lies on something:** thick in hollows and on the lee side of clods, thin at the rim, single grains outside; its edge catches the light and throws a small shadow.
2. **Grass ends in tufts**, runners and bare spots; stones lie between the blades. It takes 0814's grass colours, and patches of other greens and dry spots seen from the crane.
3. **Larger differences in one ground:** worn, damp, stony and smooth places over 2 – 10 m.
4. No repeat to see from the crane.

**Limits:** at most **1.25 x** `main` in the crane and near view, at most 1.5 x with the camera at 1.5 m; a light level at most 1.1 x, chosen by itself when the ground is far away; a saved project at most 1 MB bigger (the app's own pictures stay in the app; the travel check packs them when a project leaves the PC); painting stays live (one stroke at most 0.1 s more).

**Pictures for the owner's OK:** round 2 beside round 3, both pairs, three cameras, plus one at 1 m where sand meets a clod; and `WAYS.md`'s comparison picture. Then stop with "WAITING FOR YOU:". The other four pairs, wet, rain, snow, solid view, EEVEE and the fly-over follow after his OK.

**Still to settle before queueing:** the four tests that round 2 turned red. `test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` also failed on an untouched `main` on that machine: say whether it still does.

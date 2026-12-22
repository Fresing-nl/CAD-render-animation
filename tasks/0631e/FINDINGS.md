# 0631e – waterfalls and weirs: findings (16 Dec 2026)

Findings part of task 0631e (brief: `tasks/0631-water.md`, "0631e"). A prototype on a small test site, three looks of
the falling water, a weir as a structure, rendered in Cycles and EEVEE and timed against the same picture without
them. **Nothing of this is in the app yet**: the build waits for the owner's pick of the pictures.

Prototype: `tasks/0631e/proto_falls.py` (Blender 5.2.3 as a Python module; the river, the falls list and the water
are 0631a / 0631b's real code; the falls' objects and materials are the prototype's). Numbers: `numbers.jsonl`.
Pictures: `img/`.

## 1. The test site

80 × 56 m at 0.5 m: a valley along x, a plateau that ends in a rock step, a gentle reach, then a lower reach. One
river (5 m wide, 0.8 m deep) drawn with two points clicked twice: **a 2.05 m waterfall** at the rock step and **a
1.0 m drop** further down where the weir stands. 0631a's `falls` list finds both (place, top, bottom, height, width,
direction) – nothing new was needed in the core to find them.

## 2. The physics used (each a plain formula – no simulation)

- **The river's flow per metre of width** q = mean speed × mean depth of its parabola (2/3 × depth). The prototype
  used 1 m/s: q = 0.53 m²/s. (The build takes the river's Manning speed of the reach *above* the fall – today's
  `River.speed()` counts the falls' drops in its slope and would give too fast a river.)
- **The waterfall's sheet (the nappe).** At a free overfall the water at the lip is 0.715 × the critical depth
  yc = (q²/g)^(1/3) deep (Rouse 1936, "Discharge characteristics of the free overfall"; textbook, e.g. Chow,
  *Open-Channel Hydraulics*, 1959). So it leaves the lip at vb = q / (0.715 yc) = 2.4 m/s and falls as a thrown body:
  forward vb·t, down g·t²/2. For the 2.05 m fall it lands **1.6 m out** from the rock. Its thickness q / v thins as it
  speeds up (0.22 m at the lip, ~0.09 m at the foot). The sheet's curve is therefore right for any height and flow
  without a setting.
- **How white it gets.** A falling sheet takes in air and breaks up as it falls; the prototype makes it clear at the lip
  and whiter towards the foot, with see-through gaps in the lowest part ("broken water"). The break-up length grows
  with the flow (in the plunge-pool literature a break-up length of about 6·q^0.32 m is quoted after Horeni 1956 –
  *to be checked at its source before it becomes a number in the code*; here it would say a 0.53 m²/s sheet is fully
  broken only after ~5 m, so a 2 m fall is white at the foot but not broken through).
- **The weir.** A broad-crested weir passes q = 1.705·H^1.5 (SI; Chow 1959): the crest stands H = 0.46 m under the
  water upstream at this flow. The water thins over the crest, slides down the 1 : 1.5 glacis as a thin sheet and
  ends in a band of foam at the toe (a hydraulic jump; the build can size that band by Bélanger's
  y2/y1 = ½(√(1 + 8·Fr1²) − 1) and a jump about 6 × y2 long – USBR, Peterka 1958 – today it is a fixed 1.8 m).

## 3. What was built in the prototype

| Piece | How | Cost |
| --- | --- | --- |
| **Sheet** | a thin closed solid along the thrown path, 28 rows × 24 across (1,400 points); point attribute `fr_fall` = (m down along it, m across, 0 … 1 down) | 1 mesh, 1 material |
| **Foam at the foot** | a flat disc on the pool, 2.5 × the height long, as wide as the river + 1 m; foam patches with small bubble lines, thinning to its edge, see-through between | 1 mesh, 1 material |
| **Spray** (look C) | a scattering volume in a flattened ball at the foot, densest low in the middle, broken by noise | 1 object, a volume material |
| **Weir** | concrete: upstream face, 0.4 m crest, 1 : 1.5 glacis, 2.5 m apron, 0.4 m wing walls into the banks; **with gate**: two steel posts on the walls, a top beam and the gate leaf raised clear of the water | 3 (+5) box meshes, 2 materials |
| **Water over the weir** | a thin sheet 6 cm over the glacis from 1.2 m upstream to past the toe; the same material as the waterfall; foam band at the toe | 2 meshes |

**It moves:** the streaks run down the sheet and the foam drifts out from the foot by the object's `fr_t` = seconds, a
**simple-expression driver** (`frame / 25`) read by an Attribute node – works with Auto Run Python Scripts off, no
Scene Time in a node tree (CLAUDE.md §8). No simulation, no bake, nothing per frame in Python.

## 4. The three looks

| Look | The sheet | The foot |
| --- | --- | --- |
| **A – Clear** | glassy water with fine streaks; only the lowest part whitens | a thin ring of foam |
| **B – White water** | clear at the lip, white streaks growing downwards, see-through gaps near the foot | a foam patch that drifts out |
| **C – White water + spray** | as B | as B + a low mist at the foot |

Pictures (960 × 540; Cycles 32 samples, denoised; EEVEE 32 samples): `img/fall_<engine>_<look>.jpg` and
`img/weir_<engine>_<look>.jpg`, the weir with the gate `img/weir_cycles_white_gate.jpg`; side by side in
`img/compare_fall.jpg` and `img/compare_weir.jpg`.

## 5. Render time (≤ 1.3 × the picture without falls)

Web machine, 4 cores, no graphics card; 960 × 540; the best of 2 renders after a warm-up (`numbers.jsonl`).

| Look | Cycles, waterfall view | Cycles, weir view | EEVEE, waterfall view | EEVEE, weir view |
| --- | --- | --- | --- | --- |
| no falls (today) | 13.05 s | 13.24 s | 16.45 s | 17.84 s |
| A – Clear | 14.34 s = **1.10 ×** | 14.53 s = **1.10 ×** | 24.86 s = 1.51 × | 32.11 s = 1.80 × |
| B – White water | 13.91 s = **1.07 ×** | 14.89 s = **1.12 ×** | 27.84 s = 1.69 × | 40.05 s = 2.24 × |
| C – + spray | 16.92 s = **1.30 ×** | 16.35 s = **1.23 ×** | 29.69 s = 1.80 × | 42.13 s = 2.36 × |

- **Cycles: A and B are well inside 1.3 ×; C is right at the limit** (the mist volume costs ~0.2 × by itself), and its
  mist is faint – a thicker mist would cost more.
- **EEVEE: these times say little.** This machine has no graphics card: EEVEE runs on the processor's software
  OpenGL here, where every see-through layer and every noise detail is paid in processor time. On the owner's RTX
  3090 EEVEE renders a frame in a fraction of a second; whether the falls stay under 1.3 × there can only be measured on
  his PC (a PC-check line with a speed number, in the build). The build gives the falls an **EEVEE output of its own**
  (as the coolant liquid does, `liquid_eevee`): fewer noise details and no refraction, which also fixes the next point.
- **EEVEE draws the clear water dark** (A and the lip of B, C): glass-like water needs refraction, which EEVEE does not
  trace here – the sheet shows black where Cycles shows the sky in it. The EEVEE output above uses a see-through mix
  instead. (Also a fault of the prototype only: the weir's right wall came out blue in EEVEE – its faces point inwards.)
- **Today's picture (no falls) is wrong at a step:** the river's surface is drawn as a wall of water one grid cell wide
  (dark in Cycles, wavy white in EEVEE – the left pictures). The build removes that wall whatever look is picked, also
  for "Nothing".

## 6. The build after the owner's pick (proposal)

- **Core (`core/water.py`, additive):** the formulas above as plain functions with tests (`brink`, the nappe's path,
  `weir_head`, the jump); a river's saved choice per fall – **Waterfall / Weir / Weir with gate / Nothing** – kept by
  the fall's place along the river (a new optional river setting, `fields.json`); the app proposes **Waterfall above
  1.0 m, a weir from 0.3 m** (`FALL_MIN`) – the user changes it on the Water step's row (after 0631c, as the owner
  said). The flow of the reach above each fall (Manning without the falls' drops).
- **Scene (new `blender/maker_falls.py`):** the pieces of §3 per fall in "FR terrain water" (tag per fall, left out of
  the walks / clash check / sorting / web 3D as the water is), made again only when that fall changed, through 0631b's
  refresh (never during a brush stroke; nothing made by a live update – undo rules of CLAUDE.md §8); the river's own
  mesh cut where the sheet stands (today its steep step of one grid cell sits behind the sheet); the rock round a
  waterfall's lip painted Rock; the weir's ground cut for its concrete.
- **Tests:** the formulas against hand numbers; a site with a 2 m waterfall and a weir built, rendered small in Cycles
  and EEVEE; save / open / undo keep it; scripts off (simple expressions only); the time ratio measured.
- **Rows on the Water step:** after 0631c is merged (owner, 16 Dec).

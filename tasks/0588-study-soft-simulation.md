# 0588 – Study: cloth and soft things – NeDO and other solvers for clothes, slings, covers and more (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0588-study-soft-simulation`
**Started by:** lead, 10 Dec 2026 04:1x (owner 04:04: NeDO, https://zhoujingyu.com/nedo/ – "Could we use this later
when we work further on humans? Are there techniques we could [use] from it for other parts of simulation in Fresing
Render, or other better ways?") · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0588-study-soft-simulation.md`, `tasks/0588/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building anything into the app; copying code from any project into this repository.
**Running beside it:** 0583 – 0587 (findings only, no shared files).

## Facts the lead found (10 Dec 04:0x)

- **NeDO (Neural Deformable Optimizer)** – J. Zhou, C. Zhou, J. Cao (Dalian Univ. of Technology), M. Macklin,
  A. H. Chen (NVIDIA), 2026: a small learned iterative solver (~110k parameters) that minimises implicit Euler's
  incremental potential, trained without simulation data; cloth (single / multi-layer garments, self-contact),
  volumetric bodies, shells, tearing, glass fracture; the page reports ~65 effective FPS for a 45.4k-triangle two-layer
  outfit at 5 iterations on one GPU. Code `github.com/zhojyu/nedo`: **Apache-2.0**, Python, **Linux + NVIDIA GPU
  (CUDA 12)**, a "simplified implementation" without training; one checkpoint trained on garments + human motion.
  Re-read the page, the paper (`zhoujingyu.com/nedo.pdf`) and the repository yourself and quote the date / commit.
- The app's people today: `core/props_detail.py` / `blender/props_scale.py` – a posed skeleton with lofted skin and
  outfits as part of one mesh, mostly standing props for scale. Planned soft things: **slings round a part** (study
  0504: choke, basket, double wrap; round, flat web and chain slings). Rods we solve ourselves (`core/flex.py`, cables
  `core/paths.py`, drums `spool.py`); water: `core/liquid.py` (shallow liquid), `core/sea.py`.
- The owner's PC has an RTX 3090 (Windows 11); users may have no NVIDIA card (a tester has an AMD card; a Mac later –
  0586). Your session and GitHub's runners have no graphics card.

## Do

1. **NeDO in plain words:** what it needs (GPU, CUDA, PyTorch size, Linux), what it gives, its limits (simplified
   release, garments seen in training, contact with rigid parts, frame-to-frame stability), and whether it could run
   from the app at all (a helper process like `core/clash_pool.py`, WSL2 on Windows, a separate download) – and on
   PCs without an NVIDIA card.
2. **Other ways for the same jobs**, compared on the same table (speed, quality, contact, CPU / GPU, licence,
   maturity): Blender's own cloth / soft body (what it does well and badly for us), Vertex Block Descent (VBD), XPBD /
   position-based dynamics, IPC (contact guarantees), NVIDIA Warp / Newton (licences, Windows support).
3. **Where soft simulation would help Fresing Render** (one row each, value for the owner's users, which method fits):
   people's clothes in animations; **slings and web straps lying on a part's edges (0504)**; tarpaulins, covers, flags,
   nets; lifting bags; cable bend restrictors and soft hoses; anything in today's solvers (rods, cables, chains,
   liquid, sea) that one of these methods would make better or faster – say plainly where ours is already the right
   tool.
4. **One CPU prototype** (no GPU needed): a flat web sling draped over a box edge under a load, with the method you
   rank best for slings (e.g. VBD or XPBD in NumPy, or Blender's cloth in the bpy module): frames per second, does it
   lie flat on the edge, does it go through. Pictures 2560 px + a 100 % crop.
5. Proposed later tasks (file sets, model · effort, order, what the owner must decide) and **"Choices for the owner"**
   (≤ 4 questions, a ★ each).

## Done when

- [x] the report: In short, NeDO in plain words, the methods table, the uses table, the prototype with numbers and
      pictures, proposed tasks, Choices for the owner, "For the lead"; results in `tasks/0588/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Done by:** worker, 10 Dec 2026, branch `claude/cad-render-task-0588-0uhy1o` (the session's branch; the prototype code
is there in `tasks/0588/proto/`, not on `main`). Measured on the web test machine (4 cores, no graphics card). Nothing
outside `tasks/` was changed. **NeDO's project page and paper could not be opened from this session** (the host
`zhoujingyu.com` is blocked by the session's network; a fetch helper got the same): everything below on NeDO comes from
its code repository, `github.com/zhojyu/nedo` at commit `5f9e94f` (8 Dec 2026, "release training code"), read in full
where it mattered. The paper's own numbers (65 FPS etc.) are the lead's notes, not checked here.

### In short (for the owner)

- **NeDO is clever and free (Apache-2.0), but today it needs an NVIDIA graphics card.** Its code stops with "NeDO
  requires a CUDA GPU" without one, and it needs PyTorch with CUDA on top. It would run on your RTX 3090 (in a helper
  program, probably under WSL2). It would not run on the tester's AMD card, on a Mac, or on GitHub's test machines. Its
  ready-made weights learned from clothes on human bodies only (15 garments, 56 motions), partly with data whose licence
  is research-only. **Not now. It is worth watching for people's clothes later**: its authors are building it into
  NVIDIA's Newton engine.
- **For clothes, covers and slings, a classic solver is the safer base.** NVIDIA's Newton (Apache-2.0) has the best
  cloth method today (VBD). It also runs on the processor (Windows, Linux, Mac), but slowly there: **0.8 frames a
  second** for a 3,000-point strap, about a tenth of the speed of my small own solver.
- **Slings: 0504's geometric wrap stays the right tool for a loaded sling** (exact, 10–25 ms). A soft solver only adds
  the slack look: a sling lying on the deck, hanging slack, or before it is pulled tight.
- **The prototype works on the processor alone.** It drapes a 2 t web sling over a box edge and holds it at full load:
  - its own small solver (XPBD, plain NumPy) runs at **6.6–6.8 frames a second** (3 s of motion in about 13 s);
  - the sling **lies flat** on both faces (gaps of 1.1 mm at most) and **does not go through**, on a sharp edge, a
    rounded edge and when the sling crosses the edge at 30°;
  - **Blender's own cloth went 32–39 mm into the box** at every setting tried;
  - Newton's VBD did not go through either, but its strap curled up to 15 mm off the face and was too stretchy at
    10 rounds per step.
- **The load's weight cannot simply hang on a cloth.** Hung on the strap itself, 50 kg tore my solver's strap apart (the
  usual weak point of this kind of solver). The answer: the hang solver says where the sling's ends go, and the cloth
  only lays the strap.
- **Today's own solvers (hoses, cables, drums, chains, tracks, coolant, sea) are already the right tools.** None of
  these methods would make them better or faster.

### 1 · NeDO in plain words

**What it is.** A tiny neural network (about **114,000 numbers**; the weights file is 462 KB) that replaces the inner
loop of a classic cloth solver. Each time step, the classic method looks for the shape with the lowest "energy": the
cloth's own stretch and bend, gravity, contact and the push from its last motion (implicit Euler's incremental potential).
Normally a hand-made rule does that search, step by step. NeDO's network looks, per point, at how the energy pulls it now
and how it moved in the last two rounds. From that it picks a direction for every point, plus one step size for the
whole garment. It learned this **without any example simulations**: during training it was simply rewarded when the
energy dropped. Training took 48 min on one RTX 4090 (README).

What it borrows from the classic world:
- the energy terms (stretch, bend, contact, friction, stitches);
- the collision search;
- a safety step, "Divide and Truncate" (DAT, adapted from Newton's VBD code), which cuts any move that would carry a
  point through a surface.

So the network only speeds up the search; it does not invent physics.

**What it needs** (read from `environment.yml`, `pyproject.toml`, `nedo/config.py`):
- an NVIDIA GPU with CUDA 12. `resolve_device()` raises "NeDO requires a CUDA GPU", and CUDA graphs are used throughout;
- PyTorch 2.14.1 (the CUDA 12.6 build), NVIDIA Warp 1.18 (+cu12), NumPy, SciPy and trimesh;
- Python 3.14 in their conda set-up (3.12 or newer per `pyproject`);
- tested on Linux only.

PyTorch's CUDA build comes from pytorch.org (not reachable from here). It is normally well over 1 GB: an expectation,
not measured. Warp's Windows wheel is 136 MB (PyPI).

**What it gives:**
- clothes on moving human bodies: several garments in layers, self-contact, stitched panels;
- shown in the README's examples: volumetric soft bodies (a squishy ball, a teapot), a cloth on a turning sphere, and
  a robot folding a T-shirt;
- rigid bodies it touches are meshes with their own collision tree (`collision/body.py`, `joint_body.py`).

The lead's note from the paper is 65 effective frames per second for a 45,400-triangle two-layer outfit at 5 rounds, on
one GPU. Not checked here.

**Its limits:**
- **"Simplified implementation."** The first code came out on 6 Dec and the training code on 8 Dec. It is one week old,
  with no releases or versions yet.
- **One checkpoint, trained on garments and human motion.** The README shows it also works on things it never saw
  (volumetric bodies, stitches), but that is the authors' claim, not tried here.
- **A learned search is not a guaranteed one.** The default is 30 rounds a step (`config.yaml`), the page's speed is
  at 5 rounds, and how close it comes to the true lowest energy depends on the round count. "Through the surface" is
  still stopped by DAT.
- **Its training data** came from HOOD, ContourCraft, the VTO dataset and the **SMPL body model**. SMPL's licence is for
  non-commercial research. The weights were trained with it, so check before using them in a company app (not legal
  advice; their licences were not read here).
- Contact with rigid parts works, but "a sling pressed onto a steel edge at 2 t" is far outside what it was trained on
  (thin garments, light loads).

**Could the app run it?**
- Only as a **separate helper program**, the way the clash helpers run (`core/clash_pool.py`). It would have its own
  Python with PyTorch + CUDA, as an optional download, only on PCs with an NVIDIA card. Blender's own Python cannot
  take PyTorch's CUDA build in.
- On Windows it would probably need **WSL2** (the authors test Linux only; PyTorch and Warp do exist for Windows, so a
  native run might work, untested).
- On a PC without an NVIDIA card it does not run at all. A CPU solver is needed in any case.

**Verdict:** not now. Revisit when clothes on people are planned *and* NeDO is in Newton as `SolverNeDO` (the README
says that work is under way; newton-neural PR #8). Then it is one choice inside a solver that also runs without NVIDIA.

### 2 · Other ways for the same jobs

Speed was measured here on the strap of section 4: 3,133 points, 3 s of motion = 90 frames, on the processor. GPU speeds
were not measured (no card here).

| Method | Speed on the processor (measured) | Quality, contact | CPU / GPU, systems | Licence | Maturity | Fits us for |
| --- | --- | --- | --- | --- | --- | --- |
| **Blender's own cloth** (springs, implicit steps) | 8.4 fr/s (quality 10); 2.6 fr/s (quality 30, collision quality 5) | Fine for loose cloth, flags, wind. **Lost against tension:** a pulled strap went **32–39 mm into the box** in all 6 runs (sharp, rounded, 30°, quality 10 / 30). A slack strap still went 14.5 mm in and floated 1–8 mm above the faces. One mass for every point, so no heavy load | CPU, every system, inside Blender (nothing to install) | GPL (part of Blender) | Old and stable | Flags, curtains, a loose tarp in wind, baked once. Not straps under load |
| **Own XPBD** ("small steps", plain NumPy; the prototype) | **6.6–6.8 fr/s** (5 mm grid); 1.8 fr/s (2.5 mm grid, 12,025 points) | Lies flat, does not go through (section 4). Weak spots: a heavy load hung on the strap itself (tore), tension spreads slowly along a long strap, the strap 2.5 % narrower than drawn | CPU, every system, no new download (NumPy; SciPy for one banded solve, replaceable) | Ours (GPL) | Prototype | **Slings and straps with driven ends, covers draped once.** Our own code, so we can bend it to slings |
| **VBD** (Vertex Block Descent, Chen et al. 2024) in **NVIDIA Newton 1.8.0** | **0.78–0.83 fr/s** (20 steps x 10 rounds; Warp's CPU code) | Did not go through (1.7–1.8 mm squeeze). **Held a 50 kg load hung on the strap itself** (XPBD could not), but too soft at 10 rounds: 6–9 % stretch where 0.08–3 % is right. The side leg curled 9–15 mm off the face. Proper self-contact | CPU on Windows / Linux / Mac; NVIDIA GPU (Turing or newer) for speed. Warp wheel 136 MB on Windows | Apache-2.0 (Warp's CUDA parts: NVIDIA licence) | Newton 1.0 → 1.8 in 2026, a Linux Foundation project, monthly releases | **Clothes and self-contact later**, on NVIDIA PCs fast. Too slow on the processor for live posing |
| **XPBD in Newton** (`SolverXPBD`) | not measured | The same method as ours, on Warp | as VBD | Apache-2.0 | as VBD | Nothing more than ours for slings |
| **IPC** (Incremental Potential Contact): `libuipc` / `ipc-toolkit` | not measured. The papers report seconds per frame on the processor: an expectation | **The only one that guarantees** no going through and no tangling, even with thick layers | libuipc: NVIDIA CUDA only (Windows / Linux wheels). ipc-toolkit: CPU, every system, a 2–3 MB wheel, but only the contact parts, not a cloth solver | libuipc Apache-2.0, ipc-toolkit MIT | Research code, used widely | Proofs and stills where "never through" must hold. Not for animations of hundreds of frames |
| **NeDO** (learned search, section 1) | does not run without NVIDIA | Clothes quality like VBD (paper). DAT keeps it out of surfaces | NVIDIA CUDA only, Linux tested | Apache-2.0 code; training data partly research-only | One week old | People's clothes later, on NVIDIA PCs, through Newton |

Sources: PyPI for versions, licences and wheel sizes (newton 1.8.0, 11 Nov 2026; warp-lang 1.20.0; pyuipc 0.0.30;
ipctk 1.6.1). The READMEs of newton, warp, libuipc, ipc-toolkit and Gaia (raw files on GitHub, read 10 Dec). Newton's
README: "Linux (x86-64, aarch64), Windows (x86-64), or macOS (CPU only)".

### 3 · Where soft simulation would help Fresing Render

| Use | Value for the owner's users | What fits |
| --- | --- | --- |
| **Slings and web straps on a part's edges (0504)** | High: lifting plans are shown to clients and crews | **Loaded: 0504's wrap** (exact, ms). **Slack** (a sling lying on the deck, hanging before the lift, the bight over the hook): own XPBD with the ends from the hang. The prototype shows it lies flat on edges |
| **Tarpaulins and covers** (a machine shipped under a tarp, deck cargo covered) | Medium: transport and storage pictures | Draped **once** when made, then stored as a shape (a still, not per frame). Own XPBD for a plain drape; folds that touch themselves need self-contact (VBD) |
| **People's clothes in animations** (the walking operator at the tool change, 0156) | Low–medium: folds and sway add life; the outfits are drawn on the body today and do not look wrong | Later: a bake at Build (Newton VBD, NeDO on NVIDIA). Needs garments as meshes of their own (today they are part of the person's mesh). The biggest job of all the rows |
| **Flags, banners, curtains** | Low (site and fair pictures) | Blender's own cloth, baked: no hard contact, wind works |
| **Nets** (cargo nets, safety nets) | Low | A net is ropes: the rod solver (`core/flex.py`) or XPBD on a graph of lines |
| **Lifting bags / big bags** (FIBC, water bags) | Low | A drawn "pillow" shape first; a soft body with volume (XPBD) only if asked |
| **Bend restrictors, soft hoses** | Already done | A bend restrictor is rigid links: `flex_chain.py`-style. Hoses: `core/flex.py` (an exact elastic rod). **Ours is right** |
| **Hoses, cables, drums, drag chains, tracks** | Already done | Exact rods, catenaries and closed forms, solved for a whole animation at once. A cloth solver would be slower and less exact. **Ours is right** |
| **Coolant liquid, the sea** | Already done | Other physics (shallow liquid, wave spectra). These methods do not apply. **Ours is right** |
| **Clash check** | Already done | IPC's "continuous" checks exist in ipc-toolkit (MIT), but the clash check already follows the motion between frames (screw motion). No need |

### 4 · The prototype: a 2 t web sling over a box edge, on the processor

**Set-up** (`tasks/0588/proto/` on the branch: `scene.py`, `xpbd.py`, `run_*.py`, `measure.py`, `render.py`):
- **Strap:** 60 mm wide x 6 mm thick x 1.2 m long, 0.45 kg/m, a 5 mm grid (3,133 points, 5,760 triangles).
- **Box:** 0.6 x 0.6 x 0.8 m. The edge is sharp (2 mm radius, a flame-cut plate) or rounded (15 mm). Friction 0.3.
- **The motion:** one end is held (the sling's other side). The load end is swung down round the edge in 1 s, then
  pulled until the strap carries 2 t. The pull is fixed at 37 mm: the strap's stretch at 2 t (EA 650 kN, about 3 % at
  2 t, a planning number) plus the slack the round edge leaves. Then it is held for 1.5 s.
- **Every solver started from the same grid** and was judged by the same code. "Goes through" = the strap's middle
  inside the steel, checked on 28 points per triangle, so a triangle cutting the corner between its corners also counts.

**Own XPBD.** Each 1/30 s frame has 32 small steps. Each step does:
- the stretch along the strap: solved exactly, all 13 lengthwise chains at once in one banded solve;
- the rest (across, shear, bending): one Gauss-Seidel pass, colour by colour;
- contact with the box from its distance field, with friction;
- **edge contact**: the strap's edges against the box's edge.

**Results** (each run: 90 frames; the "squeeze" is how far the strap's 6 mm is pressed in – more than 3 mm would put
its middle through):

| Run | Frames / s | Goes through? (squeeze, mm) | Lies flat: gap on top / side face, mm | Off the edge ("tent"), mm | Stretch side leg / top leg (target ~3 % / less, friction) |
| --- | --- | --- | --- | --- | --- |
| Own XPBD, sharp edge | **6.57** | **no** (0.01) | 0–0.05 / 0.24–1.11 | 1.75 | 4.5 % / 0.3 % |
| Own XPBD, rounded 15 mm | **6.79** | **no** (0.10) | 0–0.00 / 0–0.80 | 0.24 | 5.6 % / 0.0 % |
| Own XPBD, sharp, crossing at 30° | **6.73** | **no** (0.98) | 0–0.32 / 0–0.95 | 1.61 | 4.0 % / 1.2 % |
| Own XPBD, sharp, 2.5 mm grid (12,025 points) | 1.82 | **no** (0.24) | 0–0.23 / 0.02–0.85 | **0.56** | 4.2 % / 1.1 % |
| Newton VBD (CPU), sharp | 0.78 | **no** (1.68) | 0–0.00 / 0–9.45 | 2.17 | 6.0 % / 7.4 % |
| Newton VBD (CPU), sharp, 30° | 0.83 | **no** (1.81) | 0–0.00 / 0–11.33 | 4.09 | 7.6 % / 8.6 % |
| Blender cloth, sharp (quality 10 / 30) | 8.41 / 2.62 | **yes** (38.0 / 32.3) | –26…7 / –22…9 | – | 2.0 % / 1.6 % |
| Blender cloth, rounded / 30° (quality 10) | ~8 | **yes** (37.5 / 39.1) | –28…9 / –28…10 | – | 2.1 % / 2.1 % |

(Negative gap = into the face. VBD ran with contact stiffness 1e9; with 1e5 the strap went 42 mm in, and with 1e7 its
middle went through by 1.2 mm. Its first run compiles Warp's code: 30 s once, then 1–2 s from the cache.)

What the numbers say:
- **It lies flat and does not go through** with the own solver in all four runs. Across the width the hanging leg is flat
  to 0.6 mm (median 0.2). Newton's strap stood 9–15 mm off the face across its width.
- **The "tent" over a sharp edge is the grid**, not the method. A 5 mm grid cannot follow a 2 mm round, so the strap
  stands 1.75 mm off; the 2.5 mm grid halves the gap to 0.56 mm at a quarter of the speed. A build would put fine points
  only where the strap meets an edge.
- **Without edge contact the strap cut the corner.** Points-only contact left a triangle 0.8 mm through the 2 mm edge,
  and 15 mm through at 30°. The edge contact fixed both.
- **Stretch is spread unevenly.** The friction at the edge holds the top leg (0–1 %), so the pulled side takes it all
  (4–5.6 % where 3 % would be even). Single short stretches at the corner reach 15–53 % (the 99th percentile):
  - 5 mm cells bending round a 2 mm edge;
  - only 32 small steps per frame.

  For a picture this is fine. For a tension reading, use 0504's numbers, never the cloth's.
- **Heavy load on the strap itself fails in XPBD:**
  - a 50 kg load hung on the strap (2.5 x 10⁴ times one point's mass) tore it: 535 % stretch, even with the exact
    lengthwise solve, because the contact is outside that solve;
  - 2 kg held, but swung 13–18 mm off the face after 3 s;
  - Newton VBD held the 50 kg, but 7 % stretched instead of 0.08 %.

  That is why the ends are driven.
- **Look at the pictures:** small waves along the strap's borders on the hanging side (0.6 mm). They come from the
  shear springs squeezing the width (60 → 58.5 mm). A build would use a proper membrane (triangle stretch) instead.
  The 100 % crops also show faint shading lines from the 5 mm triangles where the strap bends over the edge.

**Pictures** (`tasks/0588/img/`, Cycles, 2560 x 1440, and a 100 % crop of the corner of each):
- `a_own_xpbd_sharp_edge.jpg`: own XPBD, sharp edge;
- `b_own_xpbd_round_edge.jpg`: own XPBD, rounded 15 mm edge;
- `c_own_xpbd_slant30.jpg`: own XPBD, sling crossing the edge at 30°;
- `d_newton_vbd_sharp_edge.jpg`: Newton VBD, sharp edge;
- `e_blender_cloth_sharp_edge.jpg`: Blender cloth, quality 30, sharp edge – the strap is crumpled and vanishes into
  the box at the edge;
- `f_own_xpbd_sharp_edge_2.5mm.jpg`: own XPBD, 2.5 mm grid;
- `g_own_xpbd_slant30_wide.jpg`: the whole set-up.

All numbers are in `tasks/0588/results.json`.

### 5 · Proposed later tasks

| Task | Files | Model · effort | After | What |
| --- | --- | --- | --- | --- |
| **S1 Soft strap core** | new `core/soft_strap.py`, new `tests/test_soft_strap.py` | Opus · High | 0504's W1 (`core/lifting_wrap.py`) | The prototype made proper: a membrane instead of shear springs, fine points only near edges, contact against any part mesh (a box tree of the part, as the clash check's), the ends from 0504's wrap and hang. Tests: lies flat on a sharp, rounded and 30° edge, never through, the same shape twice. **No new download** (NumPy; the banded solve written out or `numpy` only) |
| **S2 Slack slings in the app** | `blender/lifting_wrap.py` (W3's), PC-check line, tour stop, guide | Opus · Medium | S1, W3 | "Slack" look for a sling before and after the lift, baked at Build, played back free |
| **S3 Covers** | new `core/soft_cover.py`, `blender/covers.py`, panel, tests, PC check, tour, guide | Opus · High | S1 | "Cover the selected parts" with a tarp: draped once, kept as a shape. Self-contact folds only if the owner wants them (then VBD) |
| **S4 Clothes on people (study first)** | findings only | Opus · High | the people lane; NeDO in Newton | Garments as their own meshes. A bake with Newton VBD (CPU everywhere, fast on NVIDIA) or NeDO (NVIDIA only). Your RTX 3090 measures |

Order: S1 → S2 (with the Lifting lane), S3 when covers are wanted. S4 not before NeDO is in Newton.
**Owner decides:** the four choices below.

### Choices for the owner

1. **Slings:** ★ **keep 0504's exact wrap for the loaded sling and add the soft strap only for the slack look** / soft
   simulation for every sling / no soft slings.
2. **The soft solver:** ★ **our own small solver** (runs on every PC, no download, 7 frames a second here) / NVIDIA's
   Newton (136 MB download, fast only with an NVIDIA card) / NeDO (NVIDIA cards only).
3. **Covers and tarps over parts:** ★ **yes, after the slings (S3)** / not needed.
4. **Clothes that move on the people:** ★ **later – study again when NeDO is part of Newton** / now / never (keep the drawn
   outfits).

### For the lead

- The session's branch is `claude/cad-render-task-0588-0uhy1o` (the environment's rule), not `task/0588-…`. It holds
  the prototype code (`tasks/0588/proto/`). `main` got only the report, `tasks/0588/results.json`, the pictures and
  the TASKS.md row, each `[skip ci]`.
- NeDO's page and paper are behind a blocked host for web sessions (`zhoujingyu.com`). If the paper's numbers matter,
  check them in the project chat.
- The free 50 kg run is the key finding for 0504's build. A cloth solver never carries the load in the app: the hang
  (G1's solver) does, and the cloth is laid with driven ends.
- Newton ran from a separate venv (`pip install newton==1.8.0 warp-lang==1.20.0`, 5 s). Nothing was added to the app's
  `requirements`.
- No subagents wrote code. One fetch helper tried NeDO's page and failed (blocked host).
- Runs: no GitHub test run (pushes are `[skip ci]` / `tasks/` only).

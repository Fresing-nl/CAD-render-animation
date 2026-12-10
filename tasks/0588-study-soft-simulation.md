# 0588 – Study: cloth and soft things – NeDO and other solvers for clothes, slings, covers and more (findings only)

**Who:** worker · **Status:** open – can start (findings only) · **Branch:** `task/0588-study-soft-simulation`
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

- [ ] the report: In short, NeDO in plain words, the methods table, the uses table, the prototype with numbers and
      pictures, proposed tasks, Choices for the owner, "For the lead"; results in `tasks/0588/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

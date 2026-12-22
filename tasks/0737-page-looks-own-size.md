# 0737 – 3D page: each look at its own size

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** (0735, 0736 merged) · **Branch:** the session's
**Started by:** lead, 23 Dec 2026, from study 0678, proposal C (`tasks/0678-web-3d-page-round-2.md`, section 4)
**Area:** `blender/web3d.py` (`Baker.tiles`, the looks loop), `core/web3d.py` (`box_uv`), tests. **Not:** `web3d_env.py`, `ui_web3d.py`, `fr_page.js` (0407 works there)

## Goal

Wood, bricks, sheet metal, concrete and a user's own picture material look on the 3D page as they do in the app.

## Why

Every look is baked as one square of 20 × 20 cm and repeated. A 1 m chequer of 4 × 4 squares became a plain white tile. Since 0736 the workshop goes along too, with bricks and cladding that repeat over metres.

## Do

1. A look that repeats at a size of its own (a picture material's `size_m`, the workshop's looks) is baked over that size; the others stay at 20 cm, bit for bit.
2. A look with no repeat, or a very large one: a sensible largest size, said in the report; no visible seam or pattern every 20 cm.
3. Sharpness: pixels per metre never below what is needed at the page's usual distance; the texture size setting still decides.
4. Limits: page size and export time at most 1.3 x on the crane, the workshop with the mill, and the 25k ship. Give all three before and after.
5. Marine looks, decals and mesh models with pictures of their own have own UVs already: unchanged.
6. Look at the workshop, a chequer, wood and brick in a real browser beside the app's render; pictures in the report.

## Done when

- [ ] the chequer comes out as a chequer (test) · unchanged looks byte for byte (test)
- [ ] one green `[full run]`, `changes/0737.md`, report, queued

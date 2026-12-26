# 0648 – Soft parts A: springs and bellows that follow their two parts (0300 pick A)

**Who:** worker · **Status:** brief later (lead) – after its **prep P0648** (can start) and the owner's **2–3 real springs /
bellows** (another day) · **Branch:** `task/0648-soft-springs-bellows`
**Started by:** lead, 10 Dec 2026 23:1x (owner's pick `0300 pick: A B C F`) · **Model:** Opus · effort High
**Area (to be fixed by the prep):** new files for the soft-parts family (e.g. `core/soft.py`, `blender/soft.py`,
`ops_soft.py`); additive: the Set-up window's kinds (`ui_setup.SETUPS` / `CHECKS`), `clash.HOOKS` / `ROW_HOOKS`, the
model update's after-update hook, `props.py`, `fields.json`. **New Soft parts lane** (0648 → 0649 ∥ 0650 → 0651).

## Scope (study 0300, pick A ★ – the brief is written from the prep's draft)

- The study's spring reader and deformer ("FR soft axial", Geometry Nodes on the part's own object, the two parts read
  with Object Info – no driver, no Python at play or render, works with scripts off and in the render queue) made real:
  **compression and extension springs** (the wire stays round, closed end turns keep their size, never shorter than
  solid), **bellows and folding boots** (cuffs found as the plain ends).
- Stored per part with the two parts it sits between (saved fields → `fields.json`; `core/compat.FAMILY_DATA`: the
  project stores choices); copies set up together; a model update reads the spring again.
- **Set-up in a few clicks** (owner's words 23 Nov): a kind in the Set-up window – the part (found by its kind: Springs,
  Bellows) → the two parts (found by touching) → Check (the numbers read, the length range in the animation, a squeeze
  test) → Done; and **Find springs and rubber** for a whole machine.
- The clash check leaves soft parts out and says when a spring goes solid or a bellows is pulled past its length.
- **A warning above a count of soft parts** (study: ~0.1 s a frame for 200 on the 4-core web machine; the owner's PC
  works parts side by side – expected, not measured); measured on the Stress model too (owner's note on 0297: very good
  performance also in heavy models) – nothing at set-up or play walks parts that are not soft.
- Clips (today | soft) for the owner's OK before the claim.
- **The owner's real springs:** 2–3 catalogue springs / bellows (e.g. Lee Spring, Misumi downloads; ground ends, a
  spring drawn squeezed in the CAD), attached by the owner in a chat in the claude.ai project – **never committed**,
  numbers only. The lead gives that sentence when he has them.

## Agreed with the picks (10 Dec)

Order A → B ∥ C → F. **D** (right-click "Make it springy…") not now. **E** (tyres on the ground) goes to the Vehicles lane
with 0598's picks. **G** (torsion springs, bending gaiters, twisting bushes) and **H** (springs that push back) later.

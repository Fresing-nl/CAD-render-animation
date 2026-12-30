# Review of 1007g – Railways together (second AI, Codex GPT-6, 30 December 2026)

**Verdict** — Faults. Follow-up needed before showing the combined line.

Detached Linux check on main `81467f07e`, then 0904f `2282de379`, 0904g `a047d7872`, 0905e2 `dff325921`, 0905g `d236961fd`, 0906c `814352e73`. Paths below start in `fresing_render/`.

## Faults

1. **The Dutch carrying wire goes through the tunnel roof.** On the test line below, ask `Overhead.at` at 1,080 m. Contact is at 5.478 m, apparently fine. Inspect `runs[].bearer` at 1,121.95 m. It is at 7.10 m, **0.90 m above even the highest inside point**. Six supports in the tunnel have posts 3.10 m from centre, outside the 2.90 m opening on that side. The overlap also puts a raised end at 7.60 m. Both problem lists are empty. With `us_main` even the nominal contact height is 6.70 m. See `core/rail_works.py:181–192`, `core/rail_tunnel_shapes.py:55–78`, `core/rail_wire_types.py:31–51,72–74`, `core/rail_wire_parts.py:134–143,472–499`. A successful contact query alone cannot prove the installation fits.

## Repeat the 3 km check

One straight NL main t1 from (0,0) to (3000,0), rail tops at zero, follow off. In metres add timber truss 400–520, tunnel 1000–1300, pit 1600–1640, stands 1690–1720, craneway 1950–2100. Branch right at 2350 through (2600,−14) to (2870,−14), side use, buffer there. Run `rail_net.work`, `rail_works.sites` at 0.5 m and default `rail_wire.Overhead`. All dimensions relative to rail tops unless stated.

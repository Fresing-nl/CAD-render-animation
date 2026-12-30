# Review of 1007g – Railways together (second AI, Codex GPT-6, 30 December 2026)

**Verdict** — Faults. Follow-up needed before showing the combined line.

Detached Linux check on main `81467f07e`, then 0904f `2282de379`, 0904g `a047d7872`, 0905e2 `dff325921`, 0905g `d236961fd`, 0906c `814352e73`. Paths below start in `fresing_render/`.

## Faults

1. **The Dutch carrying wire goes through the tunnel roof.** On the test line below, ask `Overhead.at` at 1,080 m. Contact is at 5.478 m, apparently fine. Inspect `runs[].bearer` at 1,121.95 m. It is at 7.10 m, **0.90 m above even the highest inside point**. Six supports in the tunnel have posts 3.10 m from centre, outside the 2.90 m opening on that side. The overlap also puts a raised end at 7.60 m. Both problem lists are empty. With `us_main` even the nominal contact height is 6.70 m. See `core/rail_works.py:181–192`, `core/rail_tunnel_shapes.py:55–78`, `core/rail_wire_types.py:31–51,72–74`, `core/rail_wire_parts.py:134–143,472–499`. A successful contact query alone cannot prove the installation fits.

## Repeat the 3 km check

One straight NL main t1 from (0,0) to (3000,0), rail tops at zero, follow off. In metres add timber truss 400–520, tunnel 1000–1300, pit 1600–1640, stands 1690–1720, craneway 1950–2100. Branch right at 2350 through (2600,−14) to (2870,−14), side use, buffer there. Run `rail_net.work`, `rail_works.sites` at 0.5 m and default `rail_wire.Overhead`. All dimensions relative to rail tops unless stated.

## Bridge, hall and clicks

2. **The bridge steel cuts the overhead line.** Build the truss with ground at −6 m, use Blender's BVH on the faces of `rail_work_shapes.build`, ray cast each segment of `rail_wire_parts.overhead` for exactly its length. Three segments hit steel, including the carrying line at (422.866, 0.169, 6.630) and (482.281, −0.166, 6.614). Shoot straight up the two mast axes at x 413.349 and 472.398, y −3.10. Steel crosses them at z 0.869 and 1.259. A centre ray every 20 mm also finds **5.884 m** at x 453.04, despite `room = 6.35`. The NL contact still clears. See `core/rail_bridge_shapes.py:436–453,490–518` (short trusses cap the end frame at 94%), `core/rail_wire_parts.py:179–190,470–499`. Same segment test at the tunnel gives 86 hits, counting segments, not separate wires.
3. **Doors open but the wire passes through the wall above them.** Add a default workshop rectangle x 1580–1740, y ±8 and use Doors on t1. First call opens two doors, second and third refuse, correctly. Openings are 4.4 × 5.4 m. Contact still crosses at 5.480 and 5.474 m, before counting the carrying wire. `blender/maker_rail_works.py:229–277` assumes wires stay outside. `core/rail_wire.py:250–283` has no such break within a track.
4. **A Dutch yard loses its supply in the default handover.** Use the invented `tests/test_place_prorail.py` place, pass `place.rails.worked` to `Overhead`. Compare `drawn[id].power` with `kinds`. t1/t2 agree, t4 is unpowered in both. **t3, t5, t6, t7** say 1,500 V wire but get none, without a problem. Conversely, Dutch use `side` gets `nl_portal` even though BESIDE-API says sidings get none. `core/real_rails.py:2778–2782` keeps power beside the net. `core/rail_wire.py:277–283` reads country and use. This is a handover test for 0906b, not a claim about its unreviewed UI.

The invented square retained the ProRail credit and 4.6 m zero. Its ≈40 m bridge spans on t1 and t2 remain in `drawn`, not `net.works`. The missing drawing button and undecorated map are already disclosed.

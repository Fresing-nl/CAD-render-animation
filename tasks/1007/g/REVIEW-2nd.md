# Review of 1007g – Railways together (second AI, Codex GPT-6, 30 December 2026)

**Verdict** — Faults. Follow-up needed before showing the combined line.

Detached Linux check on main `81467f07e`, then 0904f `2282de379`, 0904g `a047d7872`, 0905e2 `dff325921`, 0905g `d236961fd`, 0906c `814352e73`. Paths below start in `fresing_render/`.

## Faults
1. **Replacing a removed track silently sends the train the wrong way.** On the ProRail repeat below remove t2. Motion rightly says stop 3 has no track. Branch again at 2350 through (2600,+14) and (2870,+14) in line coordinates. The new track gets t2. Without touching the trip, the double-decker's final first-car centre changes from y −12.696 to +15.304 m, **28 m across**, no ride notes. `core/rail_net.py:147–152`, `core/rail_make.py:57–63`, `blender/rail_drive.py:316–337,410–415` reuse and resolve the same short ID. Undo restored the old route.
2. **Cut in two here silently loses half a bridge.** Use `maker_rails.split(scene,"t1",460)` on the 400–520 truss, with the three stops below. Only 400–460 survives. No work on the continuation replaces the missing 60 m. Repeat at 1450 instead. The pit moves correctly to t3 at 150–190, but stop 2 stays t1 at 1850, so the formerly valid ride is refused. A per-track `de_main` on t1 reverts to Dutch on the new half. Undo restored the ride. `blender/ops_maker_rails.py:410–424`, `blender/maker_rails.py:139–154,261–264`, `core/rail_works.py:515–530` select just one track for both ends. `blender/rail_drive.py:410–415` rechecks old distances without moving them. Use a straight control point at the cut for the button. On a two-point line an end selection cuts at halfway.
3. **Change leaves the new wagon behind in the film.** In Blender put an electric locomotive and two 60 ft container wagons down via the vehicle page, locomotive centre at 200. Take the middle vehicle in Send. Stop at t1 850, t1 1850 and t2 420. Change the wagon count from 2 to 3. `vehicle_rail.change` reports four, no warning. Build gives 7,883 frames. At frames 1 and 7850 the extra wagon stays at x 141.160 while the locomotive moves from 200 to 2760.034. Undo gives three on both lists. Redo gives four on the page and three in Motion again. `blender/ops_vehicles.py:359–381`, `blender/vehicle_rail.py:157–163,220–236` check road drives and rewrite marks. Motion still uses the original object list in `blender/rail_drive.py:219–229,542–551`.
4. **Motion takes a wagon the page says is separate.** With the same three vehicles, remove the ride but keep its cars. Move the last one back 2 m. Change sees two. Take the engine in Send. All three are taken and the separated wagon jumps 2 m forward. `blender/vehicle_rail.py:20,46–67` tests faces within 1.2 m. `blender/rail_drive.py:602–610,633–653` allows centre distance up to half both lengths plus 3 m.
5. **An electric train drives off the wire without a word.** Explicitly set t2 to `none` with `rail_beside.set_kind` before sending those three vehicles. `has("t2")` is false. `consist.fits` with `Track(wire=False)` says the locomotive needs a wire. The trip and Build give zero warnings. At frame 7850 the locomotive is 14 m to the right of the main line. `core/rail_drive.py:693–712` passes gauge, bend and grade only. `core/vehicles/consist.py:472–482` also needs clearance and supply. `blender/rail_drive.py:324–337` does not include wire choices in the ride cache.
6. **A double-decker hits the wall above a permitted door.** On the ProRail repeat choose 4.8 m eaves, Doors on t1, the ready Double deck intercity and the three stops. Both 4.20 m high doors are accepted. Build gives 5,926 frames, zero warnings. At frame 2999 compare the first car's evaluated two-deck passenger mesh at Near with workshop wall w4 in world coordinates. Blender BVH reports **289 intersecting triangle pairs**, also after reopening. The body reaches 4.717 m. Even the catalogue's 4.67 m fails `consist.fits` at 4.20 m. `blender/maker_rail_works.py:229–277`, `core/rail_drive.py:693–712`. At these dimensions the train itself clips through the entrance.
7. **Redo in Send deletes another stop.** Reopen Send on the three-stop train, press Ctrl+Z then Ctrl+Shift+Z. The working trip goes 3 → 2 → **1**. Enter would keep only the first. The stored three remained unchanged before commit. By inspection Esc discards the edits. `blender/hover.py:1269–1301` identifies both keys, `blender/ops_rail_drive.py:235–261,359–367` maps both to Backspace. This was the modal handler with synthetic key events. A completed change on Blender's undo stack did redo normally.
8. **The pit can disappear or leave a hole after removal.** Lay the pit first, then build the workshop around it and add doors. A downward ray at metre 1620 hits the uncut workshop floor at +0.001 m. Run `rails.update(scene)` and the ray passes through. Now remove t2 then t1. No net remains, yet the floor still has `FR Rail pit 1` and the ray misses. Undo restores the railway. `blender/maker_workshop.py:562–599`, `blender/rail_works.py:258–296`, `blender/rails.py:529–536,587–600`. The floor cuts refresh on a railway update, skipped when the last track goes.
9. **A missing group of masts sends the carrying wire underground.** In the standard invented 1 km ProRail place, group `beside` masts by track and pass sorted metres to `Wire.given`. t1's gap 262.11–562.13 yields a 299.63 m span. Minimum carrying line z is −14.90 m in the scene, t2 −14.99 m. The only warning concerns lateral displacement (6.39/6.40 m off centre). `core/real_rails.py:2863–2881`, `core/rail_wire.py:480–500,901–903`, `core/rail_wire_parts.py:493–499`. One supplied mast disables filling gaps. Sag grows with span squared. The drawn smooth line skips the lower bound used for the droppers.
10. **Both exact buffer clicks can fail.** Aim straight down from 50 m above either end on the ProRail repeat. `pointed` returns 3000.19 for 3000.185602 and 520.47 for 520.469844. Send says there is no way, Put says the track ends earlier. Both exact unrounded goals work. `blender/rail_drive_view.py:154–163` rounds to centimetres, `core/rail_net.py:1338` and `core/rail_drive.py:399–405` allow one micrometre.
11. **The Dutch carrying wire goes through the tunnel roof.** On the test line below, ask `Overhead.at` at 1,080 m. Contact is at 5.478 m, apparently fine. Inspect `runs[].bearer` at 1,121.95 m. It is at 7.10 m, **0.90 m above even the highest inside point**. Six supports in the tunnel have posts 3.10 m from centre, outside the 2.90 m opening on that side. The overlap also puts a raised end at 7.60 m. Both problem lists are empty. With `us_main` even the nominal contact height is 6.70 m. See `core/rail_works.py:181–192`, `core/rail_tunnel_shapes.py:55–78`, `core/rail_wire_types.py:31–51,72–74`, `core/rail_wire_parts.py:134–143,472–499`. A successful contact query alone cannot prove the installation fits.
12. **The bridge steel cuts the overhead line.** Build the truss with ground at −6 m, use Blender's BVH on the faces of `rail_work_shapes.build`, ray cast each segment of `rail_wire_parts.overhead` for exactly its length. Three segments hit steel, including the carrying line at (422.866, 0.169, 6.630) and (482.281, −0.166, 6.614). Shoot straight up the two mast axes at x 413.349 and 472.398, y −3.10. Steel crosses them at z 0.869 and 1.259. A centre ray every 20 mm also finds **5.884 m** at x 453.04, despite `room = 6.35`. The NL contact still clears. See `core/rail_bridge_shapes.py:436–453,490–518` (short trusses cap the end frame at 94%), `core/rail_wire_parts.py:179–190,470–499`. Same segment test at the tunnel gives 86 hits, counting each segment once.
13. **Doors open but the wire passes through the wall above them.** Add a default workshop rectangle x 1580–1740, y ±8 and use Doors on t1. First call opens two doors, second and third refuse, correctly. Openings are 4.4 × 5.4 m. Contact still crosses at 5.480 and 5.474 m, before counting the carrying wire. `blender/maker_rail_works.py:229–277` assumes wires stay outside. `core/rail_wire.py:250–283` has no such break within a track.
14. **A Dutch yard loses its supply in the default handover.** Use the invented `tests/test_place_prorail.py` place, pass `place.rails.worked` to `Overhead`. Compare `drawn[id].power` with `kinds`. t1/t2 agree, t4 is unpowered in both. **t3, t5, t6, t7** say 1,500 V wire but get none, without a problem. Conversely, Dutch use `side` gets `nl_portal` even though BESIDE-API says sidings get none. `core/real_rails.py:2778–2782` keeps power beside the net. `core/rail_wire.py:277–283` reads country and use. This tests the data passed to 0906b. Its UI was outside the review.

## Smaller points
15. **Works stack invisibly.** Repeat Add twice on the existing pit at 1620, stands at 1705 and craneway at 2025. Five works became eleven. Both new pits occupy 1607.5–1632.5, stands 1692.5–1717.5, crane rails 1985–2065. Removing just one leaves another. Both extra trusses at 460 were correctly refused. `blender/ops_rail_works.py:185–200`, `blender/maker_rail_works.py:37–45,87`, `core/rail_works.py:490–497` check only bridges and tunnels.
16. **A deleted track's choice jumps to another.** Set t2 to none, remove it, draw a new main from (10,100) to (800,100). It gets t2 and no wire despite being unrelated. The old trip was flagged as disconnected. `core/rail_net.py:147–152` reuses free IDs. `blender/rail_beside.py:381–385,435–447` retains overrides.
17. **A turnout click can work just once.** Use `tests/test_rail_drive_breakers.pair()`, start on a at 200, finish a 1400. In Send's modal handler hold picked node w1 fixed. Three separate presses at (200,150) take the detour once, then do nothing twice. At x 208 then 216 it goes straight then detours. `blender/ops_rail_drive.py:252–256`, `blender/ops_drive.py:20` reject any click within 6 px of the last, indefinitely. Backspace resets this. The underlying route change works.
18. **Three Add post calls at t1 735 give three support records at that metre**, no problem. Undo restored the original choices. `blender/rail_beside.py:410–421`, `core/rail_wire.py:515–516`. These are API calls. The visible mass of the overlapping parts was not counted.

## Repeat the 3 km check

One straight NL main t1 from (0,0) to (3000,0), rail tops at zero, follow off. In metres add timber truss 400–520, tunnel 1000–1300, pit 1600–1640, stands 1690–1720, craneway 1950–2100. Branch right at 2350 through (2600,−14) to (2870,−14), side use, buffer there. Run `rail_net.work`, `rail_works.sites` at 0.5 m and default `rail_wire.Overhead`. All dimensions relative to rail tops unless stated.

**ProRail repeat, all five together.** Use `tools/make_test_prorail._Rail`, six 500 m straights east from the fixture centre minus 1500 m, lower rail and ground 5 m, Main 1500 V, posts 3.1 m right at 30, 90, …, 2970. Supply the same invented map line every 50 m, 3100 m square, 1 m grid. Run `place_prorail.read` and `real_place.make`. Use the resulting net, both buffers and all 50 mast metres via `Wire.given`. Place the same works, right branch and hall in local along/across metres. No live location. The line in local projection measures 3000.186 m. All 50 support positions were present. Start the page's six-car double-decker at 205 m, nose 218.50. Send to 850, 1850, then t2 420. The ride takes 235.98 s. With a 4.20 m door it hits the wall above. Body triangles at frames 749, 2383, 3049, 3173 and 4276 had zero intersections with the truss, tunnel, pit, stands and craneway respectively.

The separate 1 km invented square retained the ProRail credit and 4.6 m zero. Its ≈40 m bridge spans on t1 and t2 remain in `drawn` only. These limits are already disclosed.

## Comparing the numbers

All lengths in metres. The track midpoint and the lower rail differ on a banked curve. The heights below use the midpoint unless indicated.

| Source | Reference and allowance |
| --- | --- |
| Common track | NL main gauge 1.435 between running edges. With 0.070 heads their centres sit ±0.7525 from track centre. Height at centre = low rail + absolute cant in mm / 2000. Main lines normally 4.00 apart. Proximity warning below min(3.50, 95% of the larger usual spacing) when vertical separation is below 5.50, with turnout exceptions. `core/rail_net.py:37–39,387–400,430–445,1767–1793`, `core/rail_types.py:35–45,105,186`. |
| 0906c map | Lower rail taken as NAP height minus place zero. Same cant convention. A difference over 2.50 separates crossings for routing. It proves nothing about headroom. The supply field gives no contact height. `core/real_rail_heights.py:329–334`, `core/real_rails.py:61,2614,2778–2782`. |
| 0904g structures | Shared bridge within 6.50 across and 0.60 vertically. Wants 6.00 over a railway **under** a bridge. On this timber truss the deck runs to ±2.75 and the frame gives as little as 5.884 above the middle. Tunnel half-width at least 2.90 beyond outer track centre, crown 6.20 + 0.24 × track centre spread. The quay crane runs on its own rails 18 apart at ±9, with tops 0.002 above rail level. `core/rail_works.py:22–26,177–192,268,354`, `core/rail_work_kinds.py:47`, `core/rail_hall_shapes.py:220–242`. |
| 0904f wire | Measured in the leaning track frame. Gates shared up to 9.50 apart, posts aim to clear each centre by 2.50, bow warning beyond ±0.55, last post 2.50 behind a buffer. `core/rail_wire.py:24–42,580–584,837–861`. |
| 0905g placement | First car centre within 2.50, gauge 1.435 ±0.010. Adds half a car to find the nose. Yard placement reserves 3 at an end and 12 behind a turnout. `core/vehicles/rail_stand.py:18–21,70–81`. |
| 0905e2 Motion | Uses the nose. Taking a train looks within 2.00 at centre and front. Gauge warning beyond 0.006. No corresponding door or supply check on the ride. `blender/rail_drive.py:662–677`, `core/rail_drive.py:693–712`, `core/vehicles/consist.py:466–482`. |

### Which wires actually cross the structure?

On the straight line with synthetic ground at −6, repeat #12 for each kind. First three columns are the design heights at an ordinary mast and the post distance from centre. Sample contact in the tunnel every 0.10. Last two columns count wire segments hitting faces, including droppers and raised ends. A zero cannot rule out a solid support clash or a wire wholly above a roof. See `core/rail_wire_types.py:31–106`.

| Kind | Contact | Carrying wire | Post | Lowest tunnel contact | Truss hits | Tunnel hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| nl_portal | 5.50 | 7.10 | 3.10 | 5.473 | 3 | 86 |
| nl_fast | 5.50 | 6.90 | 3.10 | 5.473 | 10 | 85 |
| nl_old | 5.50 | 7.10 | 3.10 | 5.473 | 3 | 84 |
| de_main | 5.50 | 7.10 | 3.10 | 5.469 | 9 | 61 |
| be_main | 5.30 | 6.95 | 3.10 | 5.275 | 11 | 66 |
| fr_main | 5.50 | 6.90 | 3.10 | 5.472 | 11 | 63 |
| uk_main | 4.70 | 6.00 | 3.10 | 4.673 | 0 | 12 |
| us_main | 6.70 | 8.10 | 3.10 | 6.673 | 16 | 13 |
| tram_arm | 5.50 | — | 2.10 | 5.376 | 0 | 33 |
| tram_ropes | 5.50 | — | 4.20 | 5.376 | 0 | 20 |
| plain | 5.50 | 7.00 | 3.10 | 5.473 | 7 | 84 |

On the 3 km ProRail repeat, Dutch contact was present at every sample (about 0.10 apart) to both buffers, including the turnout. Height on t1 was 5.473–5.588, on t2 5.475–5.591. Largest lateral offsets were 0.370 and 0.339.

The open and covered third rails have no overhead. Their contact faces are +0.076 and +0.175, their centres 0.405 and 0.700 from the nearest running edge. Both interrupted t1 at 2349.145–2361.146 around the turnout and began on t2 at 12.034. See `core/rail_wire_parts.py:590–622`.

## Done when, line by line

- **One line with all five** — Both lines built and reopened in Linux Blender 5.2.3 via bpy. I passed the assembled net, tunnel included, to `rails.put`, then made the hall. Five works, one Motion step and three stops survived. The map repeat kept six cars and 50 mast records.
- **Wire over the bridge, through the tunnel and into the hall** — Continuous Dutch contact, failed physical clearance (#11–13). A gap in supplied masts makes things worse (#9).
- **Does the train fit?** The double-decker cleared the sampled bodies of the works but struck the low hall (#6). The ride also missed a loss of power (#5). See the train comparison below.
- **First, second, third stop** — With the three-car goods train in #3, `SendTool.click` successively showed 641 m / 89 s, 1,641 m / 200 s and 2,561 m / 314 s. After Build, `tests/test_rail_drive_app.py:66` checked wheels against rail heads on 19 frames from 1 to 7850 including the portal and turnout. Worst errors were 0.711 mm sideways and 0.766 mm vertically, both below 3 mm.
- **Ends and turnout by hand** — From t1 2100, full throttle at 30 Hz, steer right for ten ticks and release. Repeat with left at 1 s, then again with right at 2 s. The three runs stopped at (2869,−14), (2999,0), (2869,−14), each about 1 m short. The recorded drive replayed the choice. See `core/rail_hand.py:28–33,94–104,175–185`. Send has separate click failures (#10, #17).
- **Repeating Add and Doors** — Truss and doors refused duplicates. Pit, stands, crane rails and posts stacked (#15, #18).
- **Undo** — Explicit Blender undo pushes and undo restored the branch, split line, train and works. Removing the pit alone filled the hole and undo opened it again. Redo restored the wagon mismatch (#3). Send's own history failed (#7).
- **Scope and privacy** — No extra feature outside the brief stood out. Found no private equipment, personal paths or secrets in the reviewed changes and picture survey.

### Ready trains and Motion

From t1 metre zero, use `blender/rail_drive.py:466` to settle the train forward, then `core/rail_drive.drive` to each exact buffer in turn. All 12 routes for the six available page trains succeeded without notes. Calling `consist.fits` with `Track(outline=(4.4,4.2))` flagged height for every one. Six other catalogue entries already await designs. See `core/vehicles/train_uses.py:279–307`.

| Page train | Length (m) | Widest × highest stowed outline (m) |
| --- | ---: | ---: |
| Long container | 410.67 | 2.90 × 4.25 |
| Regional pair | 119.12 | 2.88 × 4.65 |
| Double deck intercity | 162.00 | 3.02 × 4.67 |
| Intercity with locomotive | 230.18 | 2.90 × 4.25 |
| Night | 203.78 | 2.90 × 4.25 |
| High speed | 200.32 | 2.95 × 4.59 |

Motion has its own seven choices (`blender/rail_drive.py:43–52`). All routed from t1 300 to t2 420 with two wagons where selectable. Stowed heights were 4.25 m for both goods trains and the lone engine, 4.65 regional, 4.75 intercity, 4.67 double deck and 4.59 high speed. The 4.75 m outline even exceeds the sampled British contact minimum of 4.673 m. A physical strike there remains unproved.

## What I could not check and why

- **Exact future merge.** In a detached copy I combined the five heads in the order above. For conflicts I retained both unregister calls for `rail_beside` and `ui_rail_works` in `__init__.py` and both `_follow` and `_trains` hooks in `blender/rails.py`. I kept the current side of conflicting lists, guide and tour tooling. Release, compatibility lists and Windows were outside this Linux check.
- **Whole film clearance.** The body samples, wire segments and post axes can prove a hit. They cannot certify every moving part at every frame. Synthetic ground and ProRail fixtures leave real hills and live downloads untested. The modal checks used synthetic events, with the turnout pick held fixed for #17. No physical mouse or GPU check.
- **Test scope.** 441 passed in 613 s locally across `tests/test_{maker_rail_works,rail_works,rail_wire,rail_beside_scene,rail_drive_app,rail_drive_faults,train_page,place_prorail,nasty_prorail,real_rails}.py`. No GitHub run. Only this review was pushed.
- **Model.** Codex GPT-6. The picker variant and actual effort were unavailable to verify. High is appropriate given the silent route changes and plausible-looking clearance failures.

## Fix rows by branch

Sizes estimate the change including a regression test. S is local, M touches several functions, L crosses systems. Numbers refer to findings above.

| Branch | Title | Files | Size |
| --- | --- | --- | --- |
| 0904f · `claude/hopeful-brown-t9vzhl` | Retire wire choices on deletion and carry them across cuts (#2, #16) | `blender/rail_beside.py`, `blender/maker_rails.py`, `core/rail_net.py` | M |
| 0904f | Refuse duplicate posts (#18) | `blender/rail_beside.py`, `core/rail_wire.py` | S |
| 0904f | Limit unsupported spans and check vertical sag with given masts (#9) | `core/rail_wire.py`, `core/rail_wire_parts.py` | M |
| 0904g · `claude/determined-brown-3yiers` | Preserve both parts of a work on a cut or refuse the cut (#2) | `core/rail_works.py`, `blender/maker_rails.py` | M |
| 0904g | Refresh pit cuts on hall creation and last track removal (#8) | `blender/maker_workshop.py`, `blender/rail_works.py`, `blender/rails.py` | M |
| 0904g | Guard repeated hall and quay works (#15) | `core/rail_works.py`, `blender/maker_rail_works.py` | S |
| 0904g + 0904f | Fit the whole wire installation to tunnel and truss (#11–12, already assigned to 0904i point 1) | `core/rail_{works,bridge_shapes,tunnel_shapes,wire,wire_parts}.py` | L |
| 0904g + 0904f | End or clear the installation at workshop doors (#13) | `blender/maker_rail_works.py`, `core/rail_wire.py` | M |
| 0905e2 · `claude/gracious-clarke-k68n2l` | Preserve stop identity across cuts and track replacement or invalidate the trip (#1–2) | `core/rail_{net,make}.py`, `blender/{maker_rails,rail_drive}.py` | L |
| 0905e2 | Check actual supply and door openings on the route and refresh cached rides (#5–6) | `core/rail_drive.py`, `core/vehicles/consist.py`, `blender/rail_drive.py` | L |
| 0905e2 | Keep buffer picks in bounds (#10) | `blender/rail_drive_view.py` | S |
| 0905e2 | Separate redo from undo and accept later turnout presses (#7, #17) | `blender/ops_rail_drive.py`, `blender/hover.py` | M |
| 0905g · `claude/exciting-allen-imlyla` | Update or block Change on a train used in Motion (#3) | `blender/{ops_vehicles,vehicle_rail,rail_drive}.py` | M |
| 0905g + 0905e2 | Use one coupling distance for Change and Take (#4) | `blender/{vehicle_rail,rail_drive}.py` | S |
| 0906c · `claude/funny-archimedes-0xgkwd` + 0904f | Pass explicit supply through to the wire choice before using defaults (#14) | `core/real_rails.py`, `core/rail_wire.py`, `blender/rail_beside.py` | M |

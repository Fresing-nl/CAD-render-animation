# From a drawing to a cab (for 0883c and d)

Read `cabs/long_round.py`, then `cabs/site.py`: the second took a tenth of the time of the first because everything below was known.

**The order that works**
1. Maker's drawing, front and side. Scale it by two printed sizes. Write tables: front line `(z, x)` in the middle, half width, back wall, roof, screen, door, windows, arch, lamps. x = 0 at the front axle, z = 0 on the road.
2. Put the tables in `tools/cab_measure.py` (`SIZES`, `STEPS`) **before** building. It says in 10 s what is off by more than 30 mm.
3. `Body` = the core: screen, doors, sides, roof, back. Below the screen it stands 40 – 80 mm **behind** the real front and is dark.
4. Every front piece is a block of its own before it: `B.piece(low, top, back, front line)` + `c.shell(...)`: the hatch (goes with the cab), the bumper and the steps (`fixed=True`, stay on the frame).
5. In each block cut the small things first (lamp, mouth, pockets), the big panel last: what is cut is taken away from what follows. `lift=` moves a piece out or in: that is the step in depth.
6. Behind every opening something dark or real: `mesh`, `across`, `upright`, `radiator`, `backing`.
7. `c.suspension(...)`, `c.back_wall(...)`, `c.inside(...)`, mounts, `c.done(...)`.
8. Look: `tools/cab_sheet.py shots <kind> --grey --shots corner,face`. If the pieces are not told apart in grey, no paint will help.

**What fooled the eye**
- One skin with holes looks like a toy however exact its outline is. Pieces with 10 – 30 mm between their surfaces made the difference, not more triangles.
- Paint between screen and grille needs a break: a band, a notch, a tray round the grille.
- Bumper corners that bulge look like a toy: small radius (≤ 20 mm) at the top edge, two pieces above each other.
- A crease is a bend 35 mm wide with extra lines through it (`FOLDS`). Thinning must keep those lines: `tol` ≤ 0.0011.
- Panes 10 – 14 mm behind the skin, in a black border; the whole pane, border included, is what a drawing shows.
- The black band (`COWL`, `HEADER`) must reach round the corner to the door joint.

**Traps**
- A block's core must not be deeper than the block, or its corner folds over itself and shows a black slit. Check: no triangle's normal against the field's (the test does it).
- `s2` cutters reach only the outer 0.55 m of each side; for something right through use `cutter(..., SIDE, -1.7, 1.7)`.
- `sheet()` functions return `(3, u, v)`.
- A clear cover hides everything in a grey picture: the tool leaves it out.
- Light level: whatever is long and thin (blades, frames, hoses) goes on the list `FAR`, else it eats the 2,500 triangles.

**Numbers**: a cab takes 4 – 7 s to make at Close-up, 12 – 18 s at Normal (thinning), 5 s at Traffic. Baked once by 0883a.

**The tools**: `cab_sheet.py shots` (any place, `--grey --bare --pose tilt=1,hatch=1 --level --dusk`), `cab_measure.py` (tables, cuts), `cab_sheet.py page --out …` (all pictures and the page; only what is missing).
- An edge rounded to less than ~20 mm must lie on the true shape (`onto`, `_true` in `cab_kit.py`); smoothing alone leaves it wavy. A pressing never runs over such an edge: it folds (`shield(ends=, to=)`).
- Let `test_nothing_of_the_cab_goes_through_the_frames_parts` run after every change of bumper, hatch or pivot: tilting and springing find what no picture shows.

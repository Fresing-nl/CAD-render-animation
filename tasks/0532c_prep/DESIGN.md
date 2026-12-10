# Prep 0532c – the tensioner as a GRIP on the one cable: design

**Prep session:** Claude Code on the web, 10 Dec 2026 (main at 0.2.448). Prototype on the branch `prep/0532c-grip`
(never merged). Read with the picks table at the top of `tasks/0532-study-one-continuous-cable.md` (pick 2 = grip ★,
notes n4 two tensioners in a row, n5 pads close on the cable) and 0532b's report.

## In short (for the owner)

- **It works in the prototype.** On the lay test line with a Ø 100 cable, both tensioners' top tracks close 20 mm and
  their pads touch the cable (gap 100.00 mm), the cable runs dead straight through both grips (4490.00 mm at every
  point, at frames 1, 126 and 251 of the 10 s lay), and Build takes 0.73 s – the same as without grips.
- **What the grip changes:** with the tensioners' own cable rollers left out of the route, today's cable runs
  **0.6–1.0 m below the pads**, straight through the tensioner frames (the study's "slanted across them"); with the
  grips it is held on the pads' line through both tensioners. With the rollers in the route nothing moves: at Ø 120
  the study's numbers stay exactly (layback 30.0 m, top 6.12 kN, bottom 3.04 kN).
- **The pads close by a joint:** a slide joint on the top carriage (the user's own, or one the app makes) is set to
  "open gap − cable Ø". Made after the tracks, the top track follows it exactly (links 0.000 mm off their loop).
- **Five questions for you** at the end (★ = my recommendation).

## What was measured (4-core web machine, Blender 5.2.3 as a Python module, test_lay.step Draft)

Probe scripts in this folder: `probe_squeeze.py` (the four tracks, the squeeze joint made after them),
`probe_grip.py` (grips on, Ø, Build; env `DIAM`, `GRIP=0/1`, `NOROLL=1` = the tensioner rollers taken out of the route).

| Case | Cable middle through the grips (mm) | Pads (bottom / top face) | Sea end | Build 10 s |
| --- | --- | --- | --- | --- |
| Today, Ø 120, as 0532b draws it | 4500.0 (4499.8 at T2's inlet) | 4440 / 4560: touch (the CAD gap is exactly 120) | 30.0 m · 6.12 / 3.04 kN | – |
| Grip, Ø 120 | 4500.00 everywhere | 4440 / 4560 | 30.0 m · 6.12 / 3.04 kN (unchanged) | 0.73 s |
| No grip, Ø 100 (pads closed by hand) | 4490.0, 4489.89 at T2 | 4440 / 4540 | 29.96 m · 4.25 / 2.11 kN | 0.77 s |
| Grip, Ø 100 | 4490.00 everywhere, all frames | 4440 / 4540 = 100.00 gap | 29.96 m · 4.25 / 2.11 kN | 0.75 s |
| No grip, tensioner rollers not in the route, Ø 100 | **3491 … 3934** (0.56–1.0 m under the pads) | – | 29.10 m + "bends over the end of the chute" | 0.73 s |
| Grip, tensioner rollers not in the route, Ø 100 | 4490.00 everywhere, all frames; a **16.9° kink** where it comes down from the guide sheave into tensioner 1 | 4440 / 4540 | 29.76 m · 4.22 / 2.08 kN | 0.73 s |

Other numbers:
- Add track on the test line: 0.15–0.18 s per track (4 tracks), their speed = the cable's joint, the right way (flip
  +1) – already today (`tracks._default_speed`).
- Gripping run read from the tracks' stored loop table + the pad's own mesh: pad height 120 mm (pin line → pad face),
  gripping length 998 mm (the overlap of the two runs' pad faces), outward normal +Z (bottom track), runs along −X.
- Squeeze joint made after the four tracks: 0.05 s; set to 30 mm → the top track's carrier and pads move exactly
  30.0 mm, its links stay on their loop (0.000 mm).
- The prototype's `core.paths.solve_frames(grips=…)`: 7 new tests (`tests/test_paths_grip.py`, 0.2 s); 104 tests of
  `test_paths_core.py` + `test_paths_lay.py` still pass.

## Design

### 1. What a grip is

A **GRIP** is a new contact kind of a cable (`FRCableContact.kind`, the enum's last item): a tensioner whose two
tracks' gripping runs face each other across the cable. Along the grip the cable is **a straight piece fixed in the
tensioner**: from the entry to the exit of the overlap of the two rows of pad faces, its middle `Ø / 2` off the fixed
side's pad faces (both sides close: on the middle plane). The pads close on the cable's Ø by a slide joint (the
"squeeze"). The tracks keep running with the cable's joint, as today. The tension steps at each grip.

The tensioner's own cable rollers (in and out) stay ordinary contacts (SHEAVE / ROLLER as read); with them in the route
there is no kink at the grip's mouth. Without them the cable comes into the grip with a kink (16.9° on the test line):
a note names it ("the cable bends 17° into 'TENSIONER 1' at its first pads – its inlet roller is not in the route"),
and 0532d's MBR check counts it as a bend of radius 0.

### 2. How a grip is made – three ways, the same result

1. **Add track along a cable** (4 Motion > Tracks and belts > Add track): when a new track's run lies along a cable
   within reach (`NEAR_GRIP`: its pad faces within 0.3 m of the cable's skin, runs within 5° of the cable) and another
   track's run faces it across the cable, the app makes the GRIP on that cable (or adds the track to the one there).
2. **A cable drawn or read after the tracks** (Draw cable route, From CAD cable, a model update): after reading, every
   pair of facing tracks along the cable becomes a GRIP (`grips.find_on(scene, item)`).
3. **A click on a track's part** (a pad or a link) in Draw cable route: a station of the route – the cable is drawn
   through the grip (the route's solve with `grips=`), so a cable whose tensioner's rollers were not clicked still goes
   through the pads. When that tensioner's tracks are not made yet: refused in words – "Add its tracks first: 4 Motion
   > Tracks and belts > Add track (click its wheels, a link, a pad)" (see question 3 for a one-click way).

A grip row is the user's (`user=True`): a new reading of the cable keeps it, Remove takes it off, and it can be turned
off ("Grips the cable" tick, like a roller's "Turns with the cable").

### 3. The pads close (n5)

- **Which side closes:** a slide joint that moves one track's wheels and not the other's, its axis within 10° of the
  grip's normal (the user's own "lift" joint, as on `test_tracks.step`). Both tracks on such joints: each closes half
  (the cable's middle stays on the middle plane). Neither: the app makes one (`squeeze_made`, tagged, removed with the
  grip) on the smallest assembly that holds all of one track's wheels and none of the other's (the test line: `TOP
  CARRIAGE.ASM`), for the track whose pads face down (the upper one); when the line runs up and down, the second track.
  A "Closes" choice in the grip's detail switches the side.
- **How far:** the joint's value = (the pads' gap in the CAD pose − the cable's Ø), along the joint's sign; limits 0 …
  that gap (never through the cable). Set again when the Ø changes (`_cable_edited`), when the cable is turned on, and
  after a model update.
- **Order:** a squeeze joint made after the tracks works (measured: the top track's carrier is a wheel's joint arrow
  below the carriage; it follows the new joint exactly). Making it first and the tracks after is today's order on
  `test_tracks.step` (works since 0079).
- An animation may key the squeeze joint (open at the start, closed later) like any joint; the grip only sets its
  value when the grip is made or the Ø changes.

### 4. The solver (core/paths.py) – prototyped

`solve_frames(…, grips=[(k, entry (F, 3), exit (F, 3)), …])` (and `solve(…, grips=)` for a drawn route): `k` = how many
of the wheels (SHAPING contacts) lie before the grip. The cable is solved in sections – start → wheels → grip 1's entry;
grip 1's exit → wheels → grip 2's entry; … → end – joined by the grips' straights. Only the first section starts on a
wheel / eases off the spool, only the last ends on one. The result keeps every key with the wheel numbers as without
grips (`first`, `wrap`, `lifted`, `bad`, "contact N" in `problems`) and adds `grip_first` (G,) = each grip's entry
point and `grip_kink` (F, G, 2) = the angle in and out. Two grips with no wheel between them (n4): a straight between
them. Prototype: `solve_gripped` on the branch (the real task may fold it into `solve_frames`, and must add `solve`).

### 5. Saved data (all new names – `tools/compat_fields.py --record`, then mark in `tests/data/compat/fields.json`)

| Where | Field | Kind | What |
| --- | --- | --- | --- |
| `FRCableContact.kind` | item `GRIP` at the END | (enum) | "Grip: a tensioner whose pads hold the cable straight" |
| `FRCableContact` | `normal` (vector 3) | derived | from the fixed side's pad faces towards the cable's middle, carrier coordinates (0 = both close) |
| | `length` (float, m) | derived | the gripping length (overlap of the two rows of pad faces) |
| | `tracks` (string) | name | the tracks' keys (`tracks.key_of`), one per line |
| | `squeeze` (string) | name / choice | the joint that closes the pads ("Closes") |
| | `squeeze_made` (bool) | derived | the app made it |
| | `gap_cad` (float, m) | derived | the pads' gap in the CAD pose |
| | `grips` (bool, "Grips the cable") | choice | off: the tracks only run with the cable, as before 0532c |
| `FRCable` | `back_tension` (float, kN, "Back tension") | choice | see question 2 |

`centre` (on the fixed side's pad faces, mid-grip), `axis` (the way the cable runs), `carrier` / `carrier_uid` (the
fixed track's carrier – the first wheel's joint arrow, so a tilting tensioner carries its grip), `part` / `part_uid`
(the clicked or first track's pad) are the existing fields. Derived fields are worked out again from the tracks at
every reading (keep saved data small).

### 6. Speed and tension

- **Speed:** a grip's tracks run on the cable's joint (`FRTrack.joint` = the cable's), their `flip` worked out from
  the grip's axis against each run's direction – not from "the nearest cable" any more. The pads move exactly with the
  cable (already true today: 8 mm a frame at 12 m/min, study 0532).
- **Tension steps (pick 2):** each grip holds back part of the pull. Sea side of the last grip: the cable's top tension
  at the hang-off (`paths_sea.numbers()["top"]`); carousel side of the first grip: the cable's **back tension**; between
  them the drop is shared evenly over the grips (question 2). Pure maths in `core/grip.py` `tension_steps(top, back,
  n)` → per grip (in, out, held); shown in the grip's detail ("Holds 1.2 kN: 4.2 kN on the sea side, 3.0 kN after
  it"). Friction on rollers and chute is left out, and said so in the tooltip. 0532d shows tension at every station
  and in the label fields.

### 7. Files and the split into pieces (study 0585: an API piece first, then pieces side by side, one owner per file)

| Piece | Files (owner) | What |
| --- | --- | --- |
| **A – API** (the worker, first) | `core/paths.py` (grips in `solve_frames` and `solve` – from the prototype), new `core/grip.py` (facing runs → grip line, gap, normal, length; `tension_steps`), `props.py` (the enum item + fields), new `blender/grips.py` with its functions' names, arguments and docstrings, `tests/test_paths_grip.py`, `tests/test_grip_core.py` | the interfaces the others build on; committed before the subagents start |
| **B – grips** | `blender/grips.py`, `blender/tracks.py` (`gripping_run(scene, item)` = the run's pad-face line, outward normal, pad height, from the loop table + the pad's mesh; hooks after `add` / `remove` / `after_model_update`; the flip from the grip) | find / make / remove grips, the squeeze joint, the rows, `tension_steps` with the sea's top tension |
| **C – the cable** | `blender/paths.py` (a slot per grip's carrier in `_inputs_of`; `_solve_parts` → grips; `_solve_item`; Draw cable route: a click on a track's part = a grip station, `_route` with grips, the GRIP rows kept after `read_cad` / `_merge` and BEND rows read at a grip's mouth dropped; the kink note; the ~61 `kind` tests audited for a fifth kind), `blender/paths_sea.py` (`_Arrive` passes the grips – prototyped), `blender/kinds.py` (MBR: a kink at a grip's mouth is a bend of 0) | the cable solved through its grips, live and at Build |
| **D – the panel and words** | `blender/ui_paths.py` (GRIP row: icon, words, the detail: tracks, Closes, gap, holds), `blender/ui_tracks.py` (a state line "Grips 'Lay cable' – pads closed 20 mm"), `blender/ops_paths.py` (`KIND_WORDS`, Remove / Flip on a GRIP row), tooltips | Sonnet · Medium |
| **E – test line + independent tests** | `tools/make_test_lay.py` (question 1: tensioners drawn open), `tests/data/test_lay.step` + `fresing_render/data/test_lay.step`, `tests/test_grips.py` written from the brief by an agent that did not write B / C | Sonnet · Medium for the model; Opus for the independent tester |

Shared files stay with the worker: `props.py`, `core/functions.py` (`paths.grip`), `pccheck/checks.py` (line
`cables.grip`), `tools/ci_check_pccheck.py` (`MIN_LINES_FULL`), `docs/USER-GUIDE.md` (section "A tensioner that grips
the cable", 4 Motion > Cables and paths), `docs/SEARCH-WORDS.md` (tensioner, caterpillar, squeeze), 
`tests/data/guide_questions.json`, `tests/data/compat/fields.json`, `TASKS.md`, version files, CHANGELOG.

What the prep branch holds (take it, then rewrite as the brief says): `core/paths.py` `solve_gripped` + `_renumber`
(and the `grips=` argument of `solve_frames`), `tests/test_paths_grip.py`, and the throw-away hook `paths.grips_of` /
`GRIPS_PROTO` (an ID property instead of GRIP rows; one fixed carrier, no slot) with its two calls in
`paths_sea._Arrive` – **do not merge the hook**, it only proves the path.

### 8. Risks

1. **A fifth contact kind in a 5,375-line module.** `paths.py` tests `kind` in ~61 places, `paths_sea.py` 2,
   `spool.py` 1, the UI and ops several; code that treats "not SHAPING" as "a roller" (seat, ratio, let-go, the
   touching-rollers' joints) must skip GRIP. Piece C starts with that audit (a list in the task file).
2. **Read-back of a drawn route through a grip without its rollers:** `read_cad` reads the tube; a kink at the grip's
   mouth may be read as a BEND (`_corner_bend`). Drop BEND rows within the grip's mouth and put the GRIP rows back at
   their place along the cable (from the route's stored clicks, `ROUTE`).
3. **A tensioner on a moving carrier** (0229's tilt, vessel motion): the grip's carrier is a slot like a wheel's (the
   fixed track's first wheel's joint arrow); the prototype's hook did not do that. Test with `test_tracks.step`'s tilt.
4. **Single-frame `solve` for Draw cable route** needs the same sections with `lift_near` per section (the prototype
   did `solve_frames` only).
5. **Model update:** the tracks keep their parts by ID (`tracks.after_model_update`); the grip finds its tracks by key
   again and re-reads its geometry; a squeeze joint the app made follows the carriage's ID.
6. **The squeeze joint and Build:** Build remembers the pose of the first build; a squeeze value set after a Build
   needs the same "clear the keys, then build" as other joints (CLAUDE.md 8). Test: change Ø after a Build, Build again,
   the pads touch.

### 9. Not in 0532c

MBR along the whole cable and tension at every station / label fields (0532d); one-track and four-track tensioners
(question 3); the tensioner opening and closing as an animation step of its own; slip between pads and cable; friction
on rollers and the chute; the 0532b open point "guide sheave aft → the read-back refuses" (not caused by the grip; the
lead decides); the lesson (0535).

## Questions for the owner (★ = recommended)

1. **The test line's tensioners drawn open?** ★ Yes: both top tracks 100 mm open in the CAD file (as a tensioner
   stands before the cable is put in), so you SEE the pads close on any cable. / No: leave the file; the pads close
   only when the cable's Ø is smaller than 120 mm.
2. **Tension at the tensioners:** ★ a "Back tension" field on the cable (default 2 kN: the pull left on the carousel
   side) and the drop shared evenly over the tensioners – shown in each grip's row. / Each tensioner's share typed by
   you. / No numbers in 0532c (all in 0532d).
3. **Tensioners with one track, or four tracks (two pairs at 90°)?** ★ Later: 0532c does the usual two facing tracks
   (the test line's). / Now as well.
4. **The tensioner's own cable rollers:** ★ when a grip is made, its tensioner's in- and outlet rollers (round parts of
   the same tensioner within a pitch of the grip's line, beyond its ends) join the cable's route by themselves – no
   kink at its mouth. / Only the rollers you click.
5. **One click for both tracks:** ★ later – 0532c needs the tracks made first (Add track, as today); a one-click "this
   tensioner" that finds both tracks' wheels by itself is a small task of its own afterwards (for the lesson 0535). /
   Now, in 0532c.

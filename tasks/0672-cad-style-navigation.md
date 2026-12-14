# 0672 – Study: navigation like the user's CAD program – view cube, mouse schemes, view keys (findings only)

**Who:** worker · **Status:** done – findings (14 Dec 2026; pick page `tasks/0672_page/`) · **Branch:** `task/0672-cad-style-navigation`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0672-cad-style-navigation.md`, `tasks/0672/`, `tasks/0672_page/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner works in Inventor and Fusion; many users come from a CAD program and expect its mouse and a view cube.
0564 built the pointer pivot, double-click middle mouse / Home = the whole model (`core/view_nav.py`,
`blender/view_nav.py`). **Findings:**
1. The mouse schemes of the common CAD programs (turn / pan / zoom buttons and modifiers, zoom direction, wheel
   steps, orbit centre) – **in research notes only, dated; the app, guide, site and pick page use neutral names** ("Scheme
   A – middle drag turns", CLAUDE.md, the 0562 rule; never copy their pictures or icons).
2. A view cube in the 3D view's corner: Blender's navigation gizmo vs an own drawn cube (`gpu`): faces / edges /
   corners clickable, a home, a smooth turn, its cost per redraw; where it sits beside the header buttons (0519 / 0564 /
   0553b's level row); the Client view.
3. View keys (front / top / iso, the numpad and a laptop without one – the owner's small keyboard, Page Up / Down kept).
4. One Settings > View section (after 0585f's sections registry – say what it needs), per user, kept at a restart.
5. A prototype on the task branch (an own cube drawn + one mouse scheme switch), pictures at 2560 px.
6. **Pick page `tasks/0672_page/`** (radios with ★, an explanation per choice, a Copy line – the way 0553's page works).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why) + **the pick page** (radios with ★, an explanation per choice, a Copy line).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0672/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, the pick page, Choices for the owner, For the lead; scripts and results in
      `tasks/0672/`
- [x] TASKS.md row "done – findings (pick page `tasks/0672_page/`)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Done – findings only** (13–14 Dec 2026; pick page `tasks/0672_page/index.html` – radios with ★ + Copy bar `0672 pick: …`, checked at 1280 and 390 px, no console error, no sideways scroll; Claude Code on the web, session branch `claude/task-0672-findings-fz9oah` –
the session's own branch instead of `task/0672-…`). **No app file changed.** The prototype is run-time scripts in
`tasks/0672/proto/` put into the running app by the driver (the way 0562 did), so nothing of it can reach a release.
Everything measured on the **4-core web machine, real Blender 5.2.3 under xvfb (software drawing, no graphics card)**,
Fresing Render 0.2.523, the test crane, a 2560 × 1440 window, UI scale 1.04 – **not on the owner's PC**. The programs
are named only in `tasks/0672/others.md` (research notes, dated) and in this report's research lines; the app, guide
and pick page use neutral names (the 0562 rule).

### In short
- **A view cube works well as the app's own drawing** (prototype, real app, 17 of 18 checks): a cube in the 3D view's
  top-right corner – where Blender's navigation gizmo sits, below the header's buttons and Pick row – with **26
  clickable zones** (6 faces, 12 edges, 8 corners), the zone under the mouse lit blue, a **Home** button, a **drag on
  the cube turns the view**, a **smooth turn** to the side clicked and the whole model in view. Works in the Client view.
- **Blender's own navigation gizmo** offers only the 6 axis balls (+ zoom / pan / camera / flat buttons): no edges,
  corners, labels or Home. ★ Replace it with the app's cube (switched off per view while the cube shows).
- **Cost:** the cube's own Python ~1 ms a draw; the whole view's redraw did not get measurably slower (89–110 ms with the
  cube, Blender's gizmo or neither – software drawing noise). On a graphics card: an expectation of well under 1 ms.
- **Mouse schemes** are a keymap swap on 0564's items – tested in the real app, 9 of 9 drags right: **A** middle drag
  turns (today, as Blender), **B** middle drag pans · Shift+middle turns, **C** middle drag turns · Ctrl+middle pans.
  The research is thin (vendor help sites blocked here): about 6 of 10 programs turn with a plain middle drag; the
  owner's two programs pan with it and turn with Shift+middle (= B). ★ Keep A as the default, B and C in Settings > View.
- **View keys without a numpad:** the plain number row is free in Blender 5.2.3's Object Mode – **1 / 3 / 7 = front /
  right / top, 0 = the home view** worked; **Ctrl+1 / Ctrl+3** (the other side) are eaten by the app's own lock, which
  swallows Blender's Ctrl+0…5 (subdivision) – the build replaces those two swallow items. Page Up / Down stay the levels.
- **One Settings > View section**, kept per user over a restart: everything above + 0525's two switches; it needs
  0585f's sections registry (prep still running) – rows listed below.

### What was measured (real app, `tasks/0672/shots672.py` → `tasks/0672/results/info.json`)
| Check | Result |
| --- | --- |
| Blender's navigation gizmo off while the cube shows | OK (`space.show_gizmo_navigate`, per view) |
| Home button → the view from the front-right, above, whole model | OK, 0.000° off |
| hover on the front-right edge lights that zone | OK |
| click on the top-front-left corner / on Top → that view | OK / OK (Top goes flat: Blender's Auto Perspective, as numpad 7) |
| drag on the cube turns the view (about the model's middle) | OK, 19° for a 58 px drag |
| key 1 (number row) → front | OK |
| Ctrl+3 (number row) → left side | **FAIL**: the app's `fresing.blender_key` swallow item for Blender's Ctrl+3 comes first in the merged key list (`lock.BLENDER_KEYS`); a finding for the build |
| schemes A / B / C: plain, Shift, Ctrl + middle drag | 9 / 9 OK – judged by the eye (turn, sideways = pan, along the view = zoom) |
| Client view: a click on the cube turns the view | OK (operators carry `fr_client_view`) |
| the cube's draw: Python part / whole callback (software drawing) | **0.95–0.99 ms** / 36–42 ms (the callback's clock includes the software drawer's work) |
| the 3D view's whole redraw, median of 15: cube / Blender's gizmo / neither | 95 and 110 / 90 and 95 / 92 ms – within the noise |
| smooth turn: planned (Blender's Smooth View 200 ms, shorter for small turns) / taken | 70–145 ms / 170–275 ms in **1–2 frames** (each redraw ~100 ms here); timed by the clock, so a slow PC skips frames, never gets a longer turn |

Not measured: the owner's RTX 3090 (the smooth turn's frames, the draw cost); a big model (the turn redraws the whole
view each frame – 0564 measured a redraw of 0.4 s on the stress model and 1.5 s on the 100k ship in software drawing,
so there the turn is one or two steps; on a graphics card an expectation of a smooth turn).

### Findings
**1 – Mouse schemes (research notes `tasks/0672/others.md`, read 13–14 Dec 2026; snippets, not vendor pages).** Turn
with a plain middle drag: ~6 of 10 programs; turn with Shift + middle: the owner's two programs (pan with a plain middle
drag); one program turns with the right button (the app's right click is its menu – not offered). Pan follows: Shift or
Ctrl + middle where the middle turns. Wheel direction: a "reverse" switch exists nearly everywhere; which way is the
default could not be confirmed for most – so a setting, no question. Zoom to the pointer and "turn about the point
under the pointer" are options in several programs; the app already does both (0564). Presets that imitate other
programs are normal (one program offers 6, another 9+) – here three neutral schemes are enough: **A** (today), **B**,
**C** (`view_cube_core.SCHEMES`). A scheme is only the add-on items of 0564 rebuilt (`scheme_items`): the app's pivot
item first, then Blender's `view3d.move` / `view3d.zoom` where Blender's own key would do something else. Blender's own
input preferences stay (Turntable / Trackball, speed, Auto Perspective). Settings > Keys' view rows (`keys._view_rows`)
and `core/keys.RESERVED`'s "the middle mouse button turns the view" must follow the scheme.

**2 – A view cube.** *Blender's gizmo* (`show_gizmo_navigate`, size 80 px, Blender preference `mini_axis_type`): 6 axis
balls (a click on the one you look along flips to the opposite side), drag = turn about the view's pivot, 4 buttons; no
edges / corners / labels / Home; it turns about the pivot, which 0564 moves to the part under the pointer – so a click
can swing the model out of view. *The own cube* (`proto/view_cube_core.py` + `view_cube_proto.py`, ~250 + ~400 lines):
- **zones by maths, no Blender:** a ray along the view into the box [-1, 1]³; a coordinate past 0.56 counts as a side →
  1 / 2 / 3 sides = face / edge / corner (the 3 × 3 grid on every face). The view for a zone: looks at the model from
  that side with the world's up kept up; Top / Bottom = Blender's numpad views exactly (tests: `proto/test_view_cube_core.py`, 7 passed).
- **a click:** a smooth turn (eased, the short way round) to that side **and the whole model in view** (0564's `frame`)
  – ★; the other choice keeps the zoom and turns about the pivot (Blender's numpad). A face click goes flat when
  Blender's Auto Perspective is on (as numpad keys); any turn goes back to perspective.
- **Home** (a small house at the cube's top-left): front-right, above, the whole model. Later, if wanted: "Set this view
  as Home" in a right-click on the cube.
- **drag on the cube:** turns about the model's middle (0564's turntable maths). Not in the prototype: the 90° arrows
  round a face, a right-click menu (Perspective / Flat, Set as Home).
- **where:** the top-right corner of the 3D view's main region, 18 px in – nothing of 0519's Show the whole model
  button, 0660's ground button or 0553b's Pick row (all in the header) is covered; the side panel is solid (no
  overlap). Labels in plain words (Front, Back, Left, Right, Top, Bottom). Size 64 px reach at UI scale 1 (a setting:
  Small / Medium / Large).
- **the build must:** draw only in the main window's 3D views (not in Settings / function / output windows, which are
  3D-view copies with screen marks – `ops_setup.PAGE_MARKS`), cache the cube's lines per view turn, tag a redraw on hover
  only when the zone changes (the prototype does), take the model's box from 0564's `model_size` / hover's boxes
  (`frame_box` takes 2 s at 100k objects – the prototype used it on the crane), leave a camera view as Show the whole
  model does, and give its operators `fr_client_view`.

**3 – View keys.** Blender 5.2.3 (`tasks/0672/blender_keys.json`, its default keymap dumped in the real Blender): the
plain number row 0–9, F5–F8 and F10 have nothing in Object Mode / 3D View; Ctrl+0…5 = subdivision (the app swallows them
outside Full access), ` = Blender's view pie, Shift+` = fly, Ctrl+` = gizmos on/off; the numpad = Blender's views
(1 / 3 / 7, Ctrl = the other side, 5 flat, 0 camera). ★ **The number row as the numpad** outside Full access: 1 / 3 / 7
front / right / top, Ctrl+1 / 3 / 7 the other side, 0 = the home view – the same layout as the numpad (one thing to
learn, the guide's rows stay true), Fresing's own keys in Settings > Keys (changeable), **in "Object Mode"** (Blender's
Ctrl+number keys are handled before "3D View" – the first run's Ctrl+3 did nothing there) and **replacing the lock's
Ctrl+1 / Ctrl+3 swallow items**. The numpad stays Blender's everywhere; Page Up / Down stay the levels (0553). The
other set offered: Ctrl+1 … 7 = front, back, left, right, top, bottom, iso (one program's set).

**4 – Settings > View (one section, per user, kept at a restart).** Today 0525's two rows sit in General
(`ui_settings.draw_view`). Once **0585f** gives sections, a module `blender/settings_view.py` (or the section of
`view_nav.py`) registers "View" with: the mouse scheme (A / B / C) · the wheel: forward zooms in / out (Blender's
`invert_zoom_wheel`) · Zoom where the mouse points (Blender's, 0519) · Turn and zoom around the point under the pointer
(0525's `view_pointer`) · Turn: turntable / free (Blender's `view_rotate_method`) · View cube: on / off, size · A click
on the cube: show the whole model / keep the zoom · Smooth turn: on / off (Blender's `smooth_view`, 0 = off) · View keys
on the number row: on / off. **Kept:** the app's own values are preferences (`settings_store` keeps every
`FRESING_AP_prefs` property in `fresing_settings.json` by itself, task 0283); Blender's own input preferences are kept by
Blender today (0564 checked Zoom to Mouse Position over a restart), but ★ the app should store its own copy and set them
at every start (as 0557 does for the text size) – one place, and safe if Blender's file is not saved. What 0585f must
offer for this: a section's draw + order, and preferences declared in the feature's own module.

### Choices for the owner (the pick page `tasks/0672_page/index.html` has them with pictures and a Copy bar)
1. **Mouse scheme** – ★ **A stays the default, B and C in Settings > View** (most programs turn with a plain middle drag
   and the guide, tour and lessons say so; you pick B for yourself in one click). Other: B as the default.
2. **View cube** – ★ **the app's own cube instead of Blender's gizmo** (faces, edges, corners, Home, labels). Others:
   keep Blender's gizmo; both; none.
3. **A click on the cube** – ★ **turns to that side and shows the whole model** (never loses the model). Other: keeps
   the zoom (Blender's numpad way).
4. **View keys on a keyboard without a numpad** – ★ **number row 1 / 3 / 7 (Ctrl = the other side), 0 = home**, the
   numpad's layout. Others: Ctrl+1 … 7 one key per view; no new keys (the cube is enough).

### For the lead – proposed tasks (numbers blank; split by files so they can run side by side)
| # | Title | Files owned | Waits for | Model · effort |
| --- | --- | --- | --- | --- |
| – | **Nav T1: view-cube and scheme maths** – zones, views, smooth turn, schemes, view-key table + pytest (from `tasks/0672/proto/view_cube_core.py`) | new `core/view_cube.py`, `tests/test_view_cube.py` | the owner's picks | Sonnet · Medium |
| – | **Nav T2: the view cube** – drawing, hover, click / drag, Home, smooth turn, Blender's gizmo off, not in app windows; tour stop, PC-check line, function entry, guide section, real-app test (from `view_cube_proto.py`) | new `blender/view_cube.py`, `tour_sets/crane.py` (its stop), `pccheck/lines/app.py` (a line), `core/functions/help.py` (entry), `docs/guide/…` (section) | T1 | Opus · High |
| – | **Nav T3: mouse schemes + view keys** – `_ITEMS` from the scheme, number-row keys in Object Mode as Fresing's own keys, the lock's Ctrl+1 / 3 swallow items out, Settings > Keys rows per scheme | `blender/view_nav.py`, `core/keys.py`, `blender/keys.py`, `blender/lock.py` (two `BLENDER_KEYS` rows) | T1 | Opus · Medium |
| – | **Nav T4: Settings > View section** – the rows of finding 4, Blender's input preferences set from the app's copy at start, guide | the View section's module, `docs/guide/` (Settings) | **0585f**, T2, T3 | Sonnet · Medium |

T2 ∥ T3 after T1 (no shared file). Touches running work: **0585f** (prep running – T4 waits for it; T2 / T3 declare their
preferences in their own modules the 0585f way, or add them to `prefs.py` only if 0585f is not merged – then T4 moves
them); `lock.py` / `keys.py` – check the running rows before T3 starts; `view_nav.py` – nothing running. Tour set,
PC-check area file, function file: the one-file-per-area files of 0585d1–d3 (append-only).

### What was made (`tasks/0672/`)
| File | What |
| --- | --- |
| `others.md` | research notes: the programs' mouse, wheel, fit, view cube and view keys, with source tags and "nf" where nothing was found (helper agent, Sonnet) |
| `keymap_dump.py` → `blender_keys.json` | Blender 5.2.3's default keys on the candidate keys + its navigation preferences |
| `proto/view_cube_core.py`, `proto/test_view_cube_core.py` | the maths and data (no Blender), 7 tests |
| `proto/view_cube_proto.py` | the cube, hover / click / drag operators, smooth turn, view keys, `apply_scheme` (run time) |
| `shots672.py` → `results/info.json`, `results/log.txt` | the real-app driver: 18 checks, timings, the pictures (`tasks/0672_page/img/`, 2560 px JPEG + 100 % crops) |

Subagents: one (Sonnet) did the web research (vendor help sites refused by the proxy: help.autodesk.com,
help.solidworks.com, cad.onshape.com, wiki.freecad.org; GitHub and docs.blender.org worked). Three real-app runs (the
2nd fixed the pan / zoom judging and the view keys' keymap, the 3rd logged why Ctrl+3 is eaten).

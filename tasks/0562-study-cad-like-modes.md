# 0562 – Study: built-in modes that feel like the CAD program a user comes from (findings + pick page)

**Who:** worker · **Status:** open – can start (brief 7 Dec 2026 16:1x) · **Branch:** the web session's own
**Started by:** lead, 7 Dec 2026 (owner 15:59, after picking 0549 – all ★) · **Model:** Opus · effort Medium
**Area:** findings only: `tasks/0562-study-cad-like-modes.md` (report), `tasks/0562/` (scripts, measurements,
pictures), a pick page `tasks/0562_page/` (index.html + img/). Every push `[skip ci]`, touching only these and the
TASKS.md row. **No change to `fresing_render/`.**
**Not:** mouse navigation, a view cube or view keys like a CAD program (owner 7 Dec: maybe a separate settings menu
later – its own study then); renders, videos and the web 3D page (they keep the brand kit's look); the Fresing 400 or a
model of its size class; the owner's files.

## The owner's words (7 Dec 2026, lead chat)

> "could we maybe start another research task to test a few other colour schemes, to make it similar feel from the cad
> programs user come from."

His click-box answers: the three CAD programs he named (**Autodesk Inventor, SolidWorks, Autodesk Fusion**); scope =
**the panels + the 3D view's background (gradient, floor / grid)** and **the selection and hover highlight**. Mouse
navigation, view cube and keys: later, a separate study.

## Names – the owner asked whether these programs may be named publicly

**Lead's rule for this study (not legal advice):** the names may stand in **this report's research notes** as a plain
comparison (as study 0553 did), with the vendor's own help page and the date it was read. They **never** go into the
app: no mode named after a program or vendor, not in a tooltip, the guide, the PC check, the site or a picture. Modes
get neutral names (e.g. "Blue-grey gradient", "Cool grey"). **Copy nothing of theirs:** no screenshots, logos, icons,
theme or colour files of these programs in the repository – colours are written as values with their source; where a
value is read from a public picture, say so and round it. The pick page (`tasks/0562_page/`, public repository) uses
the neutral names only; the lead adds "resembles …" lines in the private published copy for the owner.

## What 0549 decided (the owner's picks, 7 Dec 15:59 – read `tasks/0549-study-light-dark-own-modes.md`)

- Settings tab Colours becomes **Look**, + Fresing menu > Look ▸; **Dark** stays the default; **Fresing Light** = Blender
  Light + black text + side panel #C4C4C4; Follow Windows (start + every 10 s); **own modes** made from a base with
  **seven colours** (background, side panel, text, buttons, 3D-view background, app colour, highlight colour) + "All of
  Blender's theme…" in Full access; `.frmode` files, company modes in the `.frsetup`, Blender theme `.xml` in; the
  check (text 4.5 : 1, hints / lines 3 : 1) → "Keep anyway".
- Planned builds (rows **0549a M1** → **0549b M2** → **0549c M3**, after the side-panel look 0481a): `core/ui_colours.py`,
  `core/modes.py` (mode tables over Blender's 572 theme fields), `blender/modes.py`. **None of it exists yet** – your
  prototypes apply theme fields at run time, as `tasks/0549/modes_proto.py` does (reuse it, and `contrast549.py` for
  the check).
- The 3D view stays mid grey (#646464) in Blender Light today; the meaning colours (clash red, warning amber, picking
  magenta, measuring blue, the joint's yellow arrow; `core/colours.MARKERS`) never change with a mode.

## Do

1. **Research the three programs' looks** (their current versions; the default theme and, where they have one, their
   light / dark choice): panel / ribbon / browser colours, the 3D view's background (one colour or a gradient – which
   colours, which direction), floor / grid, the **selected** part (outline, tint or both – which colour), the
   **preselection / hover** highlight, edges shown on shaded parts. Vendor help pages first, quoted with the date; a
   value you could not find from a source: say so. Notes in `tasks/0562/others.md`.
2. **What Blender's theme can carry:** the 3D view's gradient background (look up the theme fields in Blender 5.2.3 –
   e.g. `view_3d.space.gradients` with its background type and two colours: check the names), the grid / floor colours,
   `object_selected` / `object_active` outline colours, the outline width; and what the app draws itself (0476a's show
   looks, 0477a's highlight colour, the hover). Name what a CAD look needs that 0549's **seven colours** do not cover
   (a second background colour for the gradient? a selection colour?) and propose the smallest addition to M3.
3. **Draft one mode per program** (+ a light and a dark variant where the program has both): a base (Fresing Light /
   Dark) + the 0549 colours + what step 2 adds – as data, the way 0549's mode tables are planned.
4. **Prototype in the real app** (scripts in `tasks/0562/`, never in `fresing_render/`): apply each draft on the test
   crane and the Stress model; pictures **2560 px wide + 100 % crops** of the whole window, the side panel, a selected
   part, the hover on a part, a joint shown (0476a's look), a measurement and a clash (the meaning colours).
5. **Check each draft:** 0549's contrast check (text, hints, lines, labels in the 3D view); **no clash with the meaning
   colours** (a blue selection next to the measuring blue, a green hover next to Fresing Green – 0477a's `safe()` rules);
   the side-panel look of 0481a (lighter / darker rows from the ground – `core/side_look.py` when it has merged, else its
   brief `tasks/0481a-side-panel-look.md`); the app colour on the new ground. Switching cost on the Stress model (0549
   measured 2.4 ms + one redraw for Light – confirm a gradient changes nothing in that).
6. **Recommendation:** which modes ship built-in (neutral names), what M2 / M3 need for them, and where they go in the
   chain – inside M3, or a small task right after it (say which files). Keep the app simple: say if two programs' looks
   are close enough to share one mode.
7. **A pick page** `tasks/0562_page/index.html`: the modes side by side with pictures (click-to-zoom), an explanation
   per choice, **radios with ★ on your recommendation and a Copy bar** (`0562 pick: …`), fixed light colours
   (`:root{color-scheme:light}`), checked at 1280 and 390 px. Neutral names only (see "Names").

## Done when

- [ ] the three programs' looks with sources and dates; what Blender's theme carries; the drafts as data
- [ ] pictures of every draft, the contrast and meaning-colour checks, the switching cost
- [ ] recommendation + where it goes in M2 / M3; the pick page with radios + Copy bar
- [ ] TASKS.md: this row "done – findings (pick page …)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

**Running beside it:** nothing in the way – a findings study touches only its own `tasks/` files. 0549a–c are not built
yet (they wait for 0481a); don't touch their rows.

---

## Report (filled in by the chat that did the task)

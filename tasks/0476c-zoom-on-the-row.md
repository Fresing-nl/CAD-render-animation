# 0476c – A zoom icon on the clicked row: shows the parts again and zooms to them

**Who:** worker · **Status:** waits – after **0476b** and **0481a** have merged (0481a changes `ui.py`'s `fold`); then can start · **Branch:** `task/0476c-row-zoom`
**Started by:** lead, 4 Dec 2026 17:2x (study 0476; the owner's picks 17:20 – zoom by a button, never on a click) ·
**Model:** Sonnet · effort Medium
**Area:** the `ui_*.py` that draw the lists in `blender/part_rows.py`'s table (`ui.py`, `ui_motion.py`,
`ui_lead_motions.py`, `ui_welds.py`, `ui_decals.py`, `ui_section.py`, `ui_flex.py`, `ui_paths.py`, `ui_spool.py`,
`ui_tracks.py`, `ui_waycover.py`, `ui_callouts.py`, `ui_fade.py`, `ui_machining.py`, `ui_gcode.py`, `ui_coolant.py`,
`ui_people.py`, `ui_vessel_motion.py`, `ui_lifting.py` – check the table), a new operator (in a new
`blender/ops_part_show.py`), `blender/lock.py` (`ALLOWED`), tests, `docs/USER-GUIDE.md`, `core/functions.py`.
**Not:** `part_show` / `part_rows` (0476a / 0476b – change them only for a bug, and say so), the Structure tree's
"Zoom to it" (stays), clash rows (they zoom already), the right-click "Zoom to it".

## Why

The owner picked "a Zoom button, never zoom on a click" (zooming on every click throws away the view while you go down a
list; a double-click on a row is Blender's rename). A button under each of ~30 lists is clutter, so the zoom goes **on
the clicked row itself**, as a small icon. It also fixes a snag found by the lead: Blender calls a list's `update=` only
when the row **changes** – after the picture has gone (Esc, a click in the view), a click on the **same** row does
nothing (today's joints too). The icon shows it again.

## Read first

`blender/part_rows.py` (0476b: the lists and their kinds), `blender/part_show.py` (0476a: `show`, `active`,
`clear`), `blender/context_menu.py` `frame` (~304: zooms by boxes, no selection, works in the Client view),
`blender/lock.py` `ALLOWED` (~62), one list's `draw_item` (e.g. `FRESING_UL_cuts` in `ui_section.py`).

## Do

1. **The icon:** in every list of the table, the **active row only** gets a small zoom icon at its right end
   (`ZOOM_SELECTED`, no emboss). A click shows the row's parts again if the picture was gone, and zooms the 3D view to
   them (`context_menu.frame`). Tooltip: "Show these parts and zoom to them". In `draw_item`, compare `index` with the
   list's active index; one small shared helper draws it (in `part_rows.py` or the new operator file – keep the
   `ui_*.py` edits to one line each where possible).
2. The operator into `lock.ALLOWED` (it changes nothing in the project); it works in the Client view.
3. **Say in the report** whether another way would let a plain click on the same row show it again (e.g. the row's
   name as a flat button – it would lose Blender's double-click rename); don't build it without the lead.
4. **Tests** (real app): the icon only on the active row of each list; a click shows and frames (the view's centre
   moves onto the parts' box); after Esc the icon shows the same row again; the Client view.
5. Guide: one line + one picture in 0476a's section; function entry `view.part_show` `changed=`; the tour stop of
   0476b gets the icon in its text (`tour_versions.py --record`) if 0499 and 0477a have left `tour.py` free.

## Done when

- [ ] every list in the table: the zoom icon on its active row; Esc then the icon shows the row again
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (3 Looks: click a paint group, then its
      zoom icon – the view goes to its parts; Esc; the icon again shows them)
- [ ] TASKS.md: this row done

**Running beside it:** the lead writes this block when the task can start (which `ui_*.py` other tasks hold then).

## Report (filled in by the chat that did the task)

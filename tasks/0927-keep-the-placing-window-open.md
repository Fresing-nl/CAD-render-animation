# 0927 – Keep open: place many things without opening the window again

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start (0836g is in since 0.2.705). Beside you 0883m fills the vehicle window (`ui_vehicles.py`): the placing and the window's staying are yours · **Branch:** the session's
**Started by:** owner, 28 Dec 2026: "when placing from the menu a user should be able to select to keep the menu open that way a user can quickly place multiple vehicle without needing to reopen the menu constantly, this is also
for other menus that a user use to place items from."
**Area:** `blender/ops_vehicles.py`, `ops_parts.py`, `ops_asset_picker.py` and the other windows things are placed from; one small shared module; tests, tour, PC check, guide

## Goal

A tick **Keep open** on every window that things are placed from. With it on, the user places one thing after another and picks the next one without opening the window again.

## Background

- Today the parts library closes its window when a part is picked, as it lies over the 3D view (`ops_parts.start_from_window`), and the part hangs on the mouse. The vehicle window (0836g) and the Assets window work much the same.
- Read 0836g's report ("For the lead – the owner's wish") and `tasks/0836/PAGE.md`, `tasks/layout/0859b.md`.

## What it does

1. **First a list** of every window or panel list that places something in the view (vehicles, parts library with own parts, Assets window: props, people, plants; lifting gear, fittings, screens, signs …), in the report: which get
   the tick, which do not and why.
2. **One way for all:** tick off (as today) = one thing, done. Tick on = after the click the same thing hangs on the mouse again; the window stays, beside the view and not over the place where he clicks; another picture in it changes what
   hangs on the mouse. Esc or a right-click ends the placing; a second Esc closes the window. The bar at the bottom says so.
3. **Vehicles:** with Random on, each next one is another one (locks stay).
4. The choice is remembered per user, one for all windows. Client view: as today.
5. Every thing placed is one undo step; Ctrl+Z while placing takes the last one back and the placing goes on.
6. When Blender cannot keep a window open beside a running placement, say so early and take the nearest that feels the same: a small strip in the view with the last picks and "More…". Real app first, before the rest is built.

## Done when

- [ ] Ten vehicles, ten parts and ten props placed in the real app with one opening of the window each; ten undo steps each
- [ ] Beside 25,000 objects the next thing hangs on the mouse within 0.3 s when its shape is already made (measured)
- [ ] A short clip for the owner's OK, then "WAITING FOR YOU:"
- [ ] One green `[full run]`, `changes/0927.md`, report, queued after his OK

---

## Report (filled in by the chat that did the task)

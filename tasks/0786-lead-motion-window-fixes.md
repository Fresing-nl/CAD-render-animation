# 0786 – Lead motions: the crash at +, the strip after a stop, the window's small faults

**Who:** worker · **Status:** done (0.2.605) · **Branch:** `task/0786-lead-motion-window-fixes`
**Started by:** lead, 21 Dec 2026 (0764's app gaps 1, 2, 3, 6 – found while the owner's ship guide was made)
· **Model:** Opus · effort Medium (a crash on a freed lead motion; the rest small fixes along the pattern)
**Area:** `blender/lead_motions.py`, `ui_lead_motions.py`, `ops_lead_motions.py`, `lead_strip.py`, the Clean-up header;
tests. **Not:** new lead-motion features; the drums (0768); Use this set-up on (0787).
**Independent check:** the second AI's review after merge.

## Goal

Making lead motions never stops the app, and their window says and draws what it should.

## What happens (0764's words, general)

1. **Pressing + for a new lead motion sometimes stops the app** (Blender exits; the backtrace ends in the lead slider's
   getter on a freed lead motion): 2 of 2 times right after a lead motion that runs other lead motions, once at the
   5th without one, not in 3 repeats. The owner's guide now says "save before each +".
2. Once a lead motion has a stop, its strip loses its ruler numbers and bar names (a drawing error at every draw: the
   stops loop reuses the palette's variable name).
3. In the window: a lead motion of lead motions is counted in "joints"; "at each one's own pace" beside the seconds is not
   explained; the picker offers the lead motion itself; Return closes the window and the next key goes to the 3D view
   (Space played the animation); the top bar's menu often needs a second click after a window closed.
6. Clean-up's header keeps its old count after Restore all until the project is opened again.

## Do

1. Reproduce 1 in the real app (a script that presses + many times, with and without lead motions of lead motions) and
   find why the slider's getter reads a freed item (a pointer kept across a collection change is the usual cause);
   fix so it cannot happen, test that fails today. Say in the report what it was.
2. Fix 2, 3 and 6, a test each where one can be written; a picture of the window before and after (dark).
3. `changes/0786.md`; the guide's "save before each +" line removed once 1 is fixed.

## Done when

- [x] 200 presses of + in the real app without a stop (with lead motions of lead motions); tests green
- [x] 2, 3, 6 fixed (pictures); merged after a green run; report filled in (model and effort, right or not)

---

## Report (filled in by the chat that did the task)

**Model and effort:** Opus · Medium – right: the crash needed a real-app reproduction and some thought; the rest was
small work along the pattern.

**1 – the crash at + (fixed).** Reproduced in the real app with a new script, `tools/ui_test_lead_plus.py`: + clicked
again and again in Edit lead motions…, the mouse swept over the page in the same step, and every third press "Both"
(a lead motion that runs the other two, with a stop) playing (Test) at the moment of the press. Without the fix it
stopped Blender (exit 139, Python backtrace ending in `props._lead_position_get` – 0764's signature) after 6 presses,
and in 1 of 2 further 60-press runs. No play: no stop in 60 presses (so 0764's "right after a lead motion that runs
others" was the ▶ / Test of it, or a lucky moment).
**Cause:** Blender keeps the lead motions in ONE block of memory and moves it when the list grows (also rows, stops).
Every button the window drew before still points into the old block until the window is drawn again; Blender handles
the events that come before that drawing (the mouse moving on, a play ticking) against those old buttons, and the Now
slider's getter read a freed lead motion. No Python reference was kept – it is Blender's own buttons.
**Fix:** `lead_motions.settle_windows()` draws the windows that show lead motions (Edit lead motions…, Keep open) again
at once (`wm.redraw_timer`, only those windows, only in the real app) after every change of the length: `add`,
`remove`, `add_row`, `add_child_row`, `set_rows`, `set_stops` (once per outermost call), Remove joint, a stop's X.
With it: **200 presses without a stop, three times** (each run also with the play and the sweep; 203 lead motions).
GitHub runs it with 40 presses (`UITEST_PRESSES`; `UITEST_WITHOUT_0786=1` = the control without the fix).

**2 – the strip after a stop (fixed).** `lead_strip._draw_strip`'s stops loop was `for k, at in lay.stops` – `k` was the
palette, so `k["scale"]` raised "'int' object is not subscriptable" at every draw. Renamed; the error is now kept in
`lead_strip.STATE["error"]` and printed once, not at every draw.

**3 – the window (fixed but one).** The list says "2 lead motions" / "1 joint, 2 lead motions" (`rows_words`); the
own-pace line reads "With each lead motion it runs at its own pace: 8.0 s" and Use's tooltip says what it sets; Add's
field is a search of only the lead motions this one can run (`child_choices`: not itself, none that runs it, none too
deep – `core.can_hold`); **Return** does nothing in Edit lead motions… and Keep open, **Space** over them does not play
the animation (`fr_page` on the operator, `form_window.is_page`, `PAGE_KEYS`). **Left open:** "the top bar's menu
often needs a second click after a window closed" – not changed. Under xvfb (no window manager) the first click into a
region already only focuses it (the real-app tests click twice for that), so the Windows behaviour cannot be seen or
proved here; a fix would have to move the real mouse pointer (`cursor_warp`) to wake the main window's top bar – a
guess I did not want to ship untested. Needs the owner's PC to look at; a later Motion-lane task.

**6 – Clean-up's header (fixed).** Its count was kept per (scene, object count), which Remove / Restore all do not
change: now also per `logic.EXCLUDE_GEN` (+1 at every Remove / Restore) and the tree generation (load, undo).

**Pictures** (dark, the test crane, "Both" picked): `tasks/img/0786-window-before.png` (strip without ruler numbers and
names, "2 joints", "At each one's own pace") and `tasks/img/0786-window-after.png`.

**Tests:** `tests/test_lead_window_0786.py` – 8 tests, all 8 fail on main's code (the + calls, the strip with a stop
drawn into stubs, the counts, the pace line, Add's list, the window keys, Clean-up after Restore all). The real-app test
10/10 with the fix; on main's code 7/10 (strip error, "2 joints", Return closed the window). Locally green: the lead
motion, strip, bars, form window, undo rule, Client view, panel cache tests (200), user guide, settings sections.

**Guide:** `docs/guide/090-motion/110-lead-motions.md` (Add's list, the pace line, Return / Space). The "save before each
+" line is in the owner's private ship guide (0764) – this task may not touch that repository: the lead or the next
private-vessel task takes it out.

**Runs:** 2 full runs + 1 land run. Full run 1 (50823654546) red only on `test_colour_inventory` (a new real-app
script that reads pixels must be named in `tools/colour_inventory.py` TESTS) – fixed; full run 2 (50826402705) green,
13.7 min, the new real-app test included. Claim 0.2.605 at once (queue empty); the land run (50829512722) ran in docs
mode (main had brought only documents), green; fast-forward of `main` to 4e9805d.

**Done when:** 200 presses ✔ (three runs, with lead motions of lead motions, a play and the mouse sweep); 2 ✔, 3 ✔ but
the top bar's second click (open, above), 6 ✔; pictures ✔; merged ✔.

# DRAFT – lead review (prep 0572c, 10 Dec 2026) – not a task brief yet

# 0572c – Lead motions L3: the edit window with bars – a strip of bars to drag, the bars' buttons, Record, the way back, the warning line

**Who:** worker · **Status:** open · **Branch:** your own (`task/0572c-lead-bars` or the session's)
**Started by:** lead, <date> (study 0572 picked 7 Dec 21:46, all ★; prep 0572c `tasks/0572c_prep/`) · **Model:** Opus ·
effort High
**Area:** new `fresing_render/core/lead_strip.py`, `blender/lead_strip.py`, `blender/ops_lead_strip.py`,
`tests/test_lead_strip.py`, `tests/test_lead_bars.py`, `tools/ui_test_lead_strip.py`; `blender/ui_lead_motions.py`
(`draw_editor` only), `blender/ops_lead_motions.py` (`FRESING_OT_lead_edit`: invoke, its properties, its size),
`blender/lead_motions.py` (two hooks: Record, redraw), `__init__.py` (module lines); appends to `tour.py`,
`pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md` (+ a picture), `tools/ci_real_app.py`,
`tools/ci_check_pccheck.py`, `tests/data/tour_versions.json`.
**Not:** `core/lead_motions.py` (0572a's – call it; a real bug there, e.g. Record's 0 % bar: fix it in the smallest way
and say so); the drop-down (◆, stop chips, Show in the menu, Show every function's leave-out, the Client view) =
**0572d**; the 3D page = **0572e**; the clash check along the slider = later (pick 11); the crane lesson step =
**0572d** (lead: confirm – DESIGN §7 q1).

## Read first

- `tasks/0572c_prep/DESIGN.md` (**the design: where the strip goes and why, the interfaces, the page's order, what to
  take from the prototype**) and its pictures.
- The prototype on the branch **`prep/0572c-edit-bars`** (81d882c): `core/lead_strip.py`, `blender/lead_strip.py`,
  `blender/ops_lead_strip.py`, `tests/test_lead_strip.py`, `tools/ui_proto_lead_strip.py` – it ran 21/21 in the real
  app. Take it (DESIGN §5), don't re-invent it.
- `tasks/0572-study-lead-motions-of-lead-motions.md`: the owner's picks table, report §1 (rules), §3 (the mock-up:
  `tasks/0572_page/index.html`), §4.
- `tasks/0572a-lead-motions-core.md` Report: "Words for 0572c" (the guide's rule text, the sentences); `tasks/0572b-
  lead-motions-app.md` Report: "For 0572c" (the functions the window calls).
- 0480d's `blender/anim_bars.py` + `ops_anim_bars.py`: the same kind of drawing and drag on the time line.

## The owner's picks this task builds (7 Dec 21:46)

2 bars on a 0–100 % strip (joint rows get bars too) · 3 One after another by each motion's own time (equal bars when
unticked) · 4 the bar that started last has the joint + warning + "Put it after" · 5 up to 4 deep, a loop refused
with a sentence (Add) · 7 the way back = the same way reversed + "Make the way back" · 10 Record a composite.

## The work

1. **The strip** (DESIGN §1–2): the edit window gets its bottom area as an empty Text editor (laid out by
   `lead_strip.watch()` from `lead_edit.invoke`, timer steps after the page settled); the selected lead motion's rows
   as bars, one lane each, joint rows too; ruler 0 / 25 / 50 / 75 / 100 %, stops as ticks, pauses light, "Now" a line;
   app colour for the selected row, grey for the rest, red for a row with a problem (its sentence on hover). Drag a
   bar (move), its ends (start / end, at least 1 %), the ruler (the slider; the model and the children follow); whole
   per cent, Shift snaps to other bars' ends, stops and quarters; Esc puts it back; one Undo per drag. The strip
   redraws when a row or the slider changes anywhere (page, drop-down, ▶).
2. **The page** (`draw_editor`, DESIGN §3): the order there; the window opens at 720 × 960 (lead: confirm, §7 q4).
3. **The bars' buttons:** All at once · One after another (☑ each at its own pace, default on · Overlap % =
   `lead_overlap`) · Add pause after (the selected bar; 10 %) · Add [lead motion] (refused with 0572a's sentence on the
   warning line) · Backwards (in the row's details) · Make the way back · Record bars · "At each one's own pace: n s
   [Use]". The window's own choices are `lead_edit`'s properties (no saved field, DESIGN §2).
4. **The warning line** – always there: "No warnings: no joint is moved by two bars at once, nothing jumps." or the
   first of `core.warnings` (overlaps, jumps, bad rows) in red, "(+n more)" with all of them in its tooltip, and
   **Put it after** when the first is an overlap (`core.put_after(i = row a, j = row b)`). Worked out only when the
   rows change (≈ 14 ms), never per redraw.
5. **Record bars** (pick 10): Start → drag the sliders of the lead motions it should run (top bar, Keep open) → Stop:
   `core.from_recording(events, seconds)`; a stroke that is a jump (a click on a slider) still gets a bar of at least
   1 % (fix in the core, smallest way); lead motions it cannot hold are left out with the sentence; the rows are
   replaced (ask first when it has rows); the lead motion's Seconds become the recording's length (lead: confirm).
6. **Stops in the window** (lead: confirm §7 q2): a small list (name, at %), Add stop at Now, Stops at the bar ends,
   Remove; renames go through `FRLeadStop.name` (0572b's `stop_renamed`).
7. **Guide** (Lead motions chapter): "Bars on the slider" with 0572a's rule text, the buttons, Record, the way back, a
   picture of the window (`tools/guide_screens.py`); `docs/SEARCH-WORDS.md` ("timeline", "sequence", "gantt" →
   this section); a question in `tests/data/guide_questions.json`.
8. **Function entry** `motion.lead_bars` (family motion, panel the editor, button `fresing.lead_bars`, guide anchor,
   tour stop, PC-check line, since); **tour stop** `lead_bars` in the crane hub set ("Set up" = Boom up + Trolley out
   one after another; check: the bars' windows and the joints at 50 %); **PC-check line** `motion.lead_bars` (Full:
   a composite laid out One after another by own pace, a bar dragged by the operator's own code, the warning text,
   Make the way back); raise `MIN_LINES_FULL`, `MIN_LINES_TOUR`, `MIN_CHECKS["tour"]`.

## Tests

- `tests/test_lead_strip.py` (layout, hit, drag, snap – the prototype's 6 + a 0 % bar, a stop tick if §7 q3 says yes);
  `tests/test_lead_bars.py` (each button on the crane: windows, undo, refusals word for word, Record with a jump and a
  pause, the way back = `core.way_back`, the warning line's text and Put it after).
- Real app `tools/ui_test_lead_strip.py` (group motion): the prototype's 21 checks + Esc over the strip (drag running
  and not), the strip redraws after a page edit, the window closed and opened again; a picture of the strip checked
  for the app colour on the selected bar.
- An **independent tester** (a subagent that did not write the code) breaks the strip and the buttons from this brief.
- Unchanged and green: `test_lead_motions*.py`, `test_lead_motions_composite.py`, `ui_test_lead_composite.py`,
  `test_form_window.py`, `test_web3d_lead*.py`.

## Done when

- [ ] the strip in the edit window: bars for every row, drag / ends / ruler, Shift snap, Esc, one Undo per drag
- [ ] the buttons, Add with the refusal, Backwards, Make the way back, Record bars, the own-pace time + Use
- [ ] the warning line always there + Put it after; stops in the window (if confirmed)
- [ ] guide section + picture, function entry, tour stop, PC-check line; tests green on GitHub; merged with a version
- [ ] report: "In short", the strip's draw ms and a drag's ms (crane + stress model), "For 0572d", "Open points"
- [ ] TASKS.md: this row done; **0572d** "brief by the lead (0572c done)"

## Not in this task

See **Not** at the top. No change to `core/web3d_lead.py`, `fr_page.js`, `ui_topbar.py`, `lock.py`.

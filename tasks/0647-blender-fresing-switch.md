# 0647 – The Blender / Fresing switch at the top bar's right end (0297 picks: look B, slide 150 ms, words)

**Who:** worker · **Status:** open – can start (0585c merged 0.2.451; read the Lead's addition first) · **Branch:** `task/0647-blender-fresing-switch`
**Started by:** lead, 10 Dec 2026 23:1x (owner's pick `0297 pick: look B · slide 150 ms · logo words`, note: "The
performance should be very good also in heavy models") · **Model:** Opus · effort Medium
**Area:** `blender/ui_topbar.py` (the button, right region only), `blender/quiet.py` (full Blender's right part keeps
the button), `blender/lock.py` (`_topbar_redraw` only), their tests, a Full PC-check line + a Stress line, a tour stop,
the function entry, the guide. **Start & learn lane.**
**Not:** what `fresing.blender_all` switches (Full access, Blender's menus) – only how fast it does it (below); the
Fresing menu's own "Show all of Blender" entry stays as it is; the Client view's lock (0585c); colours (0549a).

**Lead's addition (11 Dec 01:3x) – the switch only for users who want it (owner 11 Dec 01:12–01:14).** The owner's
question: Blender users run their own Blender with their own add-ons – does the pill deserve the top bar's space?
The app bundles its own Blender 5.2 LTS, so the pill serves the users who know Blender (mostly skilled animators);
sales people and CAD users new to rendering may be confused by it. **His pick:**
- The pill shows **only when the setting "Show the Blender switch" is on. It is off by default.** With it off, nothing
  is drawn in the top bar and the draw returns before any work (a test, and a number: the top bar's draw cost with
  the setting off must not be more than without this task).
- **Fresing menu > "Show all of Blender" stays for everyone** (unchanged). With the setting off, the way back from
  full Blender stays as it is today – check that one exists and name it in the report; do not add the pill for it.
- **Where the setting lives:** the user's own small file, not `prefs.py` (many Settings tasks queue on it):
  `<config>/fresing_layout.json` already keeps the user's "Show Blender's editors" choice (`blender/editors.py`,
  `load()` / `choose()`) – add a key for the switch there, default off. **Read it once and keep it in memory** (the top
  bar draws often – no file read per draw); a change in Settings updates the memory copy and redraws the top bar.
- **The Settings row:** a tick "Show the Blender switch" (tooltip: what the pill does, that Fresing menu > Show all of
  Blender always works) in **Settings > Colours** (`draw_colours` only – task 0549b later turns this tab into Look and
  moves the row with it). 0525 is running in `ui_settings.py` but only in `draw_general` / `draw_text_size`; whoever
  merges second merges `main` first.
- **The first start** (`first_setup.py` / `ui_setup.py`, no other task in them now): today's step 2 "Your work" has
  work ticks only (CNC, Offshore, … Animation) – **none asks whether the user knows Blender, and "Animation" alone does
  not mean it.** Add one tick under the work ticks: **"I already know Blender"** (off by default; tooltip: shows the
  Fresing Render | Blender switch at the top right; change it any time in Settings > Colours). Ticked → the setting
  on. Skip set-up leaves it off. A set-up file (`.frsetup`) may carry the choice like its other ticks – only if that
  is one line in the existing pattern.
- **Guide, tour, PC check with the setting off and on:** the guide section says where to turn it on; the tour stop
  turns it on for the stop and restores the user's choice after; the Full PC-check line `app.switch` and
  `stress.switch` turn it on for the check and restore it; a test that the user's choice is the same after the tour
  and after the PC check.
- **Pictures for the owner's OK:** the top bar with the setting off (no pill, the space free) and on, plus the first
  start's step 2 with the new tick.
- Done when (added): the setting off by default and nothing drawn then; the Settings tick; the first-start tick; the
  choice kept after a restart, the tour and the PC check.

## Goal

A two-part pill at the far right of the top bar – **"Fr Fresing Render | Blender"** – whose filled half shows where you
are and slides to the other half in 150 ms when you click it. One click shows all of Blender, one click brings the
Fresing window back. It costs nothing you can feel, also on a model of 10,000–100,000 parts.

## Background

- **Study 0297** (report and page on branch `task/0297-study-switch-button`; prototype
  `tasks/0297_page/proto/switch_proto.py` – take from it what you want): the top bar has **no Python draw handler** –
  the pill is made of Blender's own buttons (`ui_units_x` widths, `depress`); an appended draw runs in **both** top-bar
  regions (draw only in the right one, else it shows twice); slot 12 UI units; the switch took 1.3–2.1 ms on the test
  crane; a slide is redrawn by **the top-bar region's own `tag_redraw()`** (the region kept from its draw call) from a
  1/60 s timer – 3–4 frames in 150 ms at 1280 × 720 on the web machine; **`lock._topbar_redraw`'s whole-window trick
  gave 0 top-bar frames** and does not repaint the top bar at all until the mouse moves over it (a shot after a switch
  showed the old bar). On the web machine (software GL) a slide cannot be seen at 2560 × 1440 – only the owner's PC can
  show it.
- **Logo (lead, 10 Dec, blender.org/about/logo):** a sold product needs the Blender Foundation's explicit permission;
  the logo only whole with the word "blender", never changed or partial → the owner picked **words + the Fr mark only**.
  No Blender logo or `BLENDER` icon on the pill.
- The study is from 0.2.212; the top bar has grown since (Lead motions ▾, 0309; the Fresing menu's entries).

## Do

1. **The pill** in `ui_topbar.py`, right region only, at its far right, in every workspace **and in full Blender**
   (where `quiet` gives Blender's own right part back – the pill stays). Left half "Fr Fresing Render" (the Fr mark as
   `icon_value`), right half "Blender"; the half where you are is filled (`depress=True`), a click on the other half
   runs `fresing.blender_all`. Tooltips in the guide's style (where it takes you, that the model is not changed).
   **The filled half follows the app colour** – check that the depressed button's theme field is one of
   `app_colour.UI_FIELDS` (`wcol_tool` / `wcol_toggle` `inner_sel`) and that it follows light / custom modes; never a
   colour of its own.
2. **The slide, 150 ms:** the fill moves across in steps (as the prototype) while a 1/60 s timer tags **only the top
   bar's right region** – never the window, never an area, never the 3D view; the timer exists only while a slide runs
   and ends itself. `SLIDE_MS` in one place; `SLIDE_MS = 0` = the fill jumps at once (the fallback the lead picks from
   the PC check's numbers – **no user setting**).
3. **Fix `lock._topbar_redraw`** so the top bar repaints after any switch without a mouse move (the region's own
   `tag_redraw`, found without a draw call – e.g. kept by the pill's draw, or the window's global areas); a test that
   the bar shows the new state after a switch with no mouse event.
4. **Client view:** the pill is not drawn (`fresing.blender_all` is refused there); nothing else on the bar moves when
   it is hidden (it is the last item).
5. **Fit:** pictures of the top bar at 1920 and 2560 px, UI scale 1.0 **and 1.25** (Windows display scaling), in the
   crane hub's workspace, Essentials, the Client view and full Blender. Nothing covered or cut. If 1920 at 1.25 does not
   fit, the halves read "Fresing | Blender" there (decided by the region's width, no setting).
6. **Heavy models (owner's note):** measure on the test crane, the **Stress model** (0315, 11,228 parts) and, if the web
   machine can, 0465's generator at 50k parts (branch `claude/study-whole-ship-cad-hwl39x`, never merged):
   - the switch both ways split into its steps (`workspaces.switch` – note `library(force=True)` reads the workspace
     files from disk –, `lock.apply`, `lock.blender_ui`, `panels.tab_check`, the undo push, the first redraw after it);
   - **nothing in the switch may grow with the part count** (CLAUDE.md design rule): a step that does is cached per file
     state (as `panel_cache.py`) or moved out;
   - **the undo push:** `fresing.blender_all` has `UNDO`; on a big model a global undo push can cost far more than the
     switch. A view switch is no undo step in Blender either (its workspace tabs) – measure it, and drop `UNDO` if it
     costs more than a few ms on the Stress model, with a test that Ctrl+Z after a switch leaves the model and the
     workspace as they are;
   - a playing animation on the Stress model while the pill slides: frames/s with and without.
   Before / after numbers in the report, machine and model named.
7. **PC check:** a **Full** line (e.g. `app.switch`): switch there and back on a test model; `ctx.metric` for the
   top-bar frames during one slide (expected ~9 at 60 Hz), click to rest (expected ≤ ~170 ms) and a playing
   animation's frames/s while sliding – the three numbers the owner's PC gives. A **Stress** line `stress.switch`: both
   ways on the Stress model, ms each with a limit (as the other `stress.*` lines). Raise the counters as the precheck says.
8. Function entry (`core/functions.py`), guide section with anchor (where the full-Blender switch is explained today),
   a tour stop (the hub set: "the pill at the top right; click Blender – Blender's menus appear, the fill slides"),
   `docs/SEARCH-WORDS.md` line ("Blender button", "full Blender"), a question in `tests/data/guide_questions.json`.
   No lesson step (not a set's function) unless a lesson already covers Show all of Blender.

## Done when

- [ ] The pill at the far right in every workspace and in full Blender, slides in 150 ms, follows the app colour,
      hidden in the Client view; the top bar repaints after a switch without a mouse move
- [ ] Fit pictures (1920 / 2560, scale 1.0 / 1.25) in the report – cropped small; **owner's OK on them before the claim**
      (WAITING FOR YOU line with the pictures)
- [ ] Switch cost on the crane, the Stress model (and 50k if possible) before / after; nothing grows with the part
      count; the undo decision measured
- [ ] Full line + `stress.switch`, tour stop, function entry, guide, tooltips; tests; full run green

## Open for the owner (not this task)

- The Fresing menu's "Show all of Blender" entry uses Blender's own small `BLENDER` icon: ask about it in the same mail
  to the Blender Foundation before selling starts (lead's note, 10 Dec).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

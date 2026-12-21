# 0786 – Lead motions: the crash at +, the strip after a stop, the window's small faults

**Who:** worker · **Status:** open – can start · **Branch:** `task/0786-lead-motion-window-fixes`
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

- [ ] 200 presses of + in the real app without a stop (with lead motions of lead motions); tests green
- [ ] 2, 3, 6 fixed (pictures); merged after a green run; report filled in (model and effort, right or not)

---

## Report (filled in by the chat that did the task)

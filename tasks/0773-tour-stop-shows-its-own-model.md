# 0773 – A test tour stop shows only the model it is about

**Who:** worker · **Status:** open – can start · **Branch:** `task/0773-stop-shows-its-model`
**Started by:** lead, 21 Dec 2026 (owner 11:18, screenshot of stop 77 "A drawn cable route": the gantry with its hoses
and chain, the A-frame with the wire and the third model all show, "when only 1 should be") · **Model:** Opus · effort Medium
**Area:** `blender/tour.py` (`Stop`, `stop(...)`, `apply` – Go, Next, Back, the automatic run), the stops of the sets that
hold more than one model: `tour_sets/flex_drawn.py` (3 models), `winch.py` (2), `copies.py` (2), `copy.py` (2), and any
set that places more than one model by its build; `ui_tour.py` only if a row is needed; `tests/test_tour.py`.
**Not:** the lessons (0771 makes new sets – they use the new field from the start), the cable code. In `copy.py` /
`copies.py` only the existing stops' new argument (0769 may add a stop there: whoever merges second merges `main`).
**Waits for:** nothing.

## What happens

A set with several models builds them side by side in one scene (`flex_drawn`: hoses, chains, cable). Each stop is about
one of them; since 0521 Go looks through that model's close camera, but the 3D view still shows all of them (and in the
owner's view, from his own angle, the close camera does not help). A stop about the drawn cable shows the gantry, its hoses
and its chain as well.

## Do

1. **A stop names what it shows:** a new field on `stop(...)` – the model root(s) the stop is about (by the names the
   set's build gives them, as `DRAWN_CLOSE` does). A stop without it shows everything, as today.
2. **Go / Next / Back / the automatic run:** the other models of the set are hidden in the 3D view for that stop and
   shown again when the tour leaves it or moves to a stop that shows them. Hidden the way the app's own "Show only this"
   hides (in the view only, never deleted, never `hide_render` changed by surprise); a stop whose check or picture
   needs a hidden model says so and keeps it.
3. **The view goes to the stop's model:** Go frames that model (or looks through its close camera) in the owner's 3D
   view, not only `scene.camera`.
4. Every stop of `flex_drawn`, `winch`, `copies`, `copy` and any other set with several models gets the field; a stop
   that really is about all of them ("Replaced CAD parts are hidden", the kinds row) says so.
5. Saving the tour project, ending the tour, or opening another stop never leaves a model hidden.

## Done when

- [ ] stop 77 "A drawn cable route" shows only the A-frame with its wire; its neighbours only theirs – a picture of
      three stops before / after (`tasks/0773/`)
- [ ] every stop's check still passes; the automatic tour's pictures show one model where the stop is about one
- [ ] `test_tour.py` checks that a stop's other models are hidden at Go and back after it; `changes/0773.md`
- [ ] merged after a green run; report below (which stops changed, any that keep several models and why)

---

## Report (filled in by the chat that did the task)

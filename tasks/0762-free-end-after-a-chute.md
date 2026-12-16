# 0762 – Draw cable route: a free end after a stern chute is refused

**Who:** worker · **Status:** open – can start (0761 merged, 0.2.595) · **Branch:** `task/0762-free-end-chute` or the session's
**Started by:** lead, 16 Dec 2026 (found by the worker of 0758, passed on by the owner 15:14) · **Model:** Opus · effort High
**Area:** `blender/paths.py` (`_free_end`, its place in `_route` / `check_route`, `_read_back_words`), the free end in `core/paths.py` only if needed; tests; the guide's cable chapter.
**Not:** the cable into the sea (0532 lane), speed of the pick (0761). **Waits for:** nothing

## What happens

Draw cable route over a stern chute whose curve is **less than 90°**, then Enter for a free end: refused with "'CHUTE' and 'CHUTE' overlap". The same after a tensioner (the
worker's words; which parts were clicked there is not known, reproduce it).

**The lead's reading (code read at 0.2.593, not run):** `_free_end` always puts the end 0.5 m straight down beside the last wheel, as if the cable turned a full quarter round it. A chute that stops
earlier cannot carry the cable that far. `_read_back_words` then also tells the user he clicked the part twice, which he did not.

## Do

1. Reproduce both, with invented models: chute curves of 30, 60 and 85°, a full sheave, a tensioner with and without inlet rollers, a single flat roller. Tests that fail today.
2. **The free end leaves the last thing the way the cable runs there:** off a curve that stops early, straight on from where its surface ends; off a tensioner or a roller in a straight line, straight on
   in the line of the cable; off a full sheave or a drum, hanging down **as today**. It never goes through a part it just passed.
3. Both ends (a route can also start free), flipped sides, and parts that turn or move (a chute on a moving frame).
4. The refusal's words are true: "clicked twice" only when that is so.
5. Every route in `tests/data`, the lessons and the tour that is drawn today keeps its length and shape.

## Lead's addition (16 Dec 23:1x): two more cable faults, after the free end (0757's report, points 2 and 11)

6. **A wheel the cable reaches only later** (a pulley on a frame that tilts): in the CAD pose the cable does not touch it, and no button gives it a wrap of 0° there. With it, Build warns; without it, the wire passes
   through the frame for about a second. → a tick on the contact, "Only when the cable reaches it": no bend until the straight run meets the wheel, on the side it meets it.
7. **A grip on a tensioner without inlet rollers** can land out of order along the route (the cable looped back over the tensioner). → the grip's place follows the route; two machines in a row stay in order.

The free end (1 – 5) is merged on its own first if 6 and 7 take longer.

## Done when

- [ ] the cases under 1 draw in the real app, with a picture each
- [ ] nothing changed for routes that worked; cable tests green
- [ ] guide, CHANGELOG; merged after a green run

---

## Report (filled in by the chat that did the task)

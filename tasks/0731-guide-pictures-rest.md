# 0731 – Guide pictures that show today's app, last part

**Who:** worker · **Model:** Sonnet · effort Low · **Status:** open – can start · **Branch:** `task/0731-guide-pictures-rest`
**Started by:** lead, 22 Dec 2026 (guide audit 0677, retakes D; 0730 did the part before)
**Area:** `docs/img/`, the lines round these pictures in `docs/guide/` (chapters 6 Animation, 7 Render queue, 8 Lifting), `tools/guide_screens.py` where a picture has no maker yet.
**Not:** any change in the app · text beyond what a new picture makes wrong · pictures of panels that a task in the queue or running changes (step 1).

## Goal

Every picture in the last chapters of the guide shows the app as it is now.

## Do

1. **Make the list:** the pictures 0677 marks for retakes D, plus `panel_5_screens` and `panel_7_queue` (left over from 0730), less the ones 0730 already made. Leave out what 0532e, 0655e, 0657d, 0772, 0777 and 0778 change; name those in the report.
2. Retake each with `tools/guide_screens.py` or the real-app test that makes it, as 0730 did (its report says how, per picture). Look at each one, cropped small.
3. Correct the words beside a picture where a button or a name changed.
4. A contact sheet old beside new in `tasks/0731/`.

## Done when

- [ ] every picture on the list: new, or "kept" with the reason
- [ ] `docs/img/` at most 10 % bigger
- [ ] guide builds; `tests/test_user_guide.py` and `test_guide_source.py` pass
- [ ] report, queue for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

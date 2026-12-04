# 0481b – The user guide's side-panel pictures in the new look

**Who:** worker · **Status:** waits – after **0481a** has merged; then can start · **Branch:** `task/0481b-guide-pictures`
**Started by:** lead, 4 Dec 2026 19:2x (study 0481's build plan; the owner's picks 19:12) · **Model:** Sonnet · effort
Low
**Area:** `docs/img/` (the side-panel pictures only), `docs/USER-GUIDE.md` (only a picture's file name or its caption
when the look changed what it shows). Docs only – a docs run, no app code.
**Not:** `fresing_render/`, `tools/` (if `tools/guide_screens.py` needs a fix, stop and say so in the report), pictures
that show no side panel, the Fresing 400 or a model of its size class.

## Why

0481a gives both side panels the owner's new look (step bars, darker function rows, the green line, titles at the left,
green arrows). About 91 of the guide's 192 pictures show the side panel in today's look – a user who compares them with
the app gets confused.

## Read first

`tasks/0481a-side-panel-look.md` (its report: what changed), `tools/guide_screens.py` (how the guide's pictures are
taken), `docs/USER-GUIDE.md`'s picture lines.

## Do

1. List the guide's pictures that show the side panel (left or right) – count them in the report (the study counted 91).
2. Retake them with `tools/guide_screens.py`, with `FRESING_WORKSPACE_START="All functions"`, the same states as before.
3. Look at each panel's crop yourself: the look as in 0481a's pictures, no coloured marker dot left on any row, text
   sharp. A picture that now shows something else: fix its caption.
4. Keep the files' names (the guide's links stay); keep file sizes in line with today's.

## Done when

- [ ] every side-panel picture retaken and looked at; captions checked
- [ ] docs run green; merged with the version claim if the release rules ask for one (CLAUDE.md section 2); report with
      the list of retaken pictures and any that could not be taken
- [ ] TASKS.md: this row done

## Report (filled in by the chat that did the task)

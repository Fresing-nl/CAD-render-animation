# 0643 – Background: showroom / exhibition stand

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0805 and 0815 merged (both change `blender/surroundings.py`) · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (study 0570, the owner's pick next = fabquay + showroom)
**Area:** new `core/showroom.py` and `blender/showroom_looks.py`; one new kind in `core/surroundings.py` and `blender/surroundings.py`; tests
**Not:** the brand kits themselves (`core/brand.py`: read only) · the halls and the quay · screens as such (0579)

## Goal

One click puts the machine on an exhibition stand in the company's own colours and logo, ready for a sales picture.

## Background

- Study 0570, row 8: the studio, a stand floor, walls carrying the brand kit; small effort. The study's rule was: only the choice and the brand kit are stored.
- A background is a `Kind` in `core/surroundings.py` `KINDS` with a number that is stored in projects: **add at the end, the next free number, never a renumber; yours is 12, 0639a's is 11 (lead, 22 Dec), whoever merges first** (0639 – 0642 will add theirs too: look at `main` first).
- A brand kit has `logo`, `color1`, `color2`, `font`, `contact`; `brand.all_kits` always has the shipped one.

## Do

1. **The stand,** sized from the machine: a floor with an edge and a joint pattern, a back wall and one side wall, a light frame above. Room to walk round the machine. Fits a 1 m and a 40 m machine; above that a hall floor without walls.
2. **Three styles** in one list: Clean white · Dark with light lines · Wood and plants (plants from the app's own).
3. **Brand:** the logo on the back wall at a sensible size, `color1` on a wall band, `color2` on the floor's edge, the contact line small. No logo: the kit's name as text. A setting picks the kit; start with the project's own.
4. **Light:** a soft light for the stand, so the machine stands out from the wall. The logo stays readable and its colours stay the brand's (white balance and exposure checked, numbers in the report).
5. **Things around,** one tick, off at the start: counter, two stools, a leaflet stand, one person.
6. The wall never stands between the camera and the machine: walls seen from behind are not drawn, as the halls do.

## Done when

- [ ] pictures of the three styles with the test mill and the test crane, with the shipped kit and an invented one; **the owner's OK before queueing**
- [ ] render time against Solid colour and against Clean factory hall
- [ ] only the choice, style, kit name and the tick are stored; the picture of the logo goes with a project that leaves the PC
- [ ] an older project looks the same
- [ ] tests for what is new; `changes/0643.md`; tour stop, PC-check line, function entry and guide section where the owner sees something new
- [ ] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._

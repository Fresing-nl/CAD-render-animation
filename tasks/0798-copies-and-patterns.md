# 0798 – Copies in a row, a grid, a circle or along a line

**Who:** worker · **Model:** Opus · effort Medium (on 0293's copy code) · **Status:** running · **Branch:** claude/optimistic-cerf-ptulso
**Started by:** lead, 22 Dec 2026 (owner: "maybe the possibility to easily copy and pattern objects / machines across the project")
**Area:** new `core/pattern.py` (no Blender), `blender/pattern.py`, `ops_pattern.py`, `ui_pattern.py`; `blender/copy.py` (calls only, a batch way in); one row in `ui_place.py` and the right-click menu; additive: `props.py`, `core/places.py`, functions, tour, PC check, guide
**Not:** dragging over the ground (0797 owns `place.py` / `ops_place.py`); plants and rocks (0628's scatter); "Use this set-up on…" (0769)
**Beside 0797:** both add one row to `ui_place.py` and the right-click menu; whoever merges second keeps both.

## Goal

Select a machine, choose **Pattern…**, see the copies at once in the 3D view, change the number and the distance, press Make. Ten machines in a hall, turbines in a park, bollards along a quay – in a few clicks and without the project getting slow.

## Background

- **There is already** (0293, 0374, 0524): Copy / Paste with joints, cylinders, mechanisms, hoses and cables; meshes are shared; a copy lands beside the original. Read the docstring of `blender/copy.py`. What is missing: more than one at a time, a layout, changing it afterwards.
- Each full copy adds all its objects: ten copies of a 1,000-part machine are 10,000 objects. Blender's own cost grows with the number of objects (CLAUDE.md section 8, task 0498).

## Do

1. **Two kinds, asked in plain words:** **Working copies** (own joints, each can move by itself) and **Light copies** (look only: one instance each, they show the original's looks and its present pose, nearly free). Light is proposed when the copies would add more than ~5,000 objects; the window says how many objects each kind adds. Say what a light copy does when the original's joints move, and offer **Make this one a working copy**.
2. **Layouts:** Row (number + distance, or number + total length) · Grid · Circle (number, turn with it or not) · Along a line (a drawn curve, a road, a quay edge). Distance between middles or gap between machines. Leave single ones out by clicking them in the preview.
3. **Live preview** as outlines or light copies while numbers change; handles in the view for distance and number; typed numbers in the user's units.
4. **It stays a pattern:** a row in 2 Structure, reopened and changed later (number, distance, layout); one copy taken out of it when needed. The settings are saved, light copies are made again from them; working copies keep the work done on them, and lowering the number asks before it removes one with work on it.
5. **On the ground:** a tick **Each on the ground**. When 0797's `core/ground_place.py` is on `main`, use it; until then the one floor height, and name it as a follow-up.
6. Colours: working copies may get another look; a light copy follows the original.
7. Renders, the render queue, the 3D page, a model update, save / reopen, copy to another project: light copies come along everywhere, or the place says in words that it leaves them out.

## Done when

- [ ] every layout with both kinds on the test mill and the crane; pictures
- [ ] numbers: 10 and 100 copies of the crane and of a 1,000-part machine – time to make, objects, project size, a turn of the view, a Cycles frame; both kinds
- [ ] one undo step; save and reopen; changing the pattern later; a model update of the original
- [ ] real-app test; tour stop, PC-check line, guide section with one picture, function entry; tooltips; saved fields marked in `tests/data/compat/fields.json`
- [ ] full run green, report, queued for the merge train

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

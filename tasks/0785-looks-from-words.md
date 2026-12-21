# 0785 – Looks from words, without AI: the words table (0596's H2, rules only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0785-looks-from-words`
**Started by:** lead, 21 Dec 2026 (study 0596's H2; owner's pick 9: rules first – RAL codes, paint and part words, the
STEP's paint; the AI reads the rest later where a project's AI level allows)
· **Model:** Sonnet · effort Medium (a word table and one line in a panel, on `core/ral.py` and `colour_words.py`)
**Area:** new `core/look_words.py`, `blender/ops_looks_words.py`, `tests/test_look_words.py`; additive: one
"Describe the looks" line in 3 Looks, a words-table hook at the import (the import settings window's paint rows).
**Not:** any AI reading (later, after the helper's look tools), the photo route (not now – pick 10), the importer's
material order (the three Import-lane faults in 0596's "For the lead" are their own small fixes).
**Independent check:** the second AI's review after merge.

## Goal

The owner types (or pastes from a customer's spec) "frame RAL 5010, cylinders chrome, guards RAL 1023, gratings
galvanised" and the matching parts get those looks – on a fresh import and from 3 Looks – with what was not understood
listed plainly. No AI, nothing leaves the PC.

## Background (read only these)

- `tasks/0596-study-ai-helper-looks.md` the words part (what the rules got right without a model, the words EN / NL /
  DE) and H2; the prototype `tasks/0596/proto/look_words.py`, `photo_words.py` (words only), `parts_lists.py`.
- `core/ral.py`, `core/colour_words.py`, `core/cad_materials.py`, `core/part_types.py` (part words the app knows).

## Do

1. `core/look_words.py`: RAL codes (Classic), colour and finish words, material words (galvanised, stainless, chrome,
   rubber …), part words (frame, guard, cylinder, grating, rail …) in EN / NL / DE → (which parts, which look). Parts by
   name, part type and the STEP's own paint group; the STEP's paint wins unless the words name the part.
2. "Describe the looks" in 3 Looks: a text line, a preview list ("frame – 34 parts – RAL 5010 Gentian blue"), Apply as
   one undo step; "Not understood: …" for the rest.
3. At the import: the same words, kept per user as a small file (`<config>/fresing_look_words.json`), offered for the
   next import ("use last words").
4. Tests on the test models and 0596's word sets; guide line; `changes/0785.md`.

## Done when

- [ ] the example sentence above works on the crane and the press (pictures); NL and DE variants tested
- [ ] nothing understood wrongly without saying so; tests green
- [ ] merged after a green run; report filled in (model and effort, right or not)

## Not in this task

AI; photos; new materials.

---

## Report (filled in by the chat that did the task)

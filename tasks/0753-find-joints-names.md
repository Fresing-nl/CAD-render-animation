# 0753 – Find joints, part 2: names and bought parts (0590's AJ2)

**Who:** worker · **Status:** open – can start when a code slot is free · **Branch:** `task/0753-find-joints-names`
**Started by:** lead, 21 Dec 2026 (study 0590 pick 2 – propose bought parts from their names, the user ticks; 0751's
open points) · **Model:** Opus · effort High (joints; axes from a part's own faces)
**Area:** new `core/auto_names.py`, `tests/test_auto_names.py`; one added step in `core/auto_joints.py` (`find`); new or
extended truth files in `tests/data/auto_joints/`; `core/part_types` and `core/fasteners` are **read, not changed**.
**No Blender, no UI** – 0754 shows what this finds.
**Not:** the button and making joints (0754, may run beside), travel limits, machine learning (pick 5: not now).
**Independent check:** a **Claude breaker subagent** (new joint rules) that writes the held-out truth for the names
cases **before** any tuning, as 0751's subagent c did; plus the second AI's review after merge.

## Goal

Where shapes alone cannot tell, the part's name does: a carriage on its rail, a rod in its piston, a tool in its holder,
and a bought part drawn as one solid – a hinge, a slewing bearing, a rotary actuator, a cylinder – is proposed as a
joint by itself, with its axis from its own round faces. Every such proposal says in `why` that it came from a name.

## Background (read only these)

- `tasks/0751/AUTO-JOINTS-API.md` ("For 0753") – the interface you add to; `Proposal.source = "name"`, `alternatives`.
- `tasks/0751-*.md` report: the misses that need names (the sequence frame's carriage and the crane's trolley – a box on
  a box with no play; the stress model's doors, crane and davit – hinges and slewing rings drawn as touching solids, 0
  of 8 found) and the misses that are drawing gaps (leave those).
- `tasks/0590-study-auto-joints.md` rows D and E, AJ2; the owner's pick 2.
- `core/part_types.py` (the app's part words), `core/fasteners.py`.

## Do

1. **Names layer** in `core/auto_names.py`: pairs by name – rail / carriage (guide, slide block, linear bearing), rod /
   piston / barrel, tool / holder, shaft / bearing – in EN, NL, DE as `part_types` has them, plus the supplier
   notations the app knows. A pair the shapes call fixed but the names call a slide or turn becomes a proposal with
   `source="name"`; where shape and name disagree, both are given and name each other in `alternatives`.
2. **Bought parts drawn as one solid:** a part named hinge, slewing bearing / slew ring, rotary actuator, swivel, or
   cylinder (and the part words for them): a turn (or slide for a cylinder) on the axis of its own largest round faces;
   what turns = the side its bigger neighbour is not on, with `doubts` when that is unclear. One part cannot be split, so
   say in `why` that the solid moves as one with the chosen side.
3. Names never overrule a sure shape result without saying so; "Part12" style names add nothing (test).
4. **Truth and floors:** the breaker subagent writes truth for the stress model's 8 joints and the box-on-box cases
   first; the scoring test keeps 0751's floors (40 found / 3 wrong on the six; held-out 37 / 0) and adds the new ones.
   Target: the stress model's 8 joints, 0 wrong; the crane's trolley and the sequence frame's carriage found.
5. Time on the stress model stays within 0751's bar (≤ 10 s, ≤ 300 MB extra); numbers in the report.

## Done when

- [ ] stress model: the 8 joints proposed (or each missing one explained), 0 wrong; the two box-on-box carriages found
- [ ] 0751's floors still hold; a test that a meaningless name changes nothing
- [ ] breaker's truth written before tuning; its findings fixed or listed
- [ ] merged after a green run; report filled in (model and effort, right or not)

## Not in this task

Anything in `blender/`; the six models' drawing gaps (a disc floating 2.5 mm over its stand); travel limits.

---

## Report (filled in by the chat that did the task)

# 0869 – A deep trench, and a look into the ground (0869a, b)

**Started by:** lead, 23 Dec 2026 · **In the app by 2 January 2027.** The rules of 0868 hold.
**Reads:** `tasks/0861/SOIL-API.md`. **Looks right, is no calculation** of trench depth, forces or stability: say so where it is shown.

---

# 0869a – A deep, narrow trench (no Blender)

**Who:** worker · **Model:** Opus · effort High · **Status:** **running** (23 Dec), beside 0861b (0861b does not write `core/soil.py`) · **Branch:** the session's
**Area:** `core/soil.py`, `tests/test_soil.py`, `tasks/0861/SOIL-API.md`

0861a's sand slides to its slope. A slot 1 m wide and 8 m deep would become a crater about 25 m wide. A real chain trencher keeps the slot narrow: soil stays in it, stirred, or a box holds the walls; behind the machine it falls shut.

1. **A tool that holds the walls:** inside its box the slot stays open and upright. Up to 10 m deep, 0.3 – 3 m wide, in every soil.
2. **Behind it:** ★ falls shut within a set number of metres, leaving a shallow dip and loose soil on top · stays open (clay) · a share between. The books stay right to 0.1 %.
3. **What comes up:** a part of the soil goes to heaps on one or both sides, or is taken away. The share is a setting; the default looks like a chain trencher in sand.
4. **Depth changes while it goes:** the tool goes down at the start, to another depth half way, and up at the end.
5. **A profile for 0869b:** at any place, the bottom of the slot, its walls, and what is disturbed soil and what is not, also where the slot is shut again. A height map alone cannot tell this.
6. 200 m of slot 8 m deep: at most 25 ms a picture, under 200 MB; a jump gives what playing gives. All tests of 0861a stay green.

**An independent tester:** a slot across a slope, one that crosses itself, a turn, standing still, the tool pulled out straight up, two machines behind each other.
**Done when:** the checks are tests · a sheet of pictures from the numbers · SOIL-API brought up to date, with the lines 0861b needs to offer it.

---

# 0869b – A look into the ground

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0861b (the drawn ground) and 0869a (the profile); pictures for the owner's OK · **Branch:** the session's
**Area:** new `core/ground_cut.py`, `blender/ground_cut.py`, `ops_ground_cut.py`, `ui_ground_cut.py`; reads the sea's cut-away (0148), does not change it

The picture that explains the machine: the earth cut open along the way it goes, with the digging tool and the cables visible under the ground.

1. **Cut the ground open:** along a drive or a line, at a chosen distance beside the machine, or as a window that travels along with it. Moves smoothly open and shut in a film.
2. The cut face shows **layers** (1 – 5, name, thickness, colour and grain; top sand, sand, clay, gravel), the disturbed soil of the slot in another shade, the groundwater line when asked.
3. What is under the ground (chain, guide, cables) is seen whole: the cut goes in front of it, never through it, unless asked.
4. **Depth marks:** a scale in metres and one dimension line "to the cable", which follows the depth while it changes. Font and colours of the app's labels.
5. Without live sand it works too: a still terrain and a slot of given size.
6. Cycles and EEVEE, the queue and a saved scene give the same picture. **Works on a beach and under the sea** (owner, 23 Dec: the machine drives from the beach into the water): sea and ground cut open together along one plane, water above, layers below, no gap and no flicker where the water line crosses the cut.

**Done when:** three stills and a clip of 5 s for the owner's OK (**"WAITING FOR YOU:"**), then `[full run]` · tour stop, guide.

# 0819 – Big woods stay quick: far trees in simpler pieces, in the 3D view and in renders

**Who:** worker · **Model:** Opus · effort High (performance work) · **Status:** open – can start once 0818a is on `main` · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (owner: trees for areas made from satellite data "need to be well optimized"; study 0799 idea B, its tasks 3 and 4; study 0636 R6, the woods part)
**Area:** new `core/scatter_cells.py`, new `blender/maker_scatter_view.py`, small hooks in `blender/maker_scatter.py`; PC check (Heavy line)
**Not:** new plants (0818) · the land out to the horizon, roads and buildings far away (0636 R6) · skipping what is behind hills (0799: not worth it)

## Goal

A square of 2 km with a million trees turns in the 3D view about as quickly as the machine alone, and a render of 25 km² of wooded land fits in the memory of a normal PC.

## Background

- **0799 proved it in the view** (test machine without a graphics card, 1 million plants on 2 km, machine of 11,228 parts): 2.6 – 3.1 s a picture today, **0.75 – 0.93 s** with three steps by size; without any plants 0.63 – 0.71 s. With 100,000 plants there is little or no gain, so it must switch itself on by the number of plants.
- Its way: near = the app's plants; middle (under 40 picture points) = 8-triangle crowns, one mesh per 64 m square; far (under 12 points) = one surface over the tree tops.
- **Its weak spot:** from high up the far wood was smoother and darker, and its edge showed.
- **Renders:** a million single trees cost about 1.7 GB; 25 km² with 2.2 million trees took 5.4 GB; 100 km² did not fit in 14 GB (0636, section 4).
- Prototype: branch `claude/cool-newton-illkzk`, `tasks/0799/proto/`. Take ideas and code from it, never the branch.
- The owner's graphics card is **not measured**: 0799's kit waits for his run. If its numbers are there when you start, use them for the switch points.

## Do

1. The squares: which plant is drawn how, worked out per square; only changed squares again (paint, a building moved, water).
2. The far surface with the right colour and speckle: it takes the kinds' own colours and their shares (0818a), and light and shade of the crowns.
3. No edge to see: neighbouring steps overlap and thin out into each other. A slow fly-over of 10 s, looked at frame by frame.
4. The same steps in Cycles: near trees whole, far trees as squares, further as the surface. Shadows and reflections of a wood that is outside the picture stay.
5. It switches itself on by the number of plants and the size of the site; nothing to set. Walking through the scene must not stutter: spread the work over several pictures.
6. Nothing of it is saved in the project.

## Done when

- [ ] 0799's table again (100,000 and 1 million plants, 260 m and 2 km), before and after, machine named
- [ ] memory and time of one render at 1, 4 and 25 km² of wooded land, before and after; **aim: 25 km² under 3 GB**
- [ ] a small site looks and costs exactly as before
- [ ] pictures and the fly-over for the owner's OK (stop with "WAITING FOR YOU:")
- [ ] a Heavy line, so the owner's PC check says what his card does
- [ ] `changes/0819.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._

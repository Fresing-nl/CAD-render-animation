# 0755 – Study: buildings of every kind from a generator – houses, offices, shops, farms, industry – outside, and inside when wanted (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0755-study-building-generator` or the session's
**Started by:** lead, 16 Dec 2026 (owner 01:15) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0755-*.md`, `tasks/0755/`, `tasks/0755_page/` and this row, each `[skip ci]`.
**Not:** app code on `main`; workshops, halls and the drydock (study 0635 did those); fetching map data (0636 did that); moving a
building and the ground under it (study **0756**, beside you); deciding the open picks of 0635 and 0636.
**Waits for:** nothing

## The owner's words (16 Dec 2026)

> "There I started on a house generator in blender, this could also possibly be used as a base idea for the generator of houses/buildings
> for the world map generation and then place suitable generated building of all kinds. Interior for our work is in most use cases to much,
> but if someone needs to show of an item for house use it can be very useful with a house generator that also does interior generaton
> easily. So the option for interior is included."

## Goal

One plan for how a map area or an invented area gets **suitable buildings of all kinds**, cheap enough for thousands, each one editable, and how
**one** of them can get a furnished inside to show a product in. Outside only is the normal case; the inside is an option that costs
nothing while it is off.

## The owner's own house builder – rules first

The owner has an earlier house builder of his own in a **private** repository. The start sentence names it; this repository does not.

- **Read only.** Never write its name, its project, its file names or its texts in this repository, in a commit message or on a branch.
  In the report it is "the owner's own house builder".
- **Copy nothing from it** – no code, tables, text or pictures – to `main` or to any branch here (every branch is public), **until the lead has
  written in this file that the owner allows it.** Ideas, described in your own words, and numbers you measured are fine.
- Pictures of it go only to the owner, in the chat. Work on it in a folder outside this repository's checkout.
- If the start sentence gives no access, say so in one line and do the rest of the study without it.

What the lead saw (16 Dec, a quick look, one house rendered): a short description ("3 bedrooms, 2 floors, a seed") becomes a room plan, checked
walls, doors and stairs, and furniture that keeps doorways free; four detail levels from a painted box to furnished rooms; changes by hand are
kept at a rebuild. Limits: a fixed grid, rectangular outlines, plain furniture, and walls that look like a pattern, not like real brick. The
lead expects its **rules** to be worth more to us than its shapes. Prove or correct that.

## Background (on `main`)

- **The form a building has today:** one settings dict, `core/workshop.py` (`tasks/0618/WORKSHOP-API.md`); on the ground through
  `core/workshop_site.py` (0630a, `tasks/0630/SITE-API.md`): shed, store, hall, office, all **one storey**. Looks: `core/workshop_looks.py` (0621).
- **0635** (`tasks/0635-study-workshop-generator.md`): kind + size + seed → settings, never meshes; own number maker, one stream per rule
  group; its picks are open.
- **0636** (`tasks/0636-study-real-place.md`): a place from map data gives footprints, a height for 30–70 % and a roof for 0–48 % of the
  buildings; 17,190 buildings at 25 km². Windows and doors are a guess. Its picks are open.
- **0630's finding F6:** thousands of map buildings must not become workshop parts; they need one merged "mass" form, with "Make it a
  workshop" for one of them.
- **The House lane** (0114, `core/house_scene.py`): a house drawn in House Planner comes in through the public format. Work only from the
  public format repository; never attach House Planner itself (CLAUDE.md 6).
- The asset picker (0508 – 0510) has furniture from outside libraries with their licence stamp.
- The owner's bar for this lane: it must look real; pictures for his OK.

## Do

1. **What to take from the house builder.** Run it, measure it (time, shapes, what its checks catch), then a table: rule or idea · take / change /
   leave · why · what it becomes here.
2. **One form for a building.** Compare three ways with a prototype, not only on paper: (a) the workshop dict grows storeys, inside stairs
   and windows per floor; (b) a second kind of building beside it; (c) the mass form only, until one is opened. Which one keeps "always
   editable in the tab", the looks, the doors, saving and old projects whole? What breaks in each?
3. **The kinds**, with what makes each look right and dated sources for the sizes: detached, semi-detached and row houses, flats, farm and
   barn, shop street, office, school or public building, small industry (hand over to 0635's kinds at the right size). At least two regions
   (the Netherlands first), because a house that fits one country looks wrong in the next.
4. **Suitable for its place.** From a map: footprint (any outline, also L, T and inner yards) + height + the map's own words + its neighbours →
   kind, storeys, roof, fronts facing the street. Without a map: plots along a road of 0629. The same place and seed always give the
   same buildings. Say what happens where the map knows nothing.
5. **Thousands of them.** Levels by distance (block, light outside, full outside) and as copies where possible. **Measure 100, 1,000 and
   10,000** buildings: build time, memory, project size, a render and the 3D view; name the machine. Find where it stops being usable.
6. **The inside, as an option for one building.** Rooms, stairs and furniture by rules. Then the owner's real case: **the user's own
   product stands in a room** – find a fitting room and place for it, keep the space round it free, cameras that work inside (a wall cut away, the doll's house view, a
   normal room view), daylight through the windows. Which furniture: made by code, from the picker, or both? When is House Planner the
   better way, and can a house made here go there and back?
7. **Does it look real?** The same house from the street and one room, rendered with today's looks. Judge them honestly beside public reference
   descriptions, and rank what is missing (brick relief, window depth, curtains, wear, roof edge …) with its render cost.

Subagents: at most 3, interfaces first (CLAUDE.md 2). One agent that designed nothing tries to break the generated houses: rooms without a door,
a stair into a wall, a window in a neighbour's wall, a 2 m wide house, an outline with a hole.

## Report

In short (plain words) · the table of 1 · the form chosen and why · the kinds · numbers with the machine named · proposed build tasks in small
pieces (files, model, effort, order, what waits for 0630b / 0629 / 0635's and 0636's picks), **outside first, inside last** · what changes in
0635's G-tasks and 0636's R2 / R5 · **choices for the owner (≤ 6, a ★ each)** in `tasks/0755_page/index.html` (one offline file, Copy bar,
lists and tables as HTML, checked at 390 px). The lead joins them with the open picks of 0635, 0636 and 0756 into **one** pick page.

## Done when

- [ ] three kinds × three seeds and one real-shaped outline (invented, not a real address) generated by your own prototype, all passing the checks
- [ ] the same seed gives the same building; a change by hand survives "Again"
- [ ] the 100 / 1,000 / 10,000 measurements
- [ ] one furnished house with an invented product placed in a room, in pictures
- [ ] nothing from the private repository in this one (say how you checked)
- [ ] report and pick page; this row "done – findings"; pushed `[skip ci]`

---

## Report (filled in by the chat that did the task)

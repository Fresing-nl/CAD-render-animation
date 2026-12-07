# 0570 – Study: backgrounds round 2 – every one-click background better, and new ones (drydock, a workshop with a working overhead crane, …) (findings + pick page)

**Who:** worker · **Status:** open – can start (brief 7 Dec 2026, 20:1x) · **Branch:** the web session's own
**Started by:** lead, 7 Dec 2026 (owner's wish 19:46, box 20:0x) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0570-study-backgrounds-round-2.md` (report), `tasks/0570/` (scripts, measurements,
pictures), a pick page `tasks/0570_page/` (index.html + img/). Every push `[skip ci]`, touching only these and this
TASKS.md row. **No change to `fresing_render/`.**
**Not:** the surroundings **maker** (terrain brushes, painting, the Workshop tab with rooms / doors / a floor plan) –
that is **0571**, running beside you; say where a background should come from the maker instead of being hand-built.
Not the sea's waves (Sea lane: 0554 / 0405 / 0403), not the 360° photo libraries (0506–0512), not the Fresing 400 or a
model of its size class, not the owner's files.

## The owner's words (7 Dec 2026, lead chat)

> "I want to at one point improve all backgrounds, and add more options such as a drydock and more like a workshop
> with working overhead liftcrane."

## What the app has today (grepped 7 Dec, `main` at 0.2.408)

- `core/surroundings.py` `KINDS` – stored enum with **explicit numbers**: COLOR / TRANSPARENT / SKY / HDRI (studio,
  photo) and **SEA 4, DECK 5, QUAY 6, FACTORY 7, CNC 8, ASSEMBLY 9, WAREHOUSE 10** (built in 3D by the app from Box /
  Beam / Tube / Quad / Loft shapes, `build(kind, size, detail)`, Simple / Detailed). New kinds = new numbers **at the
  end** (CLAUDE.md 6, baseline rules; 0480f's lesson).
- The assembly hall's overhead crane (`_crane`, ~line 840) is **scenery only** – yellow beams, nothing moves, not a
  crane in the Lifting plans. The lifting library knows the kind `overhead_crane` (`core/lifting_library.KINDS`) but
  ships none (`data/lifting/` has AT / CC / KB cranes only); Lifting **L8** (workshop cranes, forklifts) was planned
  17 Nov and never briefed.
- Since 0016 the halls got props / people / floors from the assets pack (0362, 0.2.344), light looks (0017), weather
  (0109), the sea round 2 (0402, 0404), Real size checks (0258–0264), Fit surroundings (0043), the view clip (0193).
- **Study 0311** (23 Nov, branch `task/0311-study-surroundings-maker`, never published) ranked new one-click
  backgrounds: Building site ★, Onshore wind farm ★, Industrial yard ★, Road & crossroads, Harbour basin, Beach /
  landfall, Meadow, Forest edge, Snow, Desert (its section A) and proposed **P1 = six new backgrounds from today's
  pieces**. Read its report section A + C (costs) and reuse its prototype's ground materials
  (`tools/surroundings_proto/` on that branch) – **re-check each row against today's app**; this study's page
  replaces 0311's section A (0311's page will not be published on its own).
- Learning sets 0233 have their own hall / studio sets; the asset picker 0508 gets an Environments tab.

## Do

1. **Every one of today's 11 backgrounds, judged honestly.** Render each on two invented models (the test crane +
   one offshore-sized frame, e.g. 0465's ship generator's module or the Lifting AT-100 in its Working pose) at the
   app's own Final look: **before** pictures. For each: what reads as fake (repeats, flat light, empty corners, wrong
   scale – 0258's real-size table), what is missing, what is slow. A table: background · top 3 faults · fix · cost.
2. **Fix proposals, prototyped.** For the five worst faults, prototype the fix in `tasks/0570/` scripts (never in
   `fresing_render/`) and show **after** pictures beside the before ones. Keep the app's rules: looks very good with no
   set-up; app-made materials by default (0311 D); props and people from the pack (0362); nothing slower than ~1.3 ×
   today's render time without saying so (0344 pick).
3. **New backgrounds – a ranked list**, at least: **Drydock** (owner), **Workshop with a working overhead crane**
   (owner), 0311's list (re-ranked), and others you find the users need (offshore wind, cable lay, cranes, machines,
   vehicles): e.g. a **fabrication yard / assembly quay with a big crawler crane**, a **mobilisation quay beside a
   vessel**, a **test bay / pit**, a **clean showroom / exhibition stand** (sales). Per row: who needs it, what it holds,
   built from today's pieces or needs 0571's maker, cost, size in a project (CLAUDE.md 6: keep saved data small – a
   background stores its choice + settings, the meshes are rebuilt).
   - **Drydock – findings first:** what a user would put there (a vessel in dock with the machine on its deck being
     mobilised? the machine on the dock floor? a machine being lifted in by a dock crane?). Graving dock (dock walls,
     floor, keel blocks, gate, side cranes on rails) vs **floating dock**; how the vessel comes in (an invented hull
     like the vessel deck's – **never** a real shipyard, a real vessel or the owner's employer's equipment; the demo
     vessel's equipment is private). Propose 2–3 variants with a mock picture each.
   - **Workshop with a working overhead crane – the crane as a real crane:** bridge travel, trolley travel and hoist as
     joints, so it plays in lead motions and can be the crane of a Lifting plan (span, capacity class, hook height from
     the hall; single / double girder; pendant or radio). Say what belongs in **this** background (a ready hall with a
     ready crane) and what in **0571** (the crane on a runway the user draws in his own workshop) and in Lifting L8
     (the crane as a library item with its WLL and checks) – one shared crane shape and rig, not three.
4. **Prototype the two owner's backgrounds** (drydock: the ★ variant; the workshop hall with its crane moving – a short
   clip of bridge / trolley / hoist) and **two of 0311's** – pictures and a clip, with build time, render time and
   memory on the web machine (4 cores, no graphics card; say so) and the triangle count.
5. **Order and tasks:** a table of build tasks (fix packs for today's backgrounds, new backgrounds in groups), each
   with model · effort, its files and what it waits for. Today's running branches in these files (7 Dec 20:1x):
   `task/0554-sea-fast-hs-tp` and `task/0555-build-stop-hooks` change `blender/surroundings.py` / `world.py`; the
   Scene & Render lane owns `world.py`. New kinds go in `core/surroundings.py` at the end of `KINDS`.
6. **A pick page** `tasks/0570_page/index.html`: before / after per background (click-to-zoom), the new backgrounds
   with a picture or clip each and an explanation per choice, **radios with ★ on your recommendation and a Copy bar**
   (`0570 pick: …`), fixed light colours (`:root{color-scheme:light}html,body{background:#fff}`), checked headless at
   1280 and 390 px. Pictures **2560 px wide + 100 % crops** where one render takes ≤ ~6 min on the web machine, else
   1920 px + crops (say which).

## Done when

- [ ] every current background judged with before pictures; five fixes prototyped with after pictures
- [ ] the ranked list of new backgrounds incl. drydock variants and the working-crane workshop; the split with 0571 /
      L8 written down
- [ ] prototypes, clips and numbers; the build-task table
- [ ] the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0570_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

## Report (filled in by the chat that did the task)

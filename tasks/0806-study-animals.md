# 0806 – Study: birds, fish and other animals that bring a scene to life

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done – findings · **Branch:** `task/0806-study-animals` (prototype only)
**Started by:** lead, 22 Dec 2026 (owner: "Research into animals, birds and fishes to add more feeling to the renders/animation.")
**Area:** findings only: `tasks/0806-*.md`, `tasks/0806/`, `tasks/0806_page/`; prototype on its own branch only. No app code on `main`.
**Beside it:** 0805 (the ocean floor) does everything that lies still. This study does what lives and moves.

**This repository is public.** Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

The owner sees in short clips which animals make his films feel alive, how good they look and what they cost, and picks what gets built.

## Background

- His films show offshore machines, ships, cable laying, quays, workshops and, later, landscapes. **The machine stays the subject:** animals are small, far off or passing, and never look like a mistake or a toy.
- The bar for everything outdoors is his: it must look real. Better five animals that hold up than twenty that do not.
- In the app already: people with a walk of their own (0157), plants scattered and left out of the camera's sight (0628), 11 sea types, terrain, ponds and rivers (0627, 0631). The camera under water waits for his picks (0597 part F).
- Everything is worked out at Build and stored: the same film twice, nothing in Python while playing.

## Do

1. **Which animals, where:** a table scene × animal. For example gulls round a ship and on a quay, gannets, a seal, porpoises far off, a shoal round a monopile, crabs and starfish; cows, sheep, horses, deer, crows, a dog on a farm road. Per animal: does it really live there, at which distance is it seen, how much feeling does it add?
2. **How they move**, from sources with links: gliding and flapping, a flock, a shoal that turns, grazing, walking, resting on a railing or bollard.
3. **Where the models come from:** made by ourselves · free to use (CC0) · bought. Read each licence at its source; mark what you could only read in a search result. It must allow use in a sold film, in an app that may be sold later and, separately, in this public repository. Look at other add-ons for ideas only; copy nothing.
4. **Two levels:** far (a few dozen triangles, thousands possible) and near (fur, feathers, scales?). Say honestly from which distance ours stop looking real.
5. **Prototype, four clips of 4 – 6 seconds** beside the same scene without animals: gulls round a working ship · a shoal round a monopile · animals in a field beside a machine · birds on a quay that fly up when something moves.
6. **How simple it can be:** one button "Add life" that knows the scene, one slider for how much, a list to leave animals out. They keep clear of the machine, the cable, the crane's load and the camera, and are not in the clash check.
7. **Cost:** render time, playing speed beside a machine of 11,000 parts, project size, the 3D page.
8. **When not:** a plain technical film, a lifting plan, a client's strict rules. What is the right default? (Lead's view: off.)
9. Sound (gulls, wind, waves) in one paragraph: worth a study of its own or not.

## The pick page

In `tasks/0806_page/index.html`, one file with its clips beside it. The owner's form since 22 Dec:
- the words used, explained at the top
- per choice: what you decide, how it is today, then every option with **what it is, for, against, "choose this if"**; the recommendation marked ★ and ticked; one line of advice
- plain English in short sentences, no code names; the clips where the choice is
- at most 6 choices and one list of animals to tick; a bar at the bottom with one line to copy that starts with "0806 pick:"

## Done when

- [x] the four clips, looked at frame by frame for sliding feet, wings through bodies and animals in the machine
- [x] licence table with links and how each was read
- [x] cost measured, machine named
- [x] report: In short · build tasks in order (files, model, effort) · what waits for 0597 F
- [x] pick page checked at 1280 and 390 pixels wide; this row "done – findings (pick page …)", pushed to `main` `[skip ci]`

---

## Report

**Chat / date:** Claude Code on the web, 22 Dec 2026. No app code changed, no app tests run. No subagents.
**Pick page:** `tasks/0806_page/index.html` (four clips with and without animals, six choices, a list of animals to tick).

### In short

- **Birds and fish made by our own code look real at the distance his films need**; gulls round a ship and gulls that fly up on a
  quay add the most. **Our cow holds only from about 25 m**: closer, the head is too pointed and the front legs bend like rubber.
- **They cost little:** 1 – 4 % more render time in the four clips, no clear difference in playing beside a moving
  machine of 11,000 parts, 1 – 22 MB more in the project for a one-minute film.
- **No free or bought model beats this for the app.** The CC0 land animals and birds I found are toy-like or statues (good CC0
  scans exist only of still sea animals: herring, crab, starfish); the shops' licences do not fit a
  public repository, nor an app that saves projects anyone can open in Blender.
- **My advice:** birds first (in the air, and standing birds that react), then a far-off farm, fish when 0597 F is there; own
  models; two levels (far, passing by); off by default; one button, one slider, one list.

### 1. Which animals, where

Sources (search result only): fish at a foundation [Couperus 2010](https://tethys.pnnl.gov/sites/default/files/publications/Couperus-et-al-2010.pdf); gulls and
cormorants at Thornton Bank [VLIZ 341222](https://www.vliz.be/imisdocs/publications/341222.pdf); gannets [pilot study](https://tethys.pnnl.gov/publications/possible-impacts-offshore-wind-farms-seabirds-pilot-study-northern-gannets-southern);
seals [Tethys](https://tethys.pnnl.gov/stories/seals-windfarms-north-sea); porpoises: a Wageningen report (edepot.wur.nl). Birds of farm and quay: general knowledge.

"Seen from" is measured for gull, fish and cow (section 4); for the others it is my expectation.

| Scene | Animal | Lives there? | Seen from | Feeling |
| --- | --- | --- | --- | --- |
| Ship, quay, wind farm | gulls in the air | yes; great black-backed gulls are drawn to wind farms and rest on foundations | 10 – 200 m | high |
| Quay, railing, bollard | gulls standing, flying up | yes | 8 – 40 m | high |
| Foundation, buoy, quay | cormorant drying its wings | yes, drawn to wind farms | 10 – 60 m | medium |
| Under water at a monopile | shoal (horse mackerel, pouting) | yes: about 37 x the density of open water near a foundation; pouting and cod all year, horse mackerel in spring and summer | 3 – 10 m | high |
| Seabed, stones | crabs, starfish | likely; kinds and depths not confirmed | 1 – 3 m | low → 0805 |
| Quiet water, wind farm | seal's head | yes: tagged harbour seals swam from turbine to turbine | 20 – 80 m | medium |
| Open sea | gannet | yes, but most tagged birds avoided wind farms: wrong between turbines | 50 m + | low |
| Open sea | porpoise | yes, but it leaves piling (10 – 20 km) and busy traffic: wrong beside a working ship | 100 m + | low |
| Field, dike | cows, sheep | yes | 25 / 15 m + | medium |
| Field, site, road | crows, jackdaws | yes | 10 – 100 m | medium |
| Field | horses, deer, a dog | yes; deer not beside a working machine | 15 – 40 m + | low – medium; the dog takes the eye off the machine |
| Coast, high up | geese in a V | yes, spring and autumn | 100 m + | medium |

### 2. How they move, and what the prototype does

| Movement | Source says | Prototype |
| --- | --- | --- |
| Gull's wing beat | herring gull 2.5 beats a second, 1.8 – 3.3 over 83 observations ([Condor 1948](https://sora.unm.edu/sites/default/files/journals/condor/v050n04/p0148-p0151.pdf)); span about 1.35 m ([PMC3730693](https://pmc.ncbi.nlm.nih.gov/articles/PMC3730693/)) | 2.5 – 3.1 a second, glides between; leans into a turn, never more than 45°; span 1.45 m |
| Flock | each bird goes by its 6 – 7 nearest neighbours, not by a distance ([PMC2234121](https://pmc.ncbi.nlm.nih.gov/articles/PMC2234121/), [PMC4436282](https://pmc.ncbi.nlm.nih.gov/articles/PMC4436282/)) | used for the shoal (7 neighbours); a turn runs through it |
| Fish | speed goes with the tail's beat, its swing stays about the same ([Bainbridge, USGS summary](https://www.umesc.usgs.gov/data_library/fisheries/fish_passage/bainbridge.html)) | the beat follows the speed: 0.65 body length a beat (**assumed**) |
| Cow walking | 43 strides a minute, 1.68 m a stride at 1.2 m/s; a hoof is on the ground 64 – 67 % of the time ([PMC8294546](https://pmc.ncbi.nlm.nih.gov/articles/PMC8294546/)) | 1.6 m a stride, 65 %, 0.96 m/s: one picture of the stride per film frame, so no hoof slides |
| Cow eating | 35 – 38 bites a minute (search result) | slower head swing, one round in 3.4 s |
| Flying up | gulls go sooner when looked at; no distance in metres found | 5 m from the person (**assumed**), the others 0.1 s per metre later |

All of these are **search result only** (the papers' own pages were refused here).

**How it is stored:** Build works out one table (frame x animal: place, turn, which picture of the movement); one object per kind
picks its row with Geometry Nodes. No keys, no Python while playing, the same film twice.

### 3. Licences

"Film" = in a sold film · "App" = in an app that may be sold, whose projects open in Blender · "Repo" = in this public repository.
Not legal advice.

| Source | Licence | How read | Film | App | Repo |
| --- | --- | --- | --- | --- | --- |
| Made by our own code | ours | – | yes | yes | yes |
| [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | no conditions | at the source | yes | yes | yes |
| [Poly Haven](https://polyhaven.com/license) | CC0 | at the source; its only animal is a rat | yes | yes | yes |
| Quaternius, [animated animals](https://quaternius.com/packs/ultimateanimatedanimals.html), [farm](https://quaternius.com/packs/farmanimal.html), [fish](https://quaternius.com/packs/animatedfish.html) | CC0 on each pack's page | at the source; low-poly, toy style | yes | yes | yes |
| Quaternius, packs marked [QAL](https://quaternius.com/license.html) | no resale or passing on of the models themselves | at the source | yes | only as part of a finished product | no |
| OpenGameArt: [raven](https://opengameart.org/content/raven-0), [goat](https://opengameart.org/content/goat), [pony](https://opengameart.org/content/pony), [farm pack](https://opengameart.org/content/lowpoly-animated-farm-animal-pack), [bestiary](https://opengameart.org/content/animal-bestiary) | CC0 on each page | at the source; models not downloaded, judged from the pages' text | yes | yes | yes |
| Sketchfab, scans of real specimens: [Pacific herring](https://sketchfab.com/3d-models/none-e36819a39e5841f5971a01e1af6bf399), [round herring](https://sketchfab.com/3d-models/none-3020f73fd53c41eb9237a40dbf0941b0), [paddle crab](https://sketchfab.com/3d-models/none-4915ee5a2d9f46af9a24d3b8da505d00), [sand sea star](https://sketchfab.com/3d-models/none-0a9e1faf6a024323991cdcd3f04ed1c6) | CC0 on each model | at the source (Sketchfab's own data service); **pictures not seen, not downloaded**; no movement, 255,000 – 568,000 faces: must be made lighter. For 0805, perhaps L4 | yes | yes | yes |
| Sketchfab, moving models: [gull](https://sketchfab.com/3d-models/none-dc42ffc81c86480e9e7f7752fa134174) (4,352 faces, made "for medium to distant shots"), [cow](https://sketchfab.com/3d-models/none-0e780cb5ab6d457198ded7d4e191a03e) (9,546), [crow](https://sketchfab.com/3d-models/none-d5a9b0df4da3493688b63ce42c8a83e2) (2,208) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): the maker must be named | the same; pictures not seen | yes, with the name in every film | yes, with the name | yes, with the name |
| Sketchfab, CC0 land animals and birds (15 words searched, the 24 most liked each) | – | the same: gull, cow, sheep, horse, deer, crow, goose gave statues, skulls and other things; porpoise nothing | – | – | – |
| [Fab Standard](https://www.fab.com/eula) | not passed on "on a standalone basis" | search result only | yes | doubtful: the project holds the model | no |
| [CGTrader](https://www.cgtrader.com/pages/terms-and-conditions) Royalty Free | only where others cannot take the model out | search result only | yes | no | no |
| TurboSquid | in software only when users cannot open or export it | search result only | yes | no | no |
| [Superhive](https://support.blendermarket.com/article/49-standard-royalty-free-license) | set per product | search result only, unclear | probably | read per product | no |

Add-ons looked at for ideas only (search results; nothing opened or copied): Fauna Master Pro, Flock Generator, Birds And Bees Geometry
Node, Crow Flock Commander, Procedural Birds Flocks. What they share: a path or an area, a number of animals, a random start.

### 4. Two levels, and where ours stop looking real

Full HD, 35 mm lens, looked at by me at real size (`tasks/0806_page/dist_*.jpg`); 4K doubles the distances.

| Animal | Triangles | Looks real from | What gives it away closer |
| --- | --- | --- | --- |
| Gull | 2,354 | 8 m | smooth as plastic at 4 m; a standing gull's legs are sticks |
| Gull, far form | 20 | 60 m | flat wings |
| Fish | 211 | 3 m | hard corners on the fins |
| Cow | 19,456 | 25 m, sooner in high grass | pointed head, front legs like rubber, lumpy back |

The clips are 640 pixels wide, which flatters: a cow at 12 m in the clip is as small as one at 36 m in Full HD. Feathers, fur and
scales were not tried.

### 5. The four clips, checked

All 960 pictures were rendered (4 clips x 120, with and without). I looked at every 5th picture of all four, at **every** picture of
the flying up on the quay (28 – 63, enlarged) and at every 3rd picture of the walking cows; the numbers below cover every picture unless said.

| Fault | Ship | Quay | Monopile | Field |
| --- | --- | --- | --- | --- |
| Animals through each other (`touch.py`: the drawn faces against each other, 120 pictures) | none | none (nearest 0.94 m) | 2 of 590 fish brush in 6 pictures; not visible | none |
| Animal in the machine, a part or a person | none: 7.3 m from the nearest part | none: 4.9 m from the walking person | none: 1.3 m from the steel | none: 6.2 m from the crane (every 6th picture) |
| Nearest to the camera | 23 m | – | 3.2 m | – |
| Sliding feet (`check.py`) | – | stand still until they fly | – | 0.0 mm; a standing hoof is up to 5.8 mm above the ground, hidden by the grass |
| Wings through the own body (`check.py`, every wing pose) | none | none | – | – |

What I still see: for a second one gull seems to sit behind the walker's helmet (it is metres behind). Two walking cows pass in front of
others, never through them. The nearest cow looks more like a horse than a cow: slim body, long pointed head.
The first version had hooves that slid 82 mm and gulls that nearly touched; both were fixed before these clips.

### 6. One button

**Add life** (Scene & Render): it reads the background (sea, quay, field, under water) and takes the animals that fit; **How much** from
a few to many; a list to untick kinds. Rules it keeps, from the prototype or to build: clear of the machine over its **whole** motion
(done: boxes over the frames), of people (done), of the camera (done for gulls) – **to build:** the cable, the crane's load with its
sling, the space in front of the picture's subject. Never in the clash check (`clash.leave_out`), the lifting plan or the part count.
Stored: kinds, amount, a start number, what is left out. The table is worked out again at Build.

### 7. Cost

Measured on the web test machine: Intel Xeon 2.30 GHz, 4 cores, **no graphics card**, nothing else running. The owner's PC was not measured.

**Render time**, 640 x 360, Cycles on the processor, 4 threads, 6 pictures, mean of two runs:

| Clip (samples) | Without | With | Ratio | Set-up more |
| --- | --- | --- | --- | --- |
| Ship, 18 gulls (10) | 3.84 s | 3.88 s | 1.01 | 4 – 5 s |
| Quay, 17 gulls (12) | 1.37 s | 1.38 s | 1.01 | 1 s |
| Field, 10 cows (10) | 1.70 s | 1.76 s | 1.03 | 5 – 6 s |
| Monopile, 590 fish (7) | 7.20 s | 7.46 s | 1.04 | 6 s |

Two runs of the same picture differ by up to 6 %, so only "a few per cent at most" is certain.

**Playing**, ms per frame change beside the PC check's Stress model (11,228 parts), best of 5 passes, two runs (`cost.py play`); drawing is
not in it:

| Case | 11,228 parts | Empty project |
| --- | --- | --- |
| nothing moves, no animals | 0.01 | 0.01 |
| **one thing moves, no animals** | **12.1 / 17.9** | 0.01 |
| + 20 near gulls | 15.6 / 15.1 | 0.3 |
| + 300 far gulls | 14.9 / 12.9 | 0.2 |
| + 3,000 far gulls | 23.5 / 20.7 | 0.3 |
| + 12 cows | 17.8 / 14.3 | 0.3 |
| + 600 fish | 18.5 / 17.2 | 0.2 |

So the animals' own work is about 0.3 ms; the rest is Blender's floor for any change among 11,000 objects. **A machine that stands still
does pay that floor (0 → ~15 ms)** once animals move beside it. 24 pictures a second leave 42 ms.

**Project size**, a film of 60 s, compressed (7.9 MB without; `cost.py run`):

| Animals | More | Made in |
| --- | --- | --- |
| 20 near gulls | 1.3 MB | 1.8 s |
| 300 far gulls | 6.0 MB | 1.0 s |
| 3,000 far gulls | 67.5 MB | 1.9 s |
| 600 fish | 12.7 MB | 1.1 s |
| 12 cows | 22.3 MB (the pictures of the walk) | 6.1 s |

The table and the shapes are derived data: L1 should leave them out of the save or keep them small, and work them out again from the start number.

**3D page (worked out, not measured):** the near gull's 89 pictures are 142,886 points: about 3.5 MB for 18 gulls over 20 s; 500 fish
about 2 MB. A bird's wings should be moved by the page itself (a few kB) before birds go there. Advice: leave animals out of the 3D page at first.

### 8. When not

Lifting plan and Client view: never. Technical film: off. A client's strict rules: many sites keep birds away on purpose – ask. Under
water beside survey work: fish could be read as something seen there. **Default: off** (as the lead thought).

### 9. Sound

Not worth a study. CC0 recordings of gulls and waves exist (OpenGameArt, BigSoundBank, Freesound per recording; search result only) and
the app already lays music under a film. A small task: a short list of sounds beside Music, each with its volume, licence read per file.

### Build tasks, in order (numbers by the lead)

| | Task | Files | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| L1 | **Life core + gulls in the air:** paths, keeping clear of machine, cable, load, camera; table and drawing; far and near form; the button, slider, list; not in the clash check | new `core/life.py`, `core/life_gull.py`, `blender/life.py`, `ops_life.py`, `ui_life.py`; `props.py`, `animation.py` (one call at Build), `core/places.py`, function list, `compat.py` family, tour, PC check + Stress line, guide | Opus · High | the picks |
| L2 | **Standing birds that react:** railings, bollards, quay edge found by rays; fly up for people, vehicles, moving parts; cormorant, crows (same body, other shape and colours) | `core/life.py`, `core/life_birds.py`, `blender/life.py` | Opus · Medium | L1 |
| L3 | **Farm, far off:** cows with a better head and front legs, sheep; stand on the maker's terrain, keep off roads and water, warn when closer than 25 m | new `core/life_farm.py`, `blender/life.py` (terrain heights `maker_terrain`) | Opus · High (shapes that must look real; pictures for his OK) | L1 |
| L4 | **Shoal** round legs, piles and cables under water | new `core/life_fish.py`, `blender/life.py` | Opus · Medium | L1 **and 0597 F** |
| L5 | Sounds beside Music | `video.py`, `ui_callouts.py`, `THIRD-PARTY-NOTICES.md` | Sonnet · Medium | – |

L2, L3 and L4 own separate `core/` files and can run side by side once L1 is merged, if L1 leaves `blender/life.py` with one entry per kind.

**What waits for 0597 F (the camera under water):** only L4. The clip used 0597's prototype (`tasks/0597/under/`). Crabs and starfish go to 0805.

### Assumptions, faults and open points

- Assumed: 5 m alarm distance, the tail's beat per body length, how fast a cow's head moves while it eats.
- Not tried: seal, sheep, crows, cormorant, geese; wind on the birds; rain; night; landing (the quay birds only leave).
- The clips have few samples: sea and grass flicker in both versions. Not a fault of the animals.
- Prototype: `tasks/0806/` (`scenes.py` renders a clip, `check.py`, `clear.py` and `touch.py` count faults, `cost.py`, `distance.py`, `make_page.py`).
- The licence search on Sketchfab: names, licences and texts read; its picture address is closed here, so how the models look is unknown.
- **Model and effort:** Opus · Medium was right for the study; the cow took the most rounds.

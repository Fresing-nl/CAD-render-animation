# 0599 – Study: people round 2 – licences re-checked for the paid app and the Fresing assets pack, PPE clothes (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 10 Dec 2026 (owner 19:25: "… 0303 with the licences re-checked for the paid app and Fresing assets
pack, plus PPE clothes") · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0599-study-people-round-2.md`, `tasks/0599/`,
`tasks/0599_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`. **No outside model, picture or file committed** (0303 kept the Human Base Meshes bundle out too):
outside files are downloaded in the session, used and left out of git.
**Replaces:** study **0303**'s pick page (23 Nov, never published). 0303's brief and report are on `main`
(`tasks/0303-study-people-low-poly-realistic.md`); its page (licence table = section 4, PPE = section 5, build tasks
A–H = section 6) and prototype `tasks/0303_proto/` are on branch `task/0303-study-people-looks` – copy what still serves
into `tasks/0599/` (say what you copied).
**Not:** Fresing's own app or pack licence, prices or money questions (those studies are private) – only what each
**outside** source's own licence allows; legal advice (say so on the page: the owner has no lawyer – free sources only,
each read at its source and dated); a real person's face or likeness; the owner's employer, clients or their sites; the
Fresing 400.
**Running beside it (10 Dec 19:3x):** **0597** vessels round 2 · **0598** vehicles round 2 · 0583d (CI files), 0585c /
0585d3 (operators, tour sets) · studies 0594 / 0595 / 0596.

## Goal

The owner wants people in two more looks (low poly and realistic) and in work clothes with PPE. 0303 found sources and
licences in November, but many source pages were only read through a search tool, and since then the money model and the
**Fresing assets pack** were decided (0343 / 0344: Fresing's own looks, environments and people as Fresing-owned files
in a pack that companies pay for, private use free; the app without the pack keeps a code look under the same id; 0362:
pack people only on the rig contract). This round checks **every source again at its source, for those uses**, and
designs the **PPE set** – so the build tasks can start without a licence surprise.

## Read first

- 0303's report (`main`) and page + prototype (branch): the low-poly mannequin (1,016 triangles), the realistic body
  from Blender Studio's Human Base Meshes (CC0, fitted to the 17-bone rig), the cost of 40 people, the licence table,
  the PPE prototype (clothes = the body pushed out, a hard hat made in code), the face that still reads as a real face.
- The rig and its users: 0155 (`core/props_detail.py`, the "face without a likeness" rule), 0157 (`core/person_rig.py`,
  `blender/person_rig.py`, `people.py`: walk paths, actions, carried items), 0156 (hands for the tool change).
- The pack: **0344**'s report (`tasks/0344-study-assets-pack-plan.md` on `main`; the owner's picks in TASKS.md row 0344):
  pack format, `OWNERSHIP.md` per set (his picks recorded), `CREDITS.txt` "only if a set ever uses other people's parts
  (CC0 sources)", the private working repository; **0362** (people in the pack = the rig contract only: 17 bones and
  parents, vertex groups, 6 shape keys, `REST_HEIGHT`); 0364 (outputs carry no full-size pack files); TASKS.md row
  **0343** (what is sold and to whom – facts only, no money questions here); `THIRD-PARTY-NOTICES.md`;
  `docs/COMPANY-USE.md`.
- 0588 (cloth and soft things): NeDO not now; folds for clothes as a later step; what a classic solver costs.
- Real size (0258), the travel check (0512) for picker assets.

## Do

1. **Every source again, at its source.** Read each licence and terms page with the session's web tools (WebFetch /
   WebSearch; the shell cannot reach most sites); a page that cannot be read is marked **"not read"** – never a licence
   from memory or from a copy elsewhere. Date every check. 0303's list (Blender Studio Human Base Meshes, MPFB /
   MakeHuman system assets and community packs, Mesh2Motion, Kenney, Quaternius, CMU motion capture, Poly Haven /
   ambientCG, Sketchfab PPE, Mixamo, MetaHuman, Reallusion, Human Generator, SMPL, Rigify) plus any new candidate you
   find (people, PPE, work clothes, hands). One table, a column per use:
   (a) code or data in the **public app and repository** (GPL-3.0-or-later);
   (b) inside the **Fresing assets pack** – files in a private working repository, made into Fresing's own pack items and
   **sold to companies** under the pack's own licence (private use free);
   (c) in the **users' outputs** – renders, videos, 3D web pages, used commercially by a company;
   (d) what it asks: credit, share-alike, no redistribution "as assets", no use in AI training, no endorsement, no
   likeness / personality-rights limits for scans of real people; and whether it can be **made Fresing's own** (CC0: yes;
   otherwise what stays theirs).
   Then a short verdict per source: **ship in the app · ship in the pack · user's own download only · no**.
2. **The route that fits the pack.** The owner picked "rebuild all Fresing assets as Fresing-owned files": which people
   parts are code in the free app (today's person, the low-poly mannequin, the PPE made in code) and which become pack
   items (the realistic bodies, dressed), how a CC0 base becomes a Fresing-owned item (the fitting, a generic face, own
   clothes – what goes in `OWNERSHIP.md` and `CREDITS.txt`), the code fallback under the same id, the rig contract
   (0362) – and the **face**: 0303's smoothed scan still reads as a real face; make it generic (a non-scan head of the
   same bundle, more smoothing, or an own head) and show it.
3. **PPE clothes** (the owner's ask) for all three looks (today, low poly, realistic): hard hat with chin strap, hi-vis
   vest with bands round and over the shoulders (an EN ISO 20471 look), coverall, offshore survival suit, life jacket,
   safety boots with toe cap and sole, gloves, safety glasses, ear defenders, a fall-arrest harness with lanyard (work at
   height on turbines and cranes) – which first. Made in code unless step 1 finds a source that may ship (0303 found no
   CC0 hard hat or vest – search again). Colours: per outfit and per company (hard-hat colour codes differ by company and
   country – a setting, not one rule). Close-up quality: 0303's coverall read as a tight suit – what fixes it cheaply
   (shells instead of a pushed-out body, folds as a normal map, 0588's later solver), size per person (MB) and render
   cost. How the PPE rides the rig (0157's walk, actions and carried items, 0156's hands).
4. **Prototype** (branch only) on today's `main` (0362's people path with the test pack): today / low poly / realistic
   in work clothes + PPE side by side at three camera distances (2, 6, 20 m), a hi-vis close-up, an offshore set (survival
   suit, life jacket, harness), a short walk clip; stills at 2560 px; re-run 0303's cost of 40 people on today's app.
5. **Build tasks** re-cut the way study 0585 says (one owner per file; a pack set = an Assets-lane task with the owner's
   pick page and `OWNERSHIP.md`, 0344's way), 0303's A–H updated: model · effort · size · lane · waits for; which shared
   files each touches (`props_detail.py`, `props_scale.py`, `person_rig.py`, `people.py`, `THIRD-PARTY-NOTICES.md`).
6. **Report + pick page** `tasks/0599_page/index.html` (one offline file + pictures; replaces 0303's page): In short
   (plain words), **the licence table first** (with source links and dates), the looks and PPE pictures, build tasks with
   ticks, **Choices for the owner** (≤ 8, ★ each – include which PPE first and the face route), a Copy bar
   `0599 pick: …`, "For the lead". "Not legal advice – each licence read at its source on <date>" on the page. **Every list
   and table as HTML**, a `<meta name="claude:search">` line, pictures that open large on a click, **checked at 390 and
   1280 px**.

Subagents (at most 3): good jobs are the licence pages (one agent, its table checked by you against the pages), the PPE
shapes with their own tests, and the renders.

## Done when

- [ ] the licence table: every source read at its source (or marked "not read"), dated, the four uses and a verdict each
- [ ] report + pick page as above; PPE on all three looks; the generic face shown; what was measured vs. expected said
      plainly (machine named)
- [ ] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

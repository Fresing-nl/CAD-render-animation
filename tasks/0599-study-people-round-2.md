# 0599 – Study: people round 2 – licences re-checked for the paid app and the Fresing assets pack, PPE clothes (findings only)

**Who:** worker · **Status:** done – findings (10 Dec 2026), waits for the owner's picks · **Branch:** the session's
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

**Chat / date:** worker session in Claude Code on the web, 10 Dec 2026, branch `claude/funny-cerf-79ndhf`. Findings
only: nothing of the app changed, no version, no claim, no GitHub test run (every push is `tasks/` only).

**What changed:**

- **Pick page `tasks/0599_page/index.html`** (+ `img/`, 3.8 MB: 22 stills that open at 2560 px, a walk clip). Order:
  In short · the licence table (61 sources, filter by verdict) · the one browser check for the owner · what the licence
  kinds mean · the route into the pack (`OWNERSHIP.md` / `CREDITS.txt` proposed) · the face · the three looks in PPE ·
  PPE items, hi-vis and offshore facts · cost and size · build tasks with ticks · 8 choices with ★ · Copy bar
  `0599 pick: …` · For the lead. Checked in Chromium at 390 and 1280 px: no sideways scroll, no broken picture, no
  console error, filter / copy line / pictures-open-large work; on a phone the licence table turns into cards.
- **`tasks/0599/`**: `licences/` (the rows the page's table is made from – `rows_A.json` bodies, rigs, closed systems;
  `rows_B.json` motion data, PPE models, textures, marketplaces, AI generators; `rows_C.json` licence kinds;
  `ppe_facts.json`, `ppe_found.json`; `lic_A/B/C.md` = the research notes with every address opened and what each
  answered), `results/` (all numbers), `make_page.py` (writes the page from them).
- **Branch only – `tasks/0599_proto/`**: `ppe.py` (the kit: measures a figure, tailors ten PPE items and six outfits on
  it, colour schemes; NumPy only), `figures.py` (the three looks as figures, five face routes), `render_ppe.py`,
  `measure_ppe.py`, `pack_path.py` (the app's own pack path), `export_head.py`. **Copied unchanged from 0303's
  prototype:** `lowpoly.py`, `realistic.py`, `render_sheet.py`, `weights_bpy.py`, `export_hbm.py`.
- **No outside file is committed.** The Human Base Meshes bundle (50.6 MB zip from download.blender.org) was downloaded
  in the session, used and left out of git, like the research downloads.

**Findings in short** (the page has them in full):

- **Licences (each opened at its source on 10 Dec 2026):** 61 sources – 33 read, 10 partly read, 18 not read (site
  refuses tools or host not allowed; no verdict, nothing from memory). 17 may ship, 17 "user's own download only", 6 no,
  21 no verdict. May ship = CC0 or MIT: MakeHuman / MPFB core and system assets, Quaternius (82 of 84 kits; 2 newer kits
  under its own stricter licence), Mesh2Motion, KayKit, Poly Haven, ambientCG, Microsoft Rocketbox (MIT). No: MB-Lab
  (AGPL), SMPL / SMPL-X, AMASS, LAFAN1, Bandai Namco (non-commercial). User's own download only: Mixamo, MetaHuman,
  Reallusion, Human Generator, everything CC-BY, Sketchfab's and Blendkit's standard licences (no asset packs).
- **The realistic bodies' base (0303's source):** the bundle's own file says CC0 on every marked asset and in its README
  text; the licence line on blender.org could **not** be read (403 to tools) and Blender Studio's default is CC-BY 4.0
  "unless notified otherwise" → verdict "ship in the pack – after the owner's browser check" (numbered steps on the
  page). Its two stylised bodies stay out (a text in the file names the Rain rig, CC-BY).
- **No PPE model that may ship** was found (none found, not "none exists"): 59 Sketchfab model pages opened – 20 CC-BY,
  2 non-commercial, 2 Free Standard, 0 CC0; Poly Haven has only a life jacket, rubber boots, garden gloves as CC0 scans
  of single objects. → PPE in code.
- **Prototype:** one kit dresses today's person, the low-poly figure and the fitted realistic body in all ten items
  (hard hat + chin strap, hi-vis vest, coverall, survival suit, life jacket, boots, gloves, glasses, ear defenders,
  harness + lanyard). Soft parts take the body's own weights, hard parts one bone, gloves keep the finger keys.
- **The face:** scan and smoothed scan are the scanned person (smoothed: 1 mm from the scan) → not for the pack. The
  bundle's non-scan head reads as nobody in particular, but half of its face points lie within 1.8 mm (male) / 3.2 mm
  (female) of the scan and its example shapes are named "Real_MALE / Real_FEMALE" → proposed as the starting shape only,
  reshaped by Fresing's own numbers, each face approved by the owner on the pack set's pick page.
- **Build tasks re-cut (0585):** P0 kit API piece → P1 site PPE · P2 workshop + offshore PPE · P3 colour schemes ·
  P4 low-poly look (0303's A + G) · P5 pack-people contract round 2 · A1 pack set "Realistic bodies" (0303's B + C,
  Assets lane, waits for the browser check) · E, F, H later.

**Tested and measured** (4-core web machine, no graphics card, Blender 5.2.3 as a Python module, Cycles on the
processor; nothing measured on the owner's PC):

- **40 people in one picture** (0303's test again: 960 × 540, 64 samples; render s · peak MB): empty stage 8.8 · 593;
  low poly 10.2 · 619; today's person 11.9 · 680; realistic plain 16.9 · 3,258; low poly + site PPE 11.5 · 643; today's
  + site PPE 11.9 · 769; realistic + site PPE 15.0 · 2,338; realistic + survival suit, harness, life jacket 15.5 · 2,371.
  Realistic + PPE against today's + PPE: 1.26 × render, 44 MB against 4.4 MB a person. (0303 on 23 Nov: 10.5 / 12.2 /
  14.2 / 20.3 s – the machine was ~15 % faster today, same order.)
- **One person** (triangles · MB in a compressed project): today's 6,216 · 0.19, with site PPE 11,292 · 0.26, vessel
  transfer 23,676 · 0.48; low poly 908 · 0.08, site 1,816 · 0.11; realistic site 29,612 · 0.63, transfer 32,704 · 0.68.
  Making one dressed person: 0.04 s low poly, 0.14 s today's, 0.5 s realistic.
- **Vest** (prototype's meshes, 1.75 m): 0.40–0.47 m² fluorescent, 0.13–0.18 m² reflective; bands 50 mm. A look only –
  the standard's text is paid and was not read; numbers from EU-OSHA, Centexbel and two makers.
- **The app's pack path (0362) on today's `main`:** test pack made as the tests make it; `check_person` passed on the
  dressed realistic figure (29,612 triangles); pack people at 1.65 and 1.85 m plus one of today's persons walked by
  Build (169 frames, 6.2 s clip, built in 0.7 s, no warnings). Gaps: the height is checked at the mesh's top (bare
  crown 34.5 mm under `REST_HEIGHT`, tolerance 35.7 mm); the id `person:<OUTFIT>` has no place for a body or PPE; only the
  mesh is copied and finger keys are checked for being there, not for moving.
- **Walk clip:** 154 frames, 960 × 540, 24 samples, 4.4 s a frame.
- **Stills:** 22 at 2560 px, 60–110 s each.
- No app test was run (no app code changed). `python3 tools/ci_precheck.py` before the push to `main`.

**Subagents:** three research agents, each given one part of the licence work and the rule "read at the source or mark
not read": **A** bodies, rigs, closed character systems (30 rows); **B** motion data, PPE and clothes models, textures,
marketplaces, AI generators (32 rows; one row left out of the page as a double of A's); **C** the licence kinds and the
PPE / hi-vis / offshore / trademark facts. No subagent wrote code, pushed or touched `TASKS.md`. The worker read seven
deciding licence lines again itself (Poly Haven, Quaternius, Mesh2Motion, ambientCG, MakeHuman, MPFB, Rocketbox): the
same words. To disclose: A asked www.blender.org twice more after the one retry agreed (403 each time, nothing read);
C tried one download with a browser-like user agent – the permission check refused it and it was not tried again.
No independent review (no app code).

**Open points / follow-up tasks:**

- **For the owner:** the browser check of the bundle's licence line (steps on the page), then the picks.
- **For the owner, optional:** the session's environment "CAD-render-animation" got 43 hosts for the research (in its
  allowed list from `www.3m.co.uk` to `aimsindustrial.com.au`, approved in the session). No later task needs them: they
  can be removed in the environment's settings.
- **Not read** (18 sources, filter "Not read" on the page): Kenney, Ready Player Me, Daz, Universal Human, CMU mocap
  (certificate error), 100STYLE, Rokoko, Truebones, ShareTextures, cgbookcase, Poly Pizza, Thingiverse / Printables,
  TurboSquid, CGTrader, Meshy, Tripo, Rodin, and blender.org's own licence page. None is needed for the route proposed.
- **Prototype faults, said on the page:** stepped edges on the vest's shoulder bands close up (painted faces – the build
  makes bands their own strips), box-shaped coverall shoulders on the realistic body, simple ripples for folds, trouser
  legs stop short of bare feet, the non-scan face's eyes are closed and the code-made face has no eye sockets, the
  realistic hands' finger keys are flat (they do not grip – 0303's task C, now in A1), the lanyard's hook is not
  clipped to anything.
- **Not tried:** MakeHuman / MPFB's base as the realistic body (licence read and clear; choice 2 names it as the
  fallback), cost close up and on a graphics card, the web 3D export of dressed people.
- 0303's branch `task/0303-study-people-looks` is replaced by this study; the owner can delete it on github.com.

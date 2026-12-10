# Licence research, group A (bodies, characters, rigs) - study 0599

Read on 10 Dec 2026, in two rounds (round 2 after the owner allowed more hosts: blocks 1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 14, 16a, 17d and the short list changed). Reading and reporting only; nothing downloaded except licence / README / web page text.
**Not legal advice** - only what each source's own text says. "The text does not say" = the text read is silent.

## How it was read, and the big limit

- This session's network is **Limited**. **Round 1** (10 Dec 2026): only GitHub, `download.blender.org`,
  `docs.blender.org`, `www.fab.com`, `superhivemarket.com`, `creativecommons.org` and a few others answered.
  **Round 2** (10 Dec 2026, after the owner allowed more hosts): also `kenney.nl`, `quaternius.com`, `mesh2motion.org`,
  `static.makehumancommunity.org`, `helpx.adobe.com`, `www.adobe.com`, `www.metahuman.com`, `www.reallusion.com`,
  `www.humgen3d.com`, `smpl.is.tue.mpg.de`, `studio.blender.org`. The blocks below say per page what was read.
- A page is **READ** only when it was fetched from the source's own host or the source's own GitHub repository
  (raw file = verbatim text). Everything else is **NOT READ**, with at most a search snippet, labelled
  "snippet only - not read". **A snippet is not a licence reading - do not base a decision on it.**
- Round 2 pages were read with plain `curl` and turned into text (WebFetch did not resolve the new hosts). Quotes were
  checked word for word against the saved page text. A page that is built by JavaScript shows only what is in its HTML.
- **Still NOT READ after round 2:**
  - not allowed (left alone, no copies looked for): itch.io pages (Quaternius, KayKit), `www.mixamo.com`,
    `meshcapade.com`, `readyplayer.me`, `www.daz3d.com`, `smpl-x.is.tue.mpg.de`, `sites.google.com` / Gumroad
    (Universal Human), `projects.blender.org`;
  - **403 to tools** (the site's own refusal): `www.blender.org` (demo-files page and licence page), `www.unrealengine.com`
    (the Unreal Engine EULA), **`kenney.nl`** (every address tried);
  - **`www.humgen3d.com`** only answers with a redirect (308) to `humgen3d.com`, which is not allowed.
  These need a person with a browser (or, for humgen3d.com, one more allowed host).
- For the record: `www.blender.org` was asked twice in round 2 instead of the one retry agreed (the demo-files page,
  and by mistake one guessed news address) - both 403, nothing read, no workaround used. `www.unrealengine.com`: one
  retry, 403.

Legend for the four uses: (a) code/data in the public GPL-3.0-or-later app · (b) reworked into Fresing's assets pack,
sold under the pack's own non-open licence · (c) users' commercial renders, videos, 3D web pages (.glb with the mesh).

---

## 1. Blender Studio - Human Base Meshes (asset bundle)

- `Source:` Blender Studio / Blender Foundation, "Human Base Meshes" bundle
- `Pages:`
  - https://www.blender.org/download/demo-files/ - **NOT READ - HTTP 403** (the site refuses tools; round 1 twice, round 2 once more). This is the page that carries the bundle's own licence line.
  - https://download.blender.org/demo/asset-bundles/human-base-meshes/ - READ 10 Dec 2026 (file listing: v1.0.0 … v1.4.1, newest 20 Jan 2026, 50.6 MB)
  - the zip's file list (read by range request, no model data): one `.blend`, thumbnails, `blender_assets.cats.txt` - **no licence or readme file beside the .blend**
  - https://studio.blender.org/terms-and-conditions/ - READ 10 Dec 2026
  - https://studio.blender.org/remixing/ - READ 10 Dec 2026
  - https://studio.blender.org/training/stylized-character-workflow/base-meshes/ - READ 10 Dec 2026 (Julien Kaspar's base meshes, the forerunner of the bundle)
  - https://studio.blender.org/training/realistic-human-research/use-of-base-meshes/ - READ 10 Dec 2026 (the realistic male base mesh of "Project Heist")
  - https://studio.blender.org/characters/rain/v4/ and /characters/snow/v4/ - READ 10 Dec 2026
  - a page for the bundle itself on studio.blender.org - **not found** (six guessed addresses 404; the site's search page shows results only with JavaScript); https://projects.blender.org/studio/asset-bundles - NOT READ - host not allowed
- `Licence:` **for the bundle: still not read at its own page.** What Blender Studio's own pages say round it:
  - site default: **CC-BY 4.0** "unless notified otherwise";
  - Kaspar's stylised base meshes, made "in preparation for the Blender Asset bundle": **"License CC-0"**;
  - the realistic male base mesh from Project Heist: **CC-BY**;
  - the Rain and Snow rigs: **CC-BY**, each with a credit line that must be included.
  Snippet only - not read: the demo-files page lists the bundle as CC0.
- `Quotes:`
  - "Unless notified otherwise, all digital content (webpages, video, artwork, 3D data) is available under the Creative Commons Attribution 4.0." (https://studio.blender.org/terms-and-conditions/)
  - "License CC-0" … "These are full base meshes I created in preparation for the Blender Asset bundle. Until its release they are freely available over here to download." (https://studio.blender.org/training/stylized-character-workflow/base-meshes/)
  - "From the Project Heist production we already created a complete male base mesh. You are free to use this for your own projects. You can find it under the CC-By licence here:" (https://studio.blender.org/training/realistic-human-research/use-of-base-meshes/)
  - "The rig is free to use, provided that the you respect the CC-BY license and include the credit: Rain Rig (CC) Blender Foundation | studio.blender.org" (https://studio.blender.org/characters/rain/v4/; Snow's page says the same with "Snow Rig")
- **The question "are the stylised bodies based on Rain / Snow CC0 too?"**: no page read answers it. Kaspar's page does not say his base meshes are based on Rain or Snow, and no page read lists the bundle's items. What the pages do show: Rain and Snow themselves are CC-BY with a credit line; the same studio published an earlier realistic male body as CC-BY and wrote that it would later share it "on blender.org more publicly"; and each asset "is presented with a text snippet specifying the license" (remixing page). So a body in the bundle can have a CC-BY ancestor on the same site. The Blender Foundation holds the copyright of all of them (remixing page: "copyright © Blender Foundation") and so could release a later version as CC0 - but **that it did so for the Rain / Snow-based bodies is stated on no page read**. (The coordinator reports that the .blend's own README says all assets are CC0 and that a stray text block in the file speaks of the Rain rig as CC-BY 4.0 - that is the coordinator's reading of the file, not a page read here.) For doubts the remixing page names an address: "If you have any doubt about content licensing, reach out to cloudsupport@blender.org."
- `(a) public GPL app:` the bundle's own statement was not read - if CC0: yes. Kaspar's stylised base meshes from the Studio page (CC-0 at the page read): yes
- `(b) assets pack, sold:` not read for the bundle - if CC0: yes; any item that turns out CC-BY: yes with the credit line
- `(c) users' commercial outputs:` not read for the bundle - if CC0: yes; CC-BY: yes with credit
- `(d) asks:` bundle: not read (CC0 would ask nothing). Rain / Snow rigs: credit yes (fixed wording) · share-alike no · others not mentioned. Trademarks and logos "all rights reserved" (terms page).
- `Can be made Fresing's own:` if CC0: yes; a CC-BY ancestor keeps its credit
- `Scan of real people or AI-made:` not stated on anything read (the pages describe sculpting by hand)
- `Changed since Nov 2026 or surprising:` newest bundle v1.4.1 is dated 20 Jan 2026; the zip has no licence file beside the .blend. Surprising: Blender Studio's own pages show **three** licences for body meshes that plausibly fed the bundle (CC-0, CC-BY, CC-BY with credit line).
- `Suggested verdict:` ship in the app / ship in the pack **for the plain realistic and stylised bodies once a person has saved the demo-files page (CC0 line) from a browser**; for the bodies "based on Rain / Snow": **hold until Blender Studio confirms in writing** (cloudsupport@blender.org) - or leave those two out; they are stylised film figures and not needed for a worker.

## 2. MPFB 2 / MakeHuman (code, system assets, asset packs, community assets)

- `Source:` MakeHuman Community - MPFB2, MakeHuman, asset packs
- `Pages:`
  - https://raw.githubusercontent.com/makehumancommunity/mpfb2/master/LICENSE.md - READ 10 Dec 2026 (+ LICENSE.CODE.md = GPL v3 text, LICENSE.ASSETS.md = CC0 1.0 legal code)
  - https://raw.githubusercontent.com/makehumancommunity/makehuman/master/LICENSE.md - READ 10 Dec 2026
  - https://static.makehumancommunity.org/about/license.html - **READ 10 Dec 2026 (round 2, rendered page)**; also rendered: /makehuman/faq/can_i_sell_models_created_with_makehuman.html, /mpfb/faq/can_i_sell_models.html, /mpfb/faq/use_in_closed_source.html, /mpfb/faq/build_other_chargen.html, /mpfb/faq/ai_stance.html, /mpfb/faq/ai_use_legally.html, /assets/assetpacks/faq.html, /assets/assetpacks/makehuman_system_assets.html (94 rows, every one "CC0") - **they say the same as the site source**, which was READ 10 Dec 2026 (round 1) in https://github.com/makehumancommunity/makehuman-static-website (`content/about/license.md`, `content/Assets/AssetPacks/_index.md`, `faq.md`, every pack page, `content/MPFB/FAQ/*.md`, `content/MakeHuman/FAQ/*.md`, `content/news/2026-10-21…`, `2026-11-08…`)
  - http://www.makehumancommunity.org (the user-contributed asset repository) - NOT READ - host not allowed, and the site says it is shut down (below)
- `Licence:` MPFB code **GPLv3** ("either version 3 … or (at your option) any later version"); MakeHuman code **AGPL** v3 or later; bundled / core / system assets **CC0 1.0 Universal**; third-party (community) assets **per asset: CC0 or CC-BY**.
- `Quotes:`
  - "These assets have been released under CC0 1.0 Universal. In summary this means that to the fullest extent possible, it is the intention of the MakeHuman team that anyone can do whatever they want with it." (mpfb2 LICENSE.md)
  - "To make it clear, the MakeHuman team makes no claim whatsoever over output such as: Exports to files (FBX, OBJ, DAE, MHX2...) … Renderings … Saved model files" (mpfb2 LICENSE.md, section D)
  - "All core assets are shared under Creative Commons, CC0. The effective consequence of this is that you are free to do as you see fit with the asset or derivates of the assets." (https://static.makehumancommunity.org/about/license.html)
  - "It is perfectly fine to take the base mesh, the targets and the system assets pack and use these to create a full character generator or whatever similar functionality you want." (https://static.makehumancommunity.org/mpfb/faq/build_other_chargen.html)
- **Asset packs** (site source, `Assets/AssetPacks/_index.md`): listed in groups by licence. CC0: MakeHuman system assets (267 MB, every row "makehuman_system … CC0"), system poses, system clothes / hair / eye materials 01-02, targets Arms / Cheek / Ears / Hands / Nose 01, Poses 01-05, Skins 01-03, and mesh packs Bodyparts 01/04/05, Dress 01, Equipment 01, Eyebrows 01, Eyelashes 01, Glasses 01, Gloves 01, Hair 01, Hats 01-02, Jewelry 01, Masks 01, Pants 01, Shirts 01, Shoes 01, Skirts 01, Suits 01/02/05, Underwear 01/04; "functional" packs (hair editor, visemes, face units) CC0. **CC-BY**: System eye materials 03, Animal 02-04, Bodyparts 02/03/06, Dress 02-03, Equipment 02-03, Glasses 02, Hats 03-04, Hair 02-03, Jewelry 02, Masks 02, Pants 02-03, Shirts 02-03, Shoes 02-03, Skirts 02, Suits 03-04, Underwear 02-03. Each pack page has a table with a licence per asset. The FAQ's CC-BY link is CC-BY **2.5 Sweden**; no CC-BY version is given per asset.
- **Work clothes / PPE in the packs** (searched every pack page for helmet, hard hat, vest, boot, coverall, overall, safety, worker, construction, hi-vis, glove, goggle, mask): `male_worksuit01` (system assets, **CC0**); `elvs_male_coveralls_1` (Suits 03, Elvaerwyn, **CC-BY**); `mindfront_tactical_vest_male/female` (Equipment 03, CC-BY); `toigo_gloves_short/medium/long` (Gloves 01, CC0); `elvs_covid_goggles1`, `punkduck_goggles` (CC-BY); `gredal_gas_mask`, `elvs_covid_mask` (CC-BY); `toigo_ankle_boots_male/female` (Shoes 01, CC0); `punkduck_winter_boots`, `maciekg_leather_boots` (Shoes 03, CC-BY). Helmets are military / sport / fantasy only (`mrgreaterthan_m1_helmet` CC0, `mindfront_helmet_kz45` CC-BY, bicycle, riding, motorcycle). **No hard hat, no hi-vis vest, no safety boots in any pack.** The full repository ("a few thousand assets") could not be looked through.
- `(a) public GPL app:` yes - MPFB code is GPLv3-or-later (fits GPL-3.0-or-later); CC0 assets carry no condition. MakeHuman's own application code is AGPL: not for the app.
- `(b) assets pack, sold:` yes for core / system assets and CC0 packs (CC0, "for any purpose whatsoever, including … commercial"); CC-BY community assets: yes with conditions (credit the author; the CC-BY version per asset is not stated on the pages read)
- `(c) users' commercial outputs:` yes - the licence names exports, renderings and saved model files as "your data"; the FAQ says exported models may go in closed-source games and may be sold
- `(d) asks:` credit no (CC0) / yes (CC-BY assets) · share-alike no · no-redistribution-as-assets no (FAQ: building your own character generator from the base mesh, targets and system pack is "perfectly fine") · AI-training clause not mentioned (FAQ: use in AI toolchains is legal under the GPL) · endorsement not mentioned · likeness not mentioned (CC0 legal code: "Affirmer disclaims responsibility for clearing rights of other persons that may apply to the Work")
- `Can be made Fresing's own:` yes for CC0 items; partly for CC-BY items (the credit stays)
- `Scan of real people or AI-made:` AI: no for system assets, base mesh, targets (stated: "None of the system assets … have been generated with AI, nor has the base mesh or targets", /mpfb/faq/ai_stance.html); community assets "to our knowledge" not AI ("a guess"). Scan: not stated.
- `Changed since Nov 2026 or surprising:` **21 Oct 2026**: forum and asset repository taken offline ("global security panic about PHP"). **8 Nov 2026**: "The forums have been shut down permanently"; "We're working on a replacement for the asset repository, but there's no immediate solution available"; asset files still reachable through a JSON list, not browsable. Asset packs and GitHub unaffected. The per-asset licence pages of the old repository cannot be shown to anyone right now - for community assets the **pack page tables** are the remaining statement. Asset pack releases continued in 2026 (last 24 Oct 2026). **26 Nov 2026** (rendered home page, newer than the site source read in round 1): "Banning AI bots by IP" - bots "were downloading the asset packs on repeat"; whole IP ranges are blocked, so an automated download of the packs (CI!) can be refused - fetch the packs once and keep them. Third-party assets: "it is your responsibility to fulfill the obligations of that license" (/mpfb/faq/can_i_sell_models.html).
- `Suggested verdict:` **ship in the app** (MPFB code as GPL, CC0 base mesh / targets / system assets) and **ship in the pack** (CC0 items); CC-BY community items: pack only with a credits list, or user's own download

## 3. Mesh2Motion

- `Source:` Mesh2Motion (Scott Petrovic)
- `Pages:`
  - https://github.com/scottpetrovic/mesh2motion-app - READ 10 Dec 2026 (WebFetch); README.md, LICENSE-MIT.MD, LICENSE-CC0.MD, CONTRIBUTOR.md raw - READ 10 Dec 2026
  - https://raw.githubusercontent.com/Mesh2Motion/mesh2motion-assets/main/README.md and LICENSE (CC0 1.0 legal code) - READ 10 Dec 2026
  - https://mesh2motion.org/ - READ 10 Dec 2026 (round 2; one page, no separate credits page linked)
- `Licence:` code **MIT** (Copyright (c) 2025 Scott Petrovic); "All 3d models, blend files, rigs, animations" **CC0 1.0 Universal**
- `Quotes:`
  - "The code and platform are all licensed under the very permissive MIT license. The art assets (3d models, rigs, animations) are all licensed under CC0." (app README)
  - "Free for personal or commercial use. Licensed under CC0." (https://mesh2motion.org/ - written twice, under "Modify & Import Animations" and under "Export Bundled Animation File")
  - "Featuring many human animations from Quaternius" / "Some human animations from Quaternius" (https://mesh2motion.org/, linked to quaternius.com)
  - "The 3d models are hand-crafted, the animations are hand-keyed, and the rigs are all created by me manually." (https://mesh2motion.org/, "AI Transparency")
- Where the animations came from: the site says "Over 170 animations", **many of the human ones from Quaternius**; no list per animation. The two site sentences do not fit together exactly ("created by me manually" and "many human animations from Quaternius"). The Quaternius packs they can come from - Universal Animation Library 1 and 2 - are CC0 on Quaternius's own pages (block 5), so the chain reads CC0 to CC0. The demo model on the page is credited to Kenney ("download one like this one from Kenney.nl"). The repositories' READMEs name no sources.
- `(a) public GPL app:` yes - MIT code is GPL-compatible (keep the copyright + permission notice); CC0 assets no condition
- `(b) assets pack, sold:` yes (CC0)
- `(c) users' commercial outputs:` yes (CC0)
- `(d) asks:` credit no · share-alike no · no-redistribution no · AI clause not mentioned (site: no AI in the tool, nothing trains on uploads) · endorsement not mentioned · likeness not mentioned
- `Can be made Fresing's own:` yes (CC0 assets); MIT code keeps its notice
- `Scan of real people or AI-made:` no AI (stated: hand-crafted, hand-keyed); scans not mentioned
- `Changed since Nov 2026 or surprising:` page footer "Scott Petrovic (2026)"; nothing dated. Open point stays: which animation came from whom is not listed - when an animation is taken, take it from Quaternius's own CC0 download where it exists there.
- `Suggested verdict:` ship in the app · ship in the pack

## 4. Kenney

- `Source:` Kenney (kenney.nl)
- `Pages:`
  - https://kenney.nl/support - **NOT READ - HTTP 403 from the site itself** ("Forbidden - You don't have permission to access this resource"), plain curl, twice; WebFetch does not resolve the host
  - https://kenney.nl/assets/mini-characters and https://kenney.nl/ - NOT READ - HTTP 403 as well (round 2)
  - https://raw.githubusercontent.com/KenneyNL/Starter-Kit-3D-Platformer/main/README.md + LICENSE.md - READ 10 Dec 2026 (Kenney's own repository; speaks only for that kit)
- `Licence:` for the kit read: code MIT (Copyright (c) 2026 Kenney), included assets CC0. For the asset packs on kenney.nl: not read. Snippet only - not read: support page says all game assets on the asset pages are public domain (CC0), credit optional, "Do not use our logo".
- `Quotes:`
  - "Assets included in this package (2D sprites, 3D models and sound effects) are [CC0 licensed](https://creativecommons.org/publicdomain/zero/1.0/)" (Starter-Kit README)
- `(a) public GPL app:` not read for the packs - if CC0: yes
- `(b) assets pack, sold:` not read - if CC0: yes
- `(c) users' commercial outputs:` not read - if CC0: yes
- `(d) asks:` not read (snippet: credit optional; do not use Kenney's logo = a trademark point CC0 leaves untouched)
- `Can be made Fresing's own:` if CC0: yes
- `Scan of real people or AI-made:` not stated
- `Changed since Nov 2026 or surprising:` the host is allowed now, but the site refuses tools - a person with a browser has to read it
- `Suggested verdict:` ship in the app / pack **after a person reads kenney.nl/support and the pack's own License.txt** (stylised low-poly figures, though)

## 5. Quaternius

- `Source:` Quaternius (quaternius.com, itch.io, Patreon)
- `Pages:`
  - https://quaternius.com/license.html - READ 10 Dec 2026 ("Quaternius Asset License (QAL) v1.0", "Last updated: 8/28/2026")
  - https://quaternius.com/faq.html - READ 10 Dec 2026
  - https://quaternius.com/packs/universalbasecharacters.html, …/universalanimationlibrary.html, …/universalanimationlibrary2.html - READ 10 Dec 2026
  - **all 84 pack pages linked from https://quaternius.com/** - READ 10 Dec 2026 (the "License" line of each)
  - https://quaternius.itch.io/…, Patreon - NOT READ - hosts not allowed
- `Licence:` **per kit: CC0, or the Quaternius Asset License (QAL) v1.0.** On the 84 pack pages: **82 say "License CC0", 2 say "License QAL"** - `bestiarydungeonmonsterskit` and `charactersfantasyraces`. **Universal Base Characters, Universal Animation Library and Universal Animation Library 2: CC0.** Other CC0 character packs: animatedman / men / woman / women, backgroundposedhumans, ultimatemodularcharacters, ultimatemodularwomen, ultimatedanimatedcharacter, rpgcharacters, modularcharacteroutfitsfantasy, zombieapocalypsekit.
- `Quotes:`
  - "each kit uses either CC0 or the QAL License. The only difference is that QAL does not allow direct reselling." (https://quaternius.com/faq.html)
  - "Each kit's license is listed in the details panel on the right of its page, and it's also included as a .txt file in the download." (https://quaternius.com/faq.html)
  - "Free to use in personal, educational and commercial projects. (CC0 License)" (https://quaternius.com/packs/universalbasecharacters.html; the same line on both animation library pages)
  - "You just can't resell or redistribute the assets themselves as assets." … "This restriction applies regardless of how much the Assets have been modified." (https://quaternius.com/license.html, summary and section 3a)
- **The QAL v1.0 in full, as far as it decides the uses** (https://quaternius.com/license.html): grant (section 2) - use, copy and modify the assets, put them in a "Product" ("any game, application, film, video, artwork, render, or other work created using or incorporating the Assets") and "Publish, distribute, sell, sublicense, and otherwise commercially exploit that Product, without owing us any fee, royalty, or credit"; "No attribution is required." Not allowed (section 3a): to "extract, repackage, sublicense, sell, or otherwise redistribute the Assets (in original or modified form) as a standalone asset, asset pack, stock file, template, or similar product, whether for free or for payment, and whether alone or bundled with other assets" - "It does not restrict distributing a completed Product that merely incorporates the Assets". Section 3b: no false claim of authorship, no claim that Quaternius "is affiliated with, endorses, or collaborated on your Product". Section 4: "We retain all intellectual property rights in the Assets." Section 5: perpetual; ends on a material breach of section 3 not cured in 30 days. Section 7: new versions apply to "future Asset releases", "Changes will not apply retroactively to Assets you've already obtained under an earlier version". **No AI-training clause.** The FAQ's "the only difference is … direct reselling" is narrower than the licence text, which also bars giving the assets away free.
- `(a) public GPL app:` **CC0 kits: yes.** QAL kits: no - a public repository hands out the files themselves, and the QAL is not a free-software licence
- `(b) assets pack, sold:` **CC0 kits: yes.** QAL kits: no - an "asset pack", "in original or modified form", "regardless of how much the Assets have been modified"
- `(c) users' commercial outputs:` CC0 kits: yes. QAL kits: renders and video yes (a "render" is a Product); a web page with the .glb: the text allows "distributing a completed Product that merely incorporates the Assets" and does not speak about a mesh that visitors can save from a page - the text does not say
- `(d) asks:` credit no (both; "credit is always appreciated") · share-alike no · no redistribution as assets: **CC0 no, QAL yes** · AI-training clause not mentioned · endorsement: QAL yes (no false affiliation claim), CC0 not mentioned · likeness not mentioned
- `Can be made Fresing's own:` CC0 kits: yes. QAL kits: no (Quaternius keeps all rights; a modified copy stays under the QAL)
- `Scan of real people or AI-made:` no AI - "none of the assets have any AI usage at all, this is all handmade by a human using Blender." (FAQ); scans not mentioned
- `Changed since Nov 2026 or surprising:` the QAL is new: **"Last updated: 8/28/2026"**, version 1.0, and it says it is for "future Asset releases" and not retroactive. Today only two kits carry it (neither is a human body or an animation library). Expect new kits to come under the QAL: **the licence .txt inside the exact download decides, and should be kept with the date**. Each kit has a free version and a paid "Source" version (adds the .blend files); nothing read gives the Source version another licence. itch.io / Patreon wording was not read.
- `Suggested verdict:` **Universal Base Characters and both Universal Animation Libraries: ship in the app · ship in the pack** (CC0 at the source; keep the download's licence .txt). The two QAL kits: user's own download only. Any future kit: check its page first.

## 6. KayKit (Kay Lousberg)

- `Source:` KayKit character packs
- `Pages:`
  - https://raw.githubusercontent.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/main/LICENSE.txt + README.md - READ 10 Dec 2026
  - https://raw.githubusercontent.com/KayKit-Game-Assets/KayKit-Character-Pack-Skeletons-1.0/main/LICENSE.txt - READ 10 Dec 2026
  - https://github.com/KayKit-Game-Assets - READ 10 Dec 2026 (10 repositories, 6 shown)
  - kaylousberg.com, kaylousberg.itch.io, Patreon - NOT READ - hosts not allowed
- `Licence:` **Creative Commons Zero, CC0** (as the pack's LICENSE.txt states it), for the free packs on GitHub. The paid EXTRA / SOURCE tiers on itch.io were not read.
- `Quotes:`
  - "License: (Creative Commons Zero, CC0) … This content is free to use in personal, educational and commercial projects." (Adventurers LICENSE.txt)
  - "Support me by using a brand resource provided in this pack or by crediting Kay Lousberg, www.kaylousberg.com (this is not mandatory)" (same)
- `(a) public GPL app:` yes (CC0)
- `(b) assets pack, sold:` yes (CC0)
- `(c) users' commercial outputs:` yes (CC0)
- `(d) asks:` credit no ("not mandatory") · share-alike no · no-redistribution no · AI not mentioned · endorsement not mentioned · likeness not mentioned
- `Can be made Fresing's own:` yes
- `Scan of real people or AI-made:` not stated (stylised low-poly, hand-made look)
- `Changed since Nov 2026 or surprising:` nothing. Licence of the EXTRA / SOURCE paid tiers unread.
- `Suggested verdict:` ship in the app · ship in the pack (free GitHub packs only; cartoon figures - of little use for a realistic worker)

## 7. Microsoft Rocketbox Avatar Library

- `Source:` Microsoft Rocketbox
- `Pages:`
  - https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/LICENSE.md - READ 10 Dec 2026
  - https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/README.md - READ 10 Dec 2026
  - https://github.com/microsoft/Microsoft-Rocketbox/tree/master/Assets/Avatars/Professions - READ 10 Dec 2026 (folder names only)
  - the Microsoft Research blog post linked in the README - NOT READ - host not allowed
- `Licence:` **MIT License**, "Copyright (c) 2020 Microsoft". No extra terms in LICENSE.md or the README.
- `Quotes:`
  - "## November 2020 License Update - The library of avatars is now released under MIT License." (README)
  - "…to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software…" (LICENSE.md)
  - "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software." (LICENSE.md)
  - "The Microsoft Rocketbox Avatar library consists of 115 characters and avatars fully rigged and with high definition" (README)
- Worker characters: folder `Professions` has **Construction_Female_01, Construction_Male_01 … 08** (9), **Fire_Female_01-03, Fire_Male_01-07** (10), Gardener_Male_01, Wood_Male_01, Delivery_Male_01, Medical (8), Police, Security, Military, Pilot, Business, Chef, Sports. What they wear (hard hat, vest) was **not looked at** - names only. Also 417 animations (4/2022) and face blendshapes.
- `(a) public GPL app:` yes with conditions - MIT is GPL-compatible; the copyright + permission notice goes with the files
- `(b) assets pack, sold:` yes with conditions - "sublicense, and/or sell" is granted; the MIT notice must stay with "all copies or substantial portions", also of a reworked body (the README's link title still says "available for research and academic use" - that is the older state, replaced by the licence update)
- `(c) users' commercial outputs:` renders / video: the text does not say (MIT speaks of copies of "the Software"). A .glb holding the mesh is a copy of a substantial portion: yes with conditions (the notice must go with it)
- `(d) asks:` credit yes (the MIT notice; a paper citation only "if you are using this library for research you should consider") · share-alike no · no-redistribution no · AI clause not mentioned · endorsement not mentioned · likeness not mentioned
- `Can be made Fresing's own:` partly - free to change, sublicense and sell, but Microsoft's copyright notice stays on what is derived from it
- `Scan of real people or AI-made:` not stated in the README ("developed over the course of 10 years", by the Rocketbox studio); older than today's AI generators
- `Changed since Nov 2026 or surprising:` no change seen (last README entry 6/2022). Surprising: it is the only source read with **ready construction and firefighter characters** under a permissive licence. Look of 2000s-2010s game characters; faces are of made-up people as far as the text goes - likeness is not addressed at all.
- `Suggested verdict:` **ship in the pack** (with the MIT notice in the pack's credits) or ship in the app; decide on looks

## 8a. CharMorph

- `Source:` CharMorph (Upliner / Michael Vigovsky) and its character database CharMorph-db
- `Pages:`
  - https://raw.githubusercontent.com/Upliner/CharMorph/master/license.txt + README.md - READ 10 Dec 2026
  - https://github.com/Upliner/CharMorph-db (root, `characters/`) - READ 10 Dec 2026; `characters/<name>/config.yaml` for antonia, mb_female, mb_male, reom - READ 10 Dec 2026 (no licence file in the db repository)
- `Licence:` code **GNU GPL 3** (or later); database: "Each character has its own license": **MB-Lab female / male - AGPL3**; **Antonia Polygon - CC-BY 3.0** (Olaf Delgado-Friedrichs and others); **Reom - CC-BY** (no version given; ComplexAce mesh, Hope morphs / textures)
- `Quotes:`
  - "Each character has its own license stated in select list." (license.txt)
  - "As derived product of the AGPL'd database, the models must be distribuited under AGPL 3, with the same copyright of the database." (license.txt)
  - "Please use CC-BY models if you want to avoid it." (license.txt)
  - "the author of the 2D rendering can use any license for the two-dimensional image/video created by him and of course he can use his two-dimensional image/video for commercial projects." (license.txt)
- `(a) public GPL app:` code yes (GPL 3 or later). MB-Lab characters: yes with conditions - they stay AGPL 3 (not GPL); CC-BY characters: yes with credit
- `(b) assets pack, sold:` MB-Lab characters: **no** (derived models "must be distributed under AGPL 3" - a non-open pack licence cannot be that). Antonia / Reom: yes with conditions (credit; CC-BY lets you sell, but the pack's item stays "based on … by …")
- `(c) users' commercial outputs:` 2D renders / video: yes (stated, except a "reverse-engineering scene" such as a flat render of the textures). A .glb with an MB-Lab mesh: only under AGPL 3 - in practice no for a company. With a CC-BY character: yes with credit
- `(d) asks:` credit yes (CC-BY characters; AGPL copyright notice) · share-alike yes for MB-Lab characters (AGPL), no for CC-BY · no-redistribution no · AI not mentioned · endorsement: CC-BY's own no-endorsement rule (licence text not re-read here) · likeness not mentioned
- `Can be made Fresing's own:` MB-Lab characters no; CC-BY characters partly (credit stays)
- `Scan of real people or AI-made:` not stated
- `Changed since Nov 2026 or surprising:` license.txt is "Copyright (C) 2020-2021"; MB-Lab's README says "development has moved onto Charmorph". The CharMorph-db repository has **no licence file of its own** - the licence of a character is one line in its `config.yaml`.
- `Suggested verdict:` MB-Lab characters **no**; Antonia / Reom: user's own download (or pack with credit - but CC-BY 3.0 with several authors is clumsy to credit)

## 8b. MB-Lab

- `Source:` MB-Lab (animate1978; fork of ManuelBastioniLAB)
- `Pages:` https://raw.githubusercontent.com/animate1978/MB-Lab/master/license.txt + README.md - READ 10 Dec 2026; https://github.com/animate1978/MB-Lab - READ 10 Dec 2026
- `Licence:` code **GNU GPL 3** (or later); **all data** (meshes, .blend, images, json) **GNU AGPL 3** (or later), Copyright (C) 2015-2018 Manuel Bastioni
- `Quotes:`
  - "All data files released in the ManuelbastioniLAB package, including all the meshes and data contained in .blend files … all the images and all the json files are released under GNU Affero General Public License 3." (license.txt)
  - "The default license for models generated by the software is AGPL 3 … the models must be distribuited under AGPL 3, with the same copyright of the database." (license.txt)
  - "Rendered two-dimensional images or two-dimensional videos of a scene that includes 3D models generated with ManuelbastioniLAB are not considered a derived product of the licensed 3D database and 3D base models." (license.txt)
- `(a) public GPL app:` code yes; data yes with conditions (stays AGPL 3)
- `(b) assets pack, sold:` no (AGPL carries over to every derived model)
- `(c) users' commercial outputs:` 2D renders / video yes (stated); a .glb with the mesh only under AGPL 3
- `(d) asks:` credit yes (copyright notice) · share-alike yes (AGPL) · no-redistribution no · AI not mentioned · endorsement not mentioned · likeness not mentioned
- `Can be made Fresing's own:` no
- `Scan of real people or AI-made:` not stated
- `Changed since Nov 2026 or surprising:` README: "MB-Lab 1.8.1 - Final version of MB-Lab as development has moved onto Charmorph". No CC-BY characters in MB-Lab itself.
- `Suggested verdict:` **no** (renders by a user who installs it himself are fine by its text)

## 9. Mixamo (Adobe)

- `Source:` Adobe Mixamo
- `Pages:`
  - https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html - READ 10 Dec 2026 ("Last updated on Sep 14, 2021")
  - https://www.adobe.com/content/dam/cc/en/legal/servicetou/Mixamo-Addl-Terms-en_US-20210623.pdf - READ 10 Dec 2026 ("Mixamo Additional Terms - Effective as of June 23, 2021. Replaces all prior versions.")
  - https://www.adobe.com/legal/terms.html (Adobe General Terms of Use; its text sits in https://www.adobe.com/cc-shared/fragments/legal/terms-existing) - READ 10 Dec 2026 ("Published October 3, 2025. Effective as of October 3, 2025.")
  - https://www.mixamo.com - NOT READ - host not allowed; community.adobe.com - not the terms, not used
- `Licence:` no named licence: the Adobe General Terms of Use plus the Mixamo Additional Terms (one clause: no AI / ML). The FAQ describes the use as "royalty free".
- `Quotes:`
  - "You can use both characters and animations royalty free for personal, commercial, and non-profit projects including: Incorporate characters into illustrations and graphic art. 3D print characters. Create films. Create video games." (https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html)
  - "You will not … use the Services or Software (or any content, data, output, or other information received or derived from the Services or Software) to directly or indirectly create, train, test, or otherwise improve any machine learning algorithms or artificial intelligence systems" (Mixamo Additional Terms, clause 1; "…" = "and will not instruct or allow third parties to,")
  - "You may reproduce and distribute Content Files only in connection with your End Use, however, under no circumstances can you distribute the Content Files on a stand-alone basis, outside of the End Use." (Adobe General Terms, section 3.6)
  - "'Content Files' means Adobe assets provided as part of the Services and Software." (Adobe General Terms, section 3.6)
- What the pages do **not** say: the FAQ read has **no sentence about redistribution, asset stores, DLC or raw files** - the "DLC / asset store packages" wording of round 1's snippet is from an Adobe community forum post, not from this page. The General Terms do not name Mixamo; that Mixamo's characters and animations are "Content Files" follows from the definition ("Adobe assets provided as part of the Services"), it is not written out. The General Terms also bar to "copy, modify, host, stream, sublicense, or resell the Services and Software" (section 6.2) and repeat the AI / ML clause (section 17).
- `(a) public GPL app:` no - section 3.6: no stand-alone distribution of Content Files; the licence is "non-sublicensable" and "non-transferable", which a GPL repository cannot honour
- `(b) assets pack, sold:` no - a pack is the files on a stand-alone basis; a reworked file is still "modify the Content Files prior to embedding them in the End Use", not a new licence to pass on
- `(c) users' commercial outputs:` renders / video: yes (FAQ: commercial projects, films). A web page with a .glb holding a Mixamo character or animation: the text allows distribution "only in connection with your End Use" and does not say whether a mesh a visitor can save still counts as that - the text does not say
- `(d) asks:` credit not mentioned · share-alike no · no stand-alone redistribution yes · **AI-training clause yes** (also on "output") · endorsement not mentioned · likeness not mentioned
- `Can be made Fresing's own:` no
- `Scan of real people or AI-made:` not stated on the pages read
- `Changed since Nov 2026 or surprising:` nothing recent: FAQ 14 Sep 2021, Additional Terms 23 Jun 2021, General Terms 3 Oct 2025. Surprising: the well-known "no asset-store packages" line is not in the FAQ; the stand-alone rule sits in the General Terms.
- `Suggested verdict:` **user's own download only** (the user animates his own person on mixamo.com with his own Adobe ID and brings the file in; the app ships nothing of Mixamo's - also no Mixamo skeleton or animation in the pack)

## 10. Epic MetaHuman

- `Source:` Epic Games MetaHuman
- `Pages:`
  - https://www.metahuman.com/license - READ 10 Dec 2026 (the page and its question-and-answer list)
  - https://www.metahuman.com/ai-info - READ 10 Dec 2026
  - https://www.unrealengine.com/en-US/eula/unreal (the binding Unreal Engine EULA) and /eula/metahuman - **NOT READ - HTTP 403** (the site refuses tools; round 1 twice, round 2 once more)
  - https://www.fab.com/eula - READ 10 Dec 2026 (round 1; only the plain-language summary of the "Fab Standard License" came through)
- `Licence:` MetaHuman characters and animation fall under the **Unreal Engine EULA** (as the licence page says; the EULA text itself is not read). Free below US$1 million revenue. The plug-ins MetaHuman for Maya / Houdini: Fab "Standard License".
- `Quotes:`
  - "MetaHuman is included as part of your standard Unreal Engine license, meaning it's free to use for anyone making under $1 million USD in revenue and Unreal Engine standard terms apply above that threshold. MetaHumans can be used with any engine or creative software." (https://www.metahuman.com/license)
  - "MetaHuman characters and animation are classed as Non-Engine Products under the Unreal Engine EULA, so neither their use as linear media output or at runtime in games (or other interactive applications) using engines other than Unreal Engine triggers royalty obligations." (same page)
  - "you may not use MetaHuman characters or animation curves to build or enhance any database or train or test artificial intelligence, machine learning, deep learning, neural networks, or similar technologies (as further detailed in the Unreal Engine EULA)." (same page)
  - "MetaHuman assets can be packaged in Unreal Engine for sale on the Fab marketplace, as well as on third-party marketplaces." (same page)
- More from the same page: above US$1 million a company that renders MetaHumans outside Unreal Engine needs "an Unreal Engine seat license"; the AI ban "includes the use of rendered output from MetaHuman digital characters and animation curves, if created to replicate the functionality of MetaHuman"; using MetaHumans "in workflows that incorporate artificial intelligence technology" is allowed. From /ai-info: "MetaHuman Creator builds characters from real-world scan data"; characters "can only be created in Unreal Engine" (5.6 or later); the old cloud MetaHuman Creator "no longer accepts new users".
- `(a) public GPL app:` no - a proprietary EULA (text not read); nothing on the page read allows putting the files in a public repository under the GPL
- `(b) assets pack, sold:` the page says MetaHuman assets may be sold on Fab "as well as on third-party marketplaces", "packaged in Unreal Engine" - whether that covers a reworked body in Fresing's own pack for Blender is for the EULA, which was not read: **the text read does not say** - treat as no
- `(c) users' commercial outputs:` renders / video ("linear media output") in any software: yes for a user with his own Unreal Engine licence (seat licence above US$1 million). A web page with the .glb: "at runtime in … interactive applications using engines other than Unreal Engine" is named as allowed without royalty; whether the mesh may sit where visitors can save it - the text read does not say
- `(d) asks:` credit not mentioned · share-alike no · redistribution: by the EULA, not read · **AI-training clause yes** (characters, animation curves, and renders made to replicate MetaHuman) · endorsement not mentioned · likeness not mentioned on the pages read
- `Can be made Fresing's own:` no
- `Scan of real people or AI-made:` **yes - built "from real-world scan data"** (https://www.metahuman.com/ai-info)
- `Changed since Nov 2026 or surprising:` no date on the licence page. Compared with the old Unreal-only MetaHuman licence the page is wide ("any engine or creative software", sale on third-party marketplaces) - but every answer ends in "subject to applicable terms" of an EULA no tool could read.
- `Suggested verdict:` **user's own download only** (a company exports its own MetaHuman under its own Unreal licence and imports it); anything more only after a person has read the Unreal Engine EULA

## 11. Reallusion (Character Creator / ActorCore)

- `Source:` Reallusion
- `Pages:`
  - https://www.reallusion.com/license/content.html - READ 10 Dec 2026 ("Content License Policy", "License Updated: November 1st, 2026")
  - https://www.reallusion.com/Content/EULA/EULA.htm - READ 10 Dec 2026 ("Updated November 1st, 2026")
- `Licence:` Reallusion's own Content EULA, three tiers: **iContent** (inside Reallusion software only), **Standard** (adds export to other 3D software) and **Enterprise** (adds "Embed into any application or service" and "Use for AI training and deep learning"). "Royalty Free | Perpetual | Commercial Use".
- `Quotes:`
  - "Licensed content or derivatives thereof may not be used in a way that competes with Reallusion, including distribution through image libraries, stock videos, online market for 3D models or any other similar services." (https://www.reallusion.com/license/content.html)
  - "You may NOT import, upload, reproduce, make available, publish, transmit, distribute, or sublicense the Content to any third party." (https://www.reallusion.com/Content/EULA/EULA.htm, Restrictions B)
  - "Member is strictly prohibited from distributing Content in any deployment architecture that permits end-users to extract standalone 3D meshes, textures, clothing, or skeletal components." (EULA, section 6.3)
  - "provide, sell, and redistribute your creations with full ownership and use rights in Image or Video file formats" (EULA, "Imagery Use")
- More: games and apps are allowed only when the content is "fully integrated, compiled, or packaged into the final application such that the underlying Content cannot be accessed, extracted, or used as standalone assets by end-users" and in "proprietary, compiled, or encrypted formats" (section 6.3); "Standalone Asset Packages & Add-ons" and "machine learning, artificial intelligence (AI) training, fine-tuning, or model validation" are named as not covered without the Enterprise licence; a character-creation system inside an app: "Please contact Reallusion directly to inquire about the Enterprise License."; "Request for content resell or redistribution, including machine learning, AI generation, application & service integration" = Enterprise / special request.
- `(a) public GPL app:` no (Restrictions B; proprietary)
- `(b) assets pack, sold:` no - "derivatives thereof" may not go to an "online market for 3D models or any other similar services"; standalone asset packages are excluded
- `(c) users' commercial outputs:` renders / video: **yes**, all tiers, with full rights to sell. **A web page with the .glb: no** by section 6.3 (visitors can take a standalone mesh out of a .glb)
- `(d) asks:` credit: keep copyright symbol / vendor name where shown (section 6.4) · share-alike no · no redistribution as assets yes · **AI-training clause yes** (Enterprise only) · endorsement not mentioned · likeness not mentioned in what was read
- `Can be made Fresing's own:` no
- `Scan of real people or AI-made:` not stated on the two pages read
- `Changed since Nov 2026 or surprising:` **both pages were changed on 1 November 2026** - five weeks ago. The explicit ban on any "deployment architecture" that lets end-users extract meshes, and AI training as an Enterprise right, are in this version; what the older version said was not read.
- `Suggested verdict:` **user's own download only, and only for renders and video** - the app must not put a Reallusion character into a web 3D export without a warning; nothing for the app or the pack

## 12. Human Generator (HumGen3D)

- `Source:` Human Generator (Oliver J. Post, Alexander Lashko)
- `Pages:`
  - https://raw.githubusercontent.com/OliverJPost/HumGen3D/main/README.md + LICENSE (GPL v3 text) - READ 10 Dec 2026
  - https://superhivemarket.com/products/humgen3d (the maker's shop page) - READ 10 Dec 2026 (WebFetch; the "license info" pop-up did not come through)
  - https://www.humgen3d.com/ and https://www.humgen3d.com/license - **NOT READ (round 2)** - the allowed host only answers HTTP 308 "redirect to https://humgen3d.com/…", and `humgen3d.com` (without www) is not allowed; no copy looked for elsewhere
- `Licence:` the two pages read do not agree: README - code "GPL 3.0", assets "royalty free license"; shop page - Details table says licence "GPL", with two tiers.
- `Quotes:`
  - "The code is open-source (GPL 3.0), the 3D assets and textures are included with a purchase on BlenderMarket and come with a royalty free license." (GitHub README)
  - "For commercial use. Includes all features and content. See the 'license info' button." ($128 tier) / "For personal, portfolio and educational use." ($68 tier) (shop page, as returned by WebFetch)
- `(a) public GPL app:` code: yes (GPL 3.0). Assets: the text does not say enough - "royalty free" marketplace licences normally bar redistribution, and a Personal / Commercial price split does not fit GPL assets; the actual text was not read
- `(b) assets pack, sold:` not read - treat as no
- `(c) users' commercial outputs:` commercial tier exists "for commercial use" (renders); a .glb with the mesh: the text does not say
- `(d) asks:` not read
- `Can be made Fresing's own:` no (bought assets)
- `Scan of real people or AI-made:` not stated on the pages read
- `Changed since Nov 2026 or surprising:` shop page: Blender 3.6-5.2. The GPL-vs-royalty-free mismatch between the maker's two pages needs the "license info" text - still unread after round 2 (needs the host `humgen3d.com` allowed, or a person with a browser).
- `Suggested verdict:` **user's own download only**

## 13. SMPL / SMPL-X (Max Planck; commercial via Meshcapade)

- `Source:` SMPL, SMPL-X
- `Pages:`
  - https://smpl.is.tue.mpg.de/modellicense.html ("SMPL-Model License") - READ 10 Dec 2026 (round 2)
  - https://smpl.is.tue.mpg.de/bodylicense.html ("SMPL-Body License"; /license.html shows the same text) - READ 10 Dec 2026 (round 2)
  - https://smpl.is.tue.mpg.de/faq.html - READ 10 Dec 2026 (round 2)
  - https://raw.githubusercontent.com/vchoutas/smplx/main/LICENSE + README.md (the SMPL-X authors' repository) - READ 10 Dec 2026
  - https://raw.githubusercontent.com/Meshcapade/wiki/main/wiki/SMPL.md (Meshcapade's own wiki) - READ 10 Dec 2026
  - https://smpl-x.is.tue.mpg.de/modellicense.html, https://meshcapade.com/… - NOT READ - hosts not allowed
- `Licence:` **two licences on SMPL's own site.** (1) **SMPL-Model** (the full model with its shape space, software and data): "Software Copyright License for non-commercial scientific research purposes". (2) **SMPL-Body** (one body: mesh, skeleton rig, pose and dynamic blendshapes - without the shape blendshapes): **Creative Commons Attribution 4.0 International**. SMPL-X (GitHub): non-commercial research licence. Commercial use of the models: Meshcapade.
- `Quotes:`
  - "To use the Software for the sole purpose of performing non-commercial scientific research, non-commercial education, or non-commercial artistic projects" … "Any other use, in particular any use for commercial purposes, is prohibited." (https://smpl.is.tue.mpg.de/modellicense.html)
  - "The Software and the license herein granted shall not be copied, shared, distributed, re-sold, offered for re-sale, transferred or sub-licensed in whole or in part except that you may make one copy for archive purposes only." (same page, "No Distribution")
  - "SMPL-Body is a subset of SMPL-Model which excludes the shape blendshapes or the tools to create 3D bodies using the shape blendshapes of the SMPL-Model." … "SMPL-Body is licensed under the Creative Commons Attribution 4.0 International License." (https://smpl.is.tue.mpg.de/bodylicense.html)
  - "This license also prohibits the use of the Software to train methods/algorithms/neural networks/etc. for commercial use of any kind." (https://smpl.is.tue.mpg.de/modellicense.html)
- More: the SMPL-Body page says a SMPL-Body "can be shared in the form of OBJ file(s), animated FBX file(s)" or other 3D formats; asks in media projects for a credit such as "SMPL-Body was used for character animation courtesy of the Max Planck Institute for Intelligent Systems."; and names a granted US patent (US10395411B2) and pending European / world applications on the "SMPL-Model specification", owned by the Max Planck Society - the page does not say that the CC licence gives any patent right. The Model licence also bars pornographic use and reverse engineering. FAQ: "For commercial uses, please contact sales@meshcapade.com". SMPL-X's licence (GitHub, round 1) is stricter still: no commercial, pornographic, military or surveillance use, no distribution, no training for such uses.
- `(a) public GPL app:` SMPL-Model / SMPL-X: **no** ("No Distribution"; non-commercial only). A single **SMPL-Body** file: yes with conditions (CC-BY 4.0: credit, link to the licence, say what was changed)
- `(b) assets pack, sold:` SMPL-Model / SMPL-X: no. A SMPL-Body: yes with conditions by the licence named (CC-BY 4.0 allows commercial use and changes; the credit stays) - with the patent note above unanswered by the text
- `(c) users' commercial outputs:` SMPL-Model / SMPL-X: no ("production of other artefacts for commercial purposes" is prohibited) unless the company has Meshcapade's licence (terms not read). SMPL-Body: yes with credit, also as a .glb
- `(d) asks:` credit yes (paper citation for the Model; credit line for the Body) · share-alike no · no redistribution: Model yes, Body no · AI-training clause: Model yes (no training "for commercial use of any kind"), Body not mentioned · endorsement: Body - not "in any way that suggests the licensor endorses you" · likeness: not mentioned on SMPL's pages (SMPL-X: no "fake, libelous, misleading, or defamatory content")
- `Can be made Fresing's own:` Model: no. SMPL-Body: partly (the credit to Max Planck stays; the topology is the patented model's)
- `Scan of real people or AI-made:` a statistical body learned from scans of real people (Meshcapade wiki: SMPL "can be trained from large amounts of data"); an average, not one person
- `Changed since Nov 2026 or surprising:` page footers say "© 2024", no licence date. **Surprising: SMPL's own site gives a CC-BY 4.0 route for a single body** - it fits the "CC-BY 4.0" sample bodies in Meshcapade's wiki (17d). The download of an SMPL-Body needs a registered account on the site (not done). Snippet only - not read: Meshcapade lists commercial model licences from EUR 2,000 / year; one blog claims Epic Games bought Meshcapade in 2026 - unverified.
- `Suggested verdict:` SMPL-Model / SMPL-X: **no**. SMPL-Body (CC-BY 4.0): licence-wise usable with credit, but **user's own download only** for now - a plain average body the app does not need (MakeHuman's is CC0 without a patent note or credit), and the patent question is open

## 14. Rigify (Blender add-on) and rigs it generates

- `Source:` Rigify, part of Blender
- `Pages:`
  - https://raw.githubusercontent.com/blender/blender/main/scripts/addons_core/rigify/__init__.py, `rig_ui_template.py`, `metarigs/human.py` (Blender's GitHub mirror) - READ 10 Dec 2026
  - https://raw.githubusercontent.com/blender/blender/main/release/text/copyright.txt, COPYING, release/license/license.md - READ 10 Dec 2026
  - https://docs.blender.org/manual/en/latest/copyright.html (Blender 5.3 Manual) - READ 10 Dec 2026
  - https://www.blender.org/about/license/ - **NOT READ - HTTP 403** (the site refuses tools; WebFetch and curl; also its feed; not retried in round 2 - the one retry went to the demo-files page, same host, same 403) - this is the page that speaks about scripts versus output
  - the Rigify manual page at the address tried - 404
- `Licence:` Rigify source files: "SPDX-License-Identifier: **GPL-2.0-or-later**" (Blender Foundation). Blender as a whole: GPL 3.0 or later (license.md).
- `Quotes:`
  - "# SPDX-FileCopyrightText: 2010-2023 Blender Foundation / # SPDX-License-Identifier: GPL-2.0-or-later" (rigify/__init__.py; same header on rig_ui_template.py and metarigs/human.py)
  - "The license of each individual Blender source file can be found in the first few lines after 'SPDX-License-Identifier:'." (release/text/copyright.txt)
  - "Blender itself is released under the GNU General Public License. More info can be found at: blender.org/about/license." (manual)
- What a generated rig contains: the armature, constraints, drivers and widget meshes (data), **plus a Python text block (`rig_ui.py`)** assembled from strings in `rig_ui_template.py`, a GPL-2.0-or-later file. Snippet only - not read (blender.org licence FAQ): what you make with Blender, .blend files included, is yours; **Python scripts** fall under the GPL.
- `(a) public GPL app:` yes - GPL-2.0-or-later fits GPL-3.0-or-later; a rig the app generates or ships is fine
- `(b) assets pack, sold:` the rig data: the text read does not say (blender.org page not read; by the snippet: yours). The embedded `rig_ui.py` script: GPL - yes with conditions (keep that script under the GPL inside the pack item, or ship the rig without it and let the app's own GPL code drive it)
- `(c) users' commercial outputs:` renders / video: by the snippet yes (page not read). A .glb holds bones and weights, no script: the text read does not say otherwise
- `(d) asks:` credit no · share-alike yes for code (GPL), not for output by the snippet · others not mentioned
- `Can be made Fresing's own:` partly - the rig as data (by the snippet) yes; the generated UI script stays GPL
- `Scan of real people or AI-made:` no (hand-written code)
- `Changed since Nov 2026 or surprising:` nothing; note the manual is now "Blender 5.3". The script-inside-the-rig point matters only for the non-open pack.
- `Suggested verdict:` **ship in the app** (GPL side); pack: rigs without the GPL script, or mark that script GPL - after a person reads blender.org/about/license

## 15a. Ready Player Me

- `Source:` Ready Player Me
- `Pages:` https://readyplayer.me/terms - NOT READ - host not allowed
- `Licence:` not read. Snippet only - not read (news sites, Dec 2025): Netflix bought Ready Player Me; it said it would **wind down its services on 31 January 2026**, avatar creator and PlayerZero included. Current state not confirmed.
- `Quotes:` none
- `(a)` / `(b)` / `(c):` not read - a hosted avatar service under its own terms; by the news it no longer exists as a source
- `(d) asks:` not read
- `Can be made Fresing's own:` no
- `Scan of real people or AI-made:` not read (avatars were made from a user's selfie)
- `Changed since Nov 2026 or surprising:` the shutdown (if it happened as announced) removes it as an option
- `Suggested verdict:` **no**

## 15b. Daz 3D

- `Source:` Daz 3D
- `Pages:` https://www.daz3d.com/eula, https://www.daz3d.com/interactive-license-info - NOT READ - host not allowed
- `Licence:` not read. Snippet only - not read: renders (still or animated) need no extra licence; using or distributing the 3D content itself "in video games or other applications" needs an **Interactive License**, bought per product, offered only where the product's maker allows it.
- `Quotes:` none
- `(a) public GPL app:` not read - proprietary: no
- `(b) assets pack, sold:` not read - no
- `(c) users' commercial outputs:` not read - by the snippet: renders yes; a .glb with the mesh = distributing the 3D content: needs the user's own Interactive License at least
- `(d) asks:` not read
- `Can be made Fresing's own:` no
- `Scan of real people or AI-made:` not read
- `Changed since Nov 2026 or surprising:` not checkable
- `Suggested verdict:` **user's own download only** (renders); no for anything shipped

## 16a. Blender Studio character files (open films)

- `Source:` Blender Studio
- `Pages:`
  - https://studio.blender.org/terms-and-conditions/ - READ 10 Dec 2026 (round 2)
  - https://studio.blender.org/remixing/ - READ 10 Dec 2026 (round 2)
  - https://studio.blender.org/characters/ (the character library list), /characters/rain/v4/, /characters/snow/v4/ - READ 10 Dec 2026 (round 2)
  - a film's `pages/licensing` - not read (not needed after the above)
- `Licence:` **CC-BY 4.0** by default ("Unless notified otherwise"); each asset page shows its own licence line. Rain v4 and Snow v4: "License: CC-BY" with a fixed credit line. Software on the site: free / open licences. Trademarks and logos: all rights reserved.
- `Quotes:`
  - "Unless notified otherwise, all digital content (webpages, video, artwork, 3D data) is available under the Creative Commons Attribution 4.0." (https://studio.blender.org/terms-and-conditions/)
  - "Blender Studio content is generally released under Creative Commons Attribution License (CC-BY), with copyright © Blender Foundation. Each asset published on the Blender Studio website is presented with a text snippet specifying the license." (https://studio.blender.org/remixing/)
  - "The rig is free to use, provided that the you respect the CC-BY license and include the credit: Snow Rig (CC) Blender Foundation | studio.blender.org" (https://studio.blender.org/characters/snow/v4/; Rain's page the same with "Rain Rig")
  - "Trademarks and logos - including the Blender logo - are copyrighted properties, with all rights reserved by its owners." (https://studio.blender.org/terms-and-conditions/)
- `(a) public GPL app:` yes with conditions - CC-BY data beside GPL code, with the credit line kept
- `(b) assets pack, sold:` yes with conditions (CC-BY 4.0 allows commercial use and changes: credit as the page words it, say what was changed, no suggestion of endorsement)
- `(c) users' commercial outputs:` yes with credit, also for a .glb - the credit then has to travel with every user's output
- `(d) asks:` credit yes (fixed wording per character) · share-alike no · no-redistribution no · AI-training clause not mentioned · endorsement: CC-BY's rule; logos excluded · likeness not mentioned
- `Can be made Fresing's own:` partly (the credit to the Blender Foundation stays)
- `Scan of real people or AI-made:` not stated; stylised film characters made by the studio's artists - not neutral workers
- `Changed since Nov 2026 or surprising:` Rain v4's page says it is updated for Blender 5.2; Snow v4 is dated 8 May 2025. Nothing changed in the terms that was visible.
- `Suggested verdict:` user's own download only (wrong kind of figure; a credit on every output)

## 16b. "Universal Human" (Chris Jones)

- `Source:` Chris Jones - Universal Human rigs, base meshes, textures
- `Pages:` https://sites.google.com/view/universalhuman/license-agreement, https://cjones.gumroad.com/… - NOT READ - hosts not allowed
- `Licence:` not read. Snippet only - not read: **a paid product** (body rig "$79+") under its own "License Agreement": non-exclusive, royalty-free use for commercial, personal or educational purposes, with a list of restrictions the snippet cut off; "these assets are owned by Chris Jones (the Licensor)". No CC0 / CC-BY / GPL found. It is **not** a free Blender Studio asset.
- `Quotes:` none
- `(a) public GPL app:` not read - no (bought, owner keeps it)
- `(b) assets pack, sold:` not read - no
- `(c) users' commercial outputs:` not read - by the snippet: renders yes for a buyer
- `(d) asks:` not read
- `Can be made Fresing's own:` no
- `Scan of real people or AI-made:` not read
- `Changed since Nov 2026 or surprising:` the task's "free Universal Human" does not match what the search shows: it is sold
- `Suggested verdict:` **user's own download only**

## 17a. Open Source Avatars registry / Polygonal Mind "100 Avatars"

- `Source:` ToxSam (Polygonal Mind) - opensourceavatars.com registry; Polygonal Mind 100Avatars
- `Pages:`
  - https://raw.githubusercontent.com/ToxSam/open-source-avatars/main/LICENSE + README.md + data/projects.json - READ 10 Dec 2026
  - https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/README.md - READ 10 Dec 2026 (repository has **no licence file**)
  - opensourceavatars.com, polygonalmind.com - NOT READ - hosts not allowed
- `Licence:` **two pages of the same maker disagree.** Registry (`projects.json`): "100Avatars R1 / R2 / R3 - CC0" (also Grifters Squaddies, ToxSam, Halloween Rising, Xmas Chibis, NeonGlitch86: CC0; VIPE Heroes: CC-BY). The older 100Avatars repository: no licence named, and a no-direct-selling request.
- `Quotes:`
  - "Original Collections (CC0) - 100Avatars Series - Our own free avatars, no attribution needed" (open-source-avatars README)
  - "Individual avatars and collections have their own licenses; see data/projects.json for each collection's license." (open-source-avatars LICENSE)
  - "The only thing we're asking, is not to sell this avatars without any major modification. This is a free gift to the world, you can use them as a base for your own creations and make money out of it, but you can't sell them directly." (100Avatars README)
- `(a) public GPL app:` yes if the registry's CC0 is taken; the older README does not name a licence at all
- `(b) assets pack, sold:` CC0 reading: yes; older README: only with "major modification"
- `(c) users' commercial outputs:` yes under both readings
- `(d) asks:` credit no · share-alike no · no direct selling (older README) · AI not mentioned · endorsement not mentioned · likeness not mentioned
- `Can be made Fresing's own:` yes (CC0 reading)
- `Scan of real people or AI-made:` not scans: "made by Polygonal Mind team back in 2018", "100 avatars in 100 consecutive days", rigged with Mixamo; cartoon / VRChat figures. Several collections are NFT sets.
- `Changed since Nov 2026 or surprising:` rigs were made "using Mixamo" - a Mixamo skeleton inside a CC0 file is a question the pages do not answer. Figures are far from a realistic worker.
- `Suggested verdict:` no need (wrong kind of figure); licence-wise app / pack under the registry's CC0

## 17b. Anny (NAVER LABS Europe) - parametric body on MakeHuman assets

- `Source:` naver/anny
- `Pages:` https://raw.githubusercontent.com/naver/anny/main/LICENSE + README.md - READ 10 Dec 2026
- `Licence:` code **Apache License 2.0** (Copyright (C) 2025 NAVER Corporation); its body data: MakeHuman / MPFB2 assets, **CC0 1.0**; face units pack (Mika Suominen) CC0; a "soma" topology from NVlabs SOMA-X, Apache 2.0; an **optional "smplx" topology "for non-commercial use only"** (separate download)
- `Quotes:`
  - "The code of Anny, Copyright (c) 2025 NAVER Corp., is licensed under the Apache License, Version 2.0" (README)
  - "*Anny* relies on MakeHuman assets adapted from MPFB2 that are licensed under the CC0 1.0 Universal License." (README)
  - "A \"smplx\" topology can be downloaded for non-commercial use only" (README)
  - "Note that the free install may download non-commercial only assets when needed." (README)
- `(a) public GPL app:` yes with conditions - Apache-2.0 code may be combined into a GPL-3.0-or-later work (keep its notices); CC0 data free. Never pull the smplx part.
- `(b) assets pack, sold:` yes for bodies made from the default (MakeHuman-derived) topology; no for anything from the smplx option
- `(c) users' commercial outputs:` yes (default data CC0)
- `(d) asks:` credit: Apache notice for code; none for CC0 data · share-alike no · AI not mentioned · endorsement: Apache's trademark clause · likeness not mentioned
- `Can be made Fresing's own:` yes for the CC0 body data; Apache code keeps its notice
- `Scan of real people or AI-made:` the README read does not say; the mesh and shapes are MakeHuman's (artist-made). A Python / PyTorch tool, not a Blender add-on.
- `Changed since Nov 2026 or surprising:` active: v0.6.2 on 26 Oct 2026 (SMPL-H support). Trap: "the free install may download non-commercial only assets".
- `Suggested verdict:` nothing to ship that MPFB does not already give; useful as proof that MakeHuman's CC0 body is what serious projects build on

## 17c. SOMA-X (NVIDIA / NVlabs)

- `Source:` NVlabs/SOMA-X - shared body + hand topology and rig
- `Pages:` https://raw.githubusercontent.com/NVlabs/SOMA-X/main/LICENSE + README.md - READ 10 Dec 2026
- `Licence:` **Apache-2.0**; "Optional third-party models and dependencies retain their own license terms."
- `Quotes:`
  - "SOMA-X is licensed under Apache-2.0. Optional third-party models and dependencies retain their own license terms." (README)
  - "SMPL-Body was used to create the SMPL-to-SOMA topology correspondence, courtesy of the Max Planck Institute for Intelligent Systems." (README)
  - "licensed MANO models are not redistributed." (README)
- `(a) public GPL app:` yes with conditions (Apache-2.0 into GPL-3.0-or-later; keep notices) - for SOMA's own files only
- `(b) assets pack, sold:` yes with conditions (Apache notice; state changes) - its own body data (`docs/data_assets.md`, not read) must be checked item by item
- `(c) users' commercial outputs:` yes for SOMA's own data
- `(d) asks:` credit yes (Apache notice) · share-alike no · AI not mentioned · endorsement: trademark clause · likeness not mentioned
- `Can be made Fresing's own:` partly (Apache notice stays)
- `Scan of real people or AI-made:` built with learned models (acknowledges MHR, SMPL-Body, GarmentMeasurements) - a research body model; origin of its shape data not read
- `Changed since Nov 2026 or surprising:` new in 2026 (arXiv 2603.16858). A research library, not a ready dressed person.
- `Suggested verdict:` user's own download only (too research-shaped; data files unread)

## 17d. Meshcapade sample bodies (SMPL / SMPL-X topology)

- `Source:` Meshcapade wiki, "Sample OBJs with textures"
- `Pages:` https://raw.githubusercontent.com/Meshcapade/wiki/main/wiki/SMPL.md - READ 10 Dec 2026 (the files themselves sit on app.box.com - not opened)
- `Licence:` "Made available under **CC-BY 4.0** License" - for the sample male and female OBJ with sample textures only; the SMPL models themselves stay non-commercial (see 13)
- `Quotes:`
  - "Made available under CC-BY 4.0 License. Male & Female models in OBJ format, with sample textures. These samples represent the mesh topology used in SMPL, SMPL+H and STAR models." (wiki)
- `(a) public GPL app:` yes with conditions (credit) - for those sample files only
- `(b) assets pack, sold:` yes with conditions (credit; mark changes)
- `(c) users' commercial outputs:` yes with credit
- `(d) asks:` credit yes · share-alike no · no-endorsement (CC-BY 4.0) · AI not mentioned · likeness not mentioned
- `Can be made Fresing's own:` partly (credit to Meshcapade stays)
- `Scan of real people or AI-made:` comes from a model learned from body scans of real people; an average body, not one person; the textures' origin is not stated
- `Changed since Nov 2026 or surprising:` surprising that anything of the SMPL family is CC-BY at all; the line is old and the Box link was not checked - round 2: it fits SMPL's own "SMPL-Body License" page (CC-BY 4.0 for a single body without the shape space, block 13), so the line is not a slip; the Box files themselves were still not opened
- `Suggested verdict:` user's own download only (too thin a statement to build a sold pack item on)

---

## Short list by verdict (from what was actually READ, after round 2)

- **Read, clear, usable in app and pack:** MakeHuman / MPFB core + system assets and CC0 packs (CC0; code GPLv3+), **Quaternius Universal Base Characters + Universal Animation Library 1 and 2 (CC0 on their own pages; 82 of 84 kits are CC0)**, Mesh2Motion (MIT + CC0; many human animations come from Quaternius), KayKit free packs (CC0), Rocketbox (MIT - with notice; has construction and firefighter characters).
- **Read, usable with credit:** Blender Studio content (CC-BY 4.0 by default; Rain / Snow rigs with a fixed credit line), CharMorph's Antonia (CC-BY 3.0) and Reom (CC-BY), MakeHuman CC-BY community assets, a single SMPL-Body (CC-BY 4.0, patent note).
- **Read, clear, not usable in app or pack:** Quaternius's two QAL kits (no redistribution as assets, however modified), Mixamo (no stand-alone distribution; AI / ML ban), Reallusion (no redistribution, **no .glb on a web page**, updated 1 Nov 2026), MB-Lab and CharMorph's MB-Lab characters (AGPL 3 on every derived model; 2D renders free), SMPL-Model and SMPL-X (non-commercial, no distribution, AI-training clause).
- **Half read - the deciding text is behind a site that refuses tools:** Blender Human Base Meshes (bundle's own CC0 line on www.blender.org: 403; Studio pages round it show CC-0, CC-BY and CC-BY-with-credit ancestors - **the Rain / Snow-based bodies are confirmed CC0 by no page read**), MetaHuman (licence page read: any software, AI-training ban, scan-based; the Unreal Engine EULA itself: 403), Rigify output (blender.org/about/license: 403).
- **Not read - decide nothing yet:** Kenney packs (kenney.nl refuses tools: 403; CC0 by snippet), Human Generator's asset licence (the site redirects to a host that is not allowed), Ready Player Me (reported shut down Jan 2026), Daz, Universal Human (paid, own licence, by snippet), Quaternius / KayKit on itch.io.

# Licence research, group B (task 0599) – motion data, PPE models, textures, marketplaces

Read on **10 Dec 2026** from a Claude Code web session. Not legal advice: only what each source's own text says.

## Read this first – what could and could not be read

Round 1: this session's network is "Limited"; only `polyhaven.com`, `github.com`, `raw.githubusercontent.com`,
`creativecommons.org`, `www.fab.com` answered. **Round 2 (same day, after the owner allowed more hosts):**
`sketchfab.com`, `help.sketchfab.com`, `docs.ambientcg.com`, `ambientcg.com`, `www.blendkit.com`, `opengameart.org`
were read (by curl; WebFetch still refused them). Still NOT READ after round 2: `mocap.cs.cmu.edu` (allowed now, but
its TLS certificate cannot be verified from here – curl error 60, tried 3×; verification was not switched off) and
`poly.pizza` (answers 403 to tools, 3 pages tried). Sketchfab's search with the licence filter could not be used
(its result list is loaded by script from an internal address this session may not call), so candidates came from
Sketchfab's own tag pages and from web search, and each one's own model page was opened; Sketchfab answered 22 of 81
page requests with an empty "202" (rate limit) twice – those stay NOT READ.

All other sources of round 1 stay **NOT READ** with only a search snippet, labelled **"snippet only – not read"**.
Hosts still needed for them: `www.sharetextures.com`, `www.cgbookcase.com`, `api.polyhaven.com`, `www.si.edu`,
`3d.si.edu`, `www.nasa.gov`, `www.thingiverse.com`, `www.printables.com`, `www.turbosquid.com`, `www.cgtrader.com`,
`help.cgtrader.com`, `www.meshy.ai`, `help.meshy.ai`, `www.tripo3d.ai`, `hyper3d.ai`, `www.rokoko.com`,
`truebones.gumroad.com`, `amass.is.tue.mpg.de`, `ianxmason.github.io`, `zenodo.org`.

Legend for the four uses: (a) public GPL app · (b) assets pack, sold · (c) users' commercial outputs · (d) what it asks.

---

## 1. CMU Graphics Lab Motion Capture Database

- `Source:` CMU Graphics Lab Motion Capture Database
- `Pages:`
  - https://mocap.cs.cmu.edu/ – NOT READ – round 1: host not allowed; round 2 (host allowed): the server's TLS certificate cannot be verified from this session (curl error 60 "unable to get local issuer certificate", 3 tries; http:// is not offered by the proxy; WebFetch still refuses the name)
  - https://mocap.cs.cmu.edu/faqs.php – NOT READ – same
- `Licence:` not read. No named licence known from the source.
- `Quotes:` none from the source. **Snippet only – not read** (the wording as copied on mirrors, e.g. the 4TU.nl FBX
  conversion record and a mirror of the front page): "This data is free for use in research projects. You may include
  this data in commercially-sold products, but you may not resell this data directly, even in converted form."
  The mirrors **disagree**: one blog quotes "restricted to non-commercial, research purposes only", an itch.io page an
  older "free for use in research and commercial projects"; the 4TU.nl FBX conversion carries CC BY-NC 4.0 in its
  metadata (that is the converter's licence, not CMU's).
- `(a) public GPL app:` the text was not read. If the mirrored sentence is the current one: it forbids *reselling*
  the data and says nothing about giving the files away in a public repository – the text (as mirrored) does not say.
- `(b) assets pack, sold:` not read. As mirrored: a sold pack whose items are the motions themselves looks like
  "resell this data directly, even in converted form" – likely no; motion baked into a larger product – the text does not say where the line is.
- `(c) users' commercial outputs:` not read. As mirrored: "include this data in commercially-sold products" – yes for renders / video.
- `(d) asks:` credit – snippet: asks for "The data used in this project was obtained from mocap.cs.cmu.edu" (+ NSF
  grant line) · share-alike not mentioned · no resale of the data: yes (as mirrored) · AI clause not mentioned ·
  endorsement not mentioned · likeness not mentioned (the performers are real people) – all snippet only.
- `Can be made Fresing's own:` not read; as mirrored, no – the data stays CMU's and may not be resold "even in converted form".
- `Scan of real things or AI-made:` recordings of real performers (not stated on a page I read).
- `Changed since Nov 2026 or surprising:` mirrors carry three different wordings → the live front page + FAQ must be read before any use.
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: user's own download only; not in the pack.

## 2. Bandai Namco Research motion dataset

- `Source:` Bandai-Namco-Research-Motiondataset (1 and 2)
- `Pages:`
  - https://github.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset – READ 10 Dec 2026
  - https://raw.githubusercontent.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset/master/README.md – READ 10 Dec 2026
  - https://github.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset/blob/master/dataset/Bandai-Namco-Research-Motiondataset-1/LICENSE – READ 10 Dec 2026
- `Licence:` datasets: CC BY-NC 4.0 ("Creative Commons Attribution-NonCommercial 4.0 International Public License");
  the Blender visualisation scripts: MIT.
- `Quotes:`
  - "Bandai-Namco-Research-Motiondataset-1: [CC BY-NC 4.0] … Bandai-Namco-Research-Motiondataset-2: [CC BY-NC 4.0] … Motion visualization on Blender: [MIT]" (README)
  - "NonCommercial means not primarily intended for or directed towards commercial advantage or monetary compensation." (LICENSE, 1(i))
  - "reproduce and Share the Licensed Material, in whole or in part, for NonCommercial purposes only" (LICENSE, 2(a)(1))
- `(a) public GPL app:` no – NonCommercial only; a GPL app must be usable commercially (companies use it).
- `(b) assets pack, sold:` no – NonCommercial only; adapted material too.
- `(c) users' commercial outputs:` no – a company's commercial render / video made from the motion is a commercial use of adapted material.
- `(d) asks:` credit yes · share-alike no · no redistribution as assets: not as such (sharing allowed, non-commercially) · AI clause not mentioned · endorsement: no implied endorsement (standard CC 2(a)(6)) · likeness: publicity / privacy rights are not licensed (standard CC 2(b)(1)).
- `Can be made Fresing's own:` no.
- `Scan of real things or AI-made:` motion capture of real actors (README).
- `Changed since Nov 2026 or surprising:` nothing seen.
- `Suggested verdict:` **no**.

## 3a. 100STYLE

- `Source:` 100STYLE motion dataset (Ian Mason)
- `Pages:`
  - https://ianxmason.github.io/100style – NOT READ – host not allowed (github.io is not on the list)
  - https://github.com/ianxmason/100style – NOT READ – 404 (no such repository)
  - https://zenodo.org/record/8127870 – NOT READ – host not allowed
- `Licence:` not read. **Snippet only – not read:** the project page says "licensed under a Creative Commons
  Attribution 4.0 International License" and asks for a credit such as "The 100STYLE Dataset – Ian Mason".
- `Quotes:` none read.
- `(a)`–`(c):` not read. If CC BY 4.0: yes with conditions (credit must travel with every copy, the .glb included).
- `(d) asks:` (if CC BY 4.0) credit yes · share-alike no · AI not mentioned · no implied endorsement · personality rights not licensed.
- `Can be made Fresing's own:` not read; under CC BY the credit duty stays.
- `Scan of real things or AI-made:` mocap of a real performer (snippet).
- `Changed since Nov 2026 or surprising:` –
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: usable with a credit line, after the page is read.

## 3b. LAFAN1 (Ubisoft La Forge)

- `Source:` Ubisoft La Forge Animation Dataset (LAFAN1)
- `Pages:`
  - https://github.com/ubisoft/ubisoft-laforge-animation-dataset – READ 10 Dec 2026
  - https://raw.githubusercontent.com/ubisoft/ubisoft-laforge-animation-dataset/master/README.md – READ 10 Dec 2026
  - https://raw.githubusercontent.com/ubisoft/ubisoft-laforge-animation-dataset/master/license.txt – READ 10 Dec 2026
- `Licence:` Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International Public License.
- `Quotes:`
  - "This dataset can be used under the Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International Public License (see license.txt)." (README)
  - "produce and reproduce, but not Share, Adapted Material for NonCommercial purposes only." (license.txt, 2(a)(1)(B))
- `(a) public GPL app:` no – NonCommercial and NoDerivatives.
- `(b) assets pack, sold:` no.
- `(c) users' commercial outputs:` no.
- `(d) asks:` credit yes · share-alike no (no sharing of adaptations at all) · AI not mentioned · no implied endorsement · personality rights not licensed.
- `Can be made Fresing's own:` no.
- `Scan of real things or AI-made:` mocap of real actors (README: "Shot in May 2017").
- `Changed since Nov 2026 or surprising:` nothing seen.
- `Suggested verdict:` **no**.

## 3c. AMASS

- `Source:` AMASS (Max Planck)
- `Pages:`
  - https://github.com/nghorbani/amass/blob/master/LICENSE.txt (+ raw file) – READ 10 Dec 2026
  - https://amass.is.tue.mpg.de/license.html – NOT READ – host not allowed (so the GitHub copy by the dataset's author is what was read)
- `Licence:` "Dataset Copyright License for non-commercial scientific research purposes" (own licence, Max-Planck).
- `Quotes:`
  - "Any other use, in particular any use for commercial purposes, is prohibited."
  - "The Dataset … shall not be copied, shared, distributed, re-sold, offered for re-sale, transferred or sub-licensed"
  - "This license also prohibits the use of the Dataset to train methods/algorithms/neural networks/etc. for commercial use of any kind."
- `(a)` no · `(b)` no · `(c)` no – all three are forbidden in words.
- `(d) asks:` citation of the paper yes · no redistribution yes · AI-training clause **yes** (commercial training forbidden) · no pornographic use · commercial licence by e-mail.
- `Can be made Fresing's own:` no.
- `Scan of real things or AI-made:` mocap of real people fitted to body models.
- `Changed since Nov 2026 or surprising:` AMASS also bundles other datasets with their own licences (not read).
- `Suggested verdict:` **no**.

## 4a. Rokoko free motion library

- `Source:` Rokoko Motion Library (free moves)
- `Pages:` https://www.rokoko.com/ (terms, pricing) – NOT READ – host not allowed.
- `Licence:` not read. **Snippet only – not read:** pricing page "Export and use in any of your projects, including
  commercial ones."; a 2020 news item says the free moves "are licensed for use in commercial projects".
- `Quotes:` none read.
- `(a)` not read – nothing found on putting the files in a public repository · `(b)` not read – nothing found on resale as assets · `(c)` snippet: yes.
- `(d) asks:` all not read.
- `Can be made Fresing's own:` not read.
- `Scan of real things or AI-made:` mocap of real performers.
- `Changed since Nov 2026 or surprising:` –
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: user's own download only.

## 4b. Truebones free mocap

- `Source:` Truebones (Gumroad)
- `Pages:`
  - https://gumroad.com/truebones – redirects (301) to https://truebones.gumroad.com/ – NOT READ – that host is not allowed
  - https://truebones.gumroad.com/p/truebones-terms-of-use-for-truebones-motions-t-o-s – NOT READ – same
- `Licence:` not read. **Snippet only – not read** ("Truebones Royalty Free Terms of Usage", as of 01/01/2019): usable
  "for any and all purposes even commercial"; "Re-Distribution or ReSale of Truebones in .FBX, .BVH or i-Motion formats
  is strictly prohibited"; asks for credit to Truebones. A separate T.O.S. page (May 2022) was not seen at all.
- `(a)` snippet: no (redistribution of the files forbidden) · `(b)` snippet: no · `(c)` snippet: yes.
- `(d) asks:` snippet: credit yes · no redistribution yes · rest not read.
- `Can be made Fresing's own:` snippet: no.
- `Scan of real things or AI-made:` mocap; one free item is a converted copy of the CMU database (then CMU's terms apply too).
- `Changed since Nov 2026 or surprising:` –
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: user's own download only.

## 5. Poly Haven

- `Source:` Poly Haven
- `Pages:`
  - https://polyhaven.com/license – READ 10 Dec 2026 (whole page text, by curl)
  - https://polyhaven.com/llms.txt and /robots.txt – READ 10 Dec 2026
  - https://polyhaven.com/sitemap.xml – READ 10 Dec 2026 (2,399 asset pages; used to find PPE items by name)
  - https://polyhaven.com/a/life_jacket, /a/rubber_boots, /a/garden_gloves_01, /a/old_gas_mask, /a/fishermans_hat, /a/lifebuoy – READ 10 Dec 2026
  - https://api.polyhaven.com/… – NOT READ – host not allowed (so categories could not be listed; items were found by words in their page names – one named oddly can be missed)
- `Licence:` CC0 (all HDRIs, textures, models).
- `Quotes:`
  - "Our assets are all licensed as CC0, which is effectively Public Domain even in jurisdictions that do not support the Public Domain." (/license)
  - "You can redistribute them, share them around, include them when sharing your own work, or even in a product you sell." (/license)
  - "You do not need to give credit or attribution when using them (although it is appreciated)." (/license)
  - "All content on this website, excluding the CC0 assets themselves, is protected by intellectual property laws." (/license, ToS 4.1 – logos, example renders, texts)
- `(a) public GPL app:` yes – CC0, redistribution allowed in words.
- `(b) assets pack, sold:` yes – "even in a product you sell". They ask (not require) a Patreon donation from those who earn with it.
- `(c) users' commercial outputs:` yes, mesh inside a .glb included.
- `(d) asks:` credit no (appreciated) · share-alike no · no ban on redistribution · AI training: not forbidden – the page names "AI researchers" among welcome users · endorsement not mentioned (their logo and renders are NOT CC0) · likeness not mentioned · the website's ToS forbid "Web scraping or data mining without express permission" (use the API).
- `Can be made Fresing's own:` yes for a reworked item (CC0). The unchanged original stays free for everyone; CC0 keeps trademarks out ("No trademark or patent rights held by Affirmer are waived", CC0 4(a)).
- `Scan of real things or AI-made:` "all made by people, with no generative AI" (llms.txt). Many models are photo scans of real objects; the item pages read do not say scan or modelled.
- `Changed since Nov 2026 or surprising:` a model category "Apparel & Personal Items > Clothing & Footwear > Safety Gear" exists; life jacket, rubber boots, fisherman's hat, lifebuoy show "Released: 5 months ago", the gas mask "4 months ago".
- `Suggested verdict:` **ship in the app · ship in the pack**.
- **PPE / work-clothes models found** (all CC0, pages READ): Life Jacket (PierreB3D, 9K tris) · Rubber Boots (author "L", 35K) · Garden Gloves 01 (Satyaki Mandal, ~7K, released 3 years ago) · Old Gas Mask (Michał Wiśniewski, 19K) · Fishermans Hat (PierreB3D, 10K) · Lifebuoy (Hank Kaamura, 11K). By name only (page not opened): `round_spectacles`, `korean_fire_extinguisher_01`, `medical_box`, `WetFloorSign_01`.
  **No hard hat / safety helmet, no hi-vis vest, no harness, no ear defenders, no safety glasses, no coverall** among the 2,399 page names.
- **Fabric / leather / rubber textures by page name** (licence = the site-wide CC0; pages not opened): `denim_fabric`, `denmin_fabric_02`, `denim_fabric_03`…`06`, `cotton_jersey`, `jersey_melange`, `knitted_fleece`, `polar_fleece`, `terry_cloth`, `waffle_pique_cotton`, `poly_wool_herringbone`, `wool_boucle`, `brown_leather`, `fabric_leather_01`, `fabric_leather_02`, `leather_red_02`, `leather_red_03`, `leather_white`, `rubber_tiles`, `rubberized_track`. No name with "reflect", "hi-vis", "nylon", "canvas", "webbing".

## 6a. ambientCG

- `Source:` ambientCG
- `Pages:`
  - https://docs.ambientcg.com/license/ – READ 10 Dec 2026 (whole page)
  - https://ambientcg.com/list?q=fabric&type=material – fetched, but the list is drawn by script: no asset names in the page (fabric / reflective / rubber list NOT made)
- `Licence:` "Creative Commons CC0 1.0 Universal License" – all assets.
- `Quotes (https://docs.ambientcg.com/license/):`
  - "All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License. This applies to the downloadable asset files and the material preview renders shown for each asset on the site."
  - "You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission."
  - "You can include the raw files in your project, for example a video game."
  - "You don't need to give credit but I would of course appreciate it, if you did it anyways."
- `(a) public GPL app:` yes – CC0, raw files may be included.
- `(b) assets pack, sold:` yes – "distribute … even for commercial purposes"; the page does not single out resale as an assets pack (CC0 does not forbid it).
- `(c) users' commercial outputs:` yes.
- `(d) asks:` credit no (appreciated; suggested text given) · share-alike no · no redistribution ban · AI training not mentioned · endorsement not mentioned · likeness not mentioned.
- `Can be made Fresing's own:` yes for the reworked item (CC0); the original stays free for all.
- `Scan of real things or AI-made:` the docs have a page "Creation Methods" (not read); per asset.
- `Changed since Nov 2026 or surprising:` nothing; no date on the page.
- `Suggested verdict:` **ship in the app · ship in the pack**.

## 6b. ShareTextures

- `Source:` ShareTextures
- `Pages:` https://www.sharetextures.com/p/license, /p/terms – NOT READ – host not allowed.
- `Licence:` not read. **Snippet only – not read, and a warning:** the licence page now says "Custom CC0 (Creative
  Commons Zero) license with specific restrictions" / "a custom license that combines CC0 with specific
  restrictions"; its blog says the CC0 licence "is only valid when the asset is downloaded directly from our
  website"; terms "last updated 10.04.2025". Older pages said plainly "licensed as CC0".
- `(a)`–`(c):` not read. "CC0 with restrictions" is not CC0 – do not treat it as CC0 until the restrictions are read.
- `(d) asks:` not read (the restrictions are exactly the open point – redistribution as assets is the usual one).
- `Can be made Fresing's own:` not read.
- `Scan of real things or AI-made:` not read.
- `Changed since Nov 2026 or surprising:` the "custom CC0" wording (date on the terms: 10.04.2025).
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: no, until read.

## 6c. cgbookcase

- `Source:` cgbookcase
- `Pages:` https://www.cgbookcase.com/license – NOT READ – host not allowed; the search found no snippet of the page itself.
- `Licence:` not read. Third-party pages say CC0 (not the source).
- `(a)`–`(d)`, `own`, `scan`: not read.
- `Suggested verdict:` **not judged (NOT READ)**.

## 7. Sketchfab

- `Source:` Sketchfab
- `Pages (all READ 10 Dec 2026, by curl):`
  - https://sketchfab.com/terms – Terms of Use, "Effective October 27, 2026"
  - https://sketchfab.com/licenses – "License Agreement" (the Standard / Editorial licence text)
  - https://help.sketchfab.com/en/articles/16152217-downloading-3d-models · …/16152215-crediting-users-for-3d-model-downloads · …/16152220-making-your-models-downloadable · …/16152221 and …/16152225 ("Store closed") – all dated October 7, 2026
  - 59 model pages (list at the end); 22 more NOT READ – empty "202" answer twice (rate limit)
  - https://sketchfab.com/search?… with the licence filter – fetched, but the results are loaded by script: no list in the page
- `Licence:` per model, chosen by the uploader: "either a Standard License or a Creative Commons license" – CC BY,
  CC BY-NC, CC BY-ND, CC BY-SA (and their mixes), "CC0 - Public Domain : No Rights Reserved", or Standard (shown on
  model pages as "Free Standard"). "Editorial" exists only in the licence agreement of the (now closed) store.
- `Who runs it:` "KitBash SF Operations LLC. (“Sketchfab,” “we” or “us”)" (Terms, first line; page footer "© 2026, KitBash SF Operations LLC"). The licence agreement page still says "Sketchfab is a division of Epic Games, Inc." (1.9) – the two pages disagree.
- `Quotes:`
  - "Each downloadable model is offered under either a Standard License or a Creative Commons license." … "you need to credit the creator (except for CC0)." (help 16152217)
  - Standard, 2.2(b): you agree not to "sell, license, distribute or otherwise make available the Licensed Material as a stand-alone file (or group of files) or in a way that allows third parties to use, download, extract or access the Licensed Material as a stand-alone file" (https://sketchfab.com/licenses)
  - Terms 15(a): "You shall not collect, aggregate, mine, scrape, or otherwise use NoAI Content (i) in datasets utilized by Generative AI Programs; (ii) in the development of Generative AI Programs; or (iii) as inputs to Generative AI Programs." (https://sketchfab.com/terms)
  - Terms 15(a): "Sketchfab agrees, whether or not your User Content is NoAI Content, that it will not use your User Content or license your User Content to third parties for use (i) in datasets utilized by Generative AI Programs" (same page)
- More, read on the same pages: Standard 2.2(c) forbids distributing a work "so similar to the original Licensed
  Material" or whose "primary value … lies with the Licensed Material itself"; 2.2(i) no false claim to be the
  creator; 2.7 the licensee "shall post terms and conditions on its permitted websites that prohibit … use of the
  Licensed Material as a stand-alone file"; 3.1 "No ownership or copyright in any Licensed Material shall pass to
  Licensee". Editorial (2.3): no "commercial, promotional, endorsement, advertising or merchandising use". Terms
  15(b): content made with generative AI "must" be labelled "CreatedWithAI". Terms 4.2.2: by downloading "you agree
  to adhere to the terms of the license that applies at the time of download". Terms (use rules): no collecting /
  scraping of content "for the purposes of publishing, selling, distributing or otherwise making the content available to others".
  Help: "The Sketchfab Store has closed. Models can no longer be bought or sold on Sketchfab."
- `(a) public GPL app:` CC0 model: yes. CC BY: yes with the credit kept (CC BY 4.0 text). Standard / Free Standard: **no** – 2.2(b), a public repository makes it available as a stand-alone file. NC / ND: no.
- `(b) assets pack, sold:` CC0: yes. CC BY: yes with credit, and no extra terms on the original (CC BY 2(a)(5)(C)). Standard: **no** – 2.2(b) and 2.2(c) (primary value lies with the model). NC / ND: no.
- `(c) users' commercial outputs:` CC0: yes. CC BY: yes; a .glb carrying the mesh must carry the credit. Standard: renders and video yes ("all types of media, for all types of use (whether commercial or non-commercial)"); a 3D web page whose .glb can be taken – no, 2.2(b) "allows third parties to … download, extract". Editorial: no.
- `(d) asks:` credit: CC BY yes, CC0 and Standard no · share-alike: only -SA · no redistribution as assets: Standard yes · AI clause: yes for models tagged NoAI (Terms 15(a)) – the tag is opt-in · endorsement: Editorial only (plus CC BY's own clause) · likeness: uploaders warrant releases (Terms 4.4); Standard 2.6 asks a notice when a depicted person is shown unflatteringly.
- `Can be made Fresing's own:` CC0: yes. CC BY: only the changes – the credit duty stays. Standard: no (3.1).
- `Scan of real things or AI-made:` per model; AI-made models must carry "CreatedWithAI" (seen on 3 candidates); scans say so in title or text.
- `Changed since Nov 2026 or surprising:` **operator is now KitBash SF Operations LLC, Terms effective 27 Oct 2026; the Sketchfab Store is closed (help pages of 7 Oct 2026)** – only free downloads remain; the Standard licence text still speaks of purchases and of Epic.
- `Suggested verdict:` CC0 models → **ship in the app · ship in the pack** (none of the PPE found is CC0); CC BY → **ship in the pack** only with a credits list kept with the item, else user's own download; Free Standard / NC / ND / Editorial → **user's own download only** / no.
- **Key question – a CC0 hard hat or hi-vis vest on Sketchfab?** **None found.** 59 model pages were opened (from the
  tag pages hardhat, hard-hat, safety-helmet, safetyhelmet, hi-vis, safety-boots, life-jacket, earmuffs,
  safety-glasses, safetyglasses, work-gloves, coverall, harness, safety-harness, and from web search). 24 of them
  offer a download: 20 CC Attribution, 2 CC Attribution-NonCommercial, 2 Free Standard, **0 CC0**. Tag pages
  safety-vest, immersion-suit, survival-suit do not exist (404); ppe, lifejacket, workwear, safety-equipment gave an
  empty answer. The site's own CC0 filter could not be used, so this is "none found", not "none exists".

## 8. BlenderKit → now "Blendkit"

- `Source:` Blendkit (formerly BlenderKit)
- `Pages:`
  - https://www.blendkit.com/docs/licenses/ – READ 10 Dec 2026
  - https://www.blendkit.com/docs/licenses/licensing-faq/ – READ 10 Dec 2026
  - https://www.blenderkit.com/docs/licenses/ – only a 301 redirect to the address above
- `Licence:` two, per asset: "Royalty Free" and "CC0 - No Rights Reserved".
- `Quotes:`
  - "Blendkit (formerly BlenderKit) only has 2 available licenses … Both allow you to sell higher-level-derivative works, but royalty free license doesn't allow to re-sell 3D models even if modified." (/docs/licenses/)
  - Royalty Free: "allows commercial use without mentioning the author, but doesn't allow for re-sale of the asset in the same form (eg. a 3D model sold as a 3D model or part of assetpack or game level on a marketplace)." (/docs/licenses/)
  - "Can I sell games made with Blendkit models? Yes, if these can't be extracted by the users in an easy way." (licensing FAQ)
  - "the CC0 license technically allows you to do anything with the assets. We however recommend you to always appreciate the authors … and not to sell them anywhere" (licensing FAQ)
- `(a) public GPL app:` Royalty Free: no – the page speaks only of re-sale, but a model in a public repository is "extracted by the users in an easy way" (FAQ); giving away for free is not addressed in words. CC0: yes.
- `(b) assets pack, sold:` Royalty Free: **no, in words** ("part of assetpack", "even if modified"). CC0: yes (they recommend, not require, not to sell).
- `(c) users' commercial outputs:` renders and animations: yes ("Yes, you can."). A 3D web page with the mesh: Royalty Free – only "if these can't be extracted by the users in an easy way" → a plain .glb: no. CC0: yes.
- `(d) asks:` credit no · share-alike no · no re-sale as model / asset pack (Royalty Free) yes · AI training not mentioned on these two pages · endorsement, likeness not mentioned.
- `Can be made Fresing's own:` Royalty Free: no. CC0: yes.
- `Scan of real things or AI-made:` not stated on these pages.
- `Changed since Nov 2026 or surprising:` the name and address: "Blendkit (formerly BlenderKit)", blenderkit.com redirects. No date on the licence pages (the June 2026 date is from a snippet).
- `Suggested verdict:` Royalty Free → **user's own download only**; CC0 assets → **ship in the app · ship in the pack**.

## 9a. Poly Pizza

- `Source:` Poly Pizza
- `Pages:` https://poly.pizza/ , /about , /search/hard%20hat – NOT READ – the site answers 403 to tools (host allowed in round 2; 3 pages tried).
- `Licence:` per model (third-party guide, snippet only – not read: "mostly CC-BY, some CC0, shown per model").
- PPE search: not possible.
- `Suggested verdict:` **not judged (NOT READ)**.

## 9b. OpenGameArt

- `Source:` OpenGameArt
- `Pages:`
  - https://opengameart.org/content/faq – READ 10 Dec 2026
  - https://opengameart.org/art-search-advanced?keys=… (3D art; "hard hat", "safety helmet", "construction worker", "vest") – READ 10 Dec 2026
- `Licence:` per submission, chosen by the artist from the allowed ones: CC0, CC-BY 3.0 / 4.0, CC-BY-SA 3.0 / 4.0, OGA-BY 3.0 / 4.0, GPL 2.0 / 3.0 (LGPL is listed too). An item may list several: the FAQ has a question on picking one.
- `Quotes (FAQ):`
  - "Yes, you can use any of the art submitted to this site. Even in commercial projects. Just be sure to adhere to the license terms."
  - CC0: "Works released under this license may be copied, modified, distributed, performed or otherwise used in anyway without asking, crediting or notifying the creating artist."
  - OGA-BY: "derivatives of the CC-BY licenses … which removes the restriction against technical measures that prevent redistribution of a work. (eg. DRM)"
  - "We make an effort to verify that PD content is actually in the public domain before we approve it for the archive"
- `(a)` `(b)` `(c):` per item: CC0 yes / yes / yes; CC-BY and OGA-BY yes with credit; CC-BY-SA and GPL items: share-alike – not for the sold pack.
- `(d) asks:` credit: all but CC0 (wanted form: "[asset name]" by [author] licensed [licence]: [url]) · share-alike: -SA and GPL · AI training: not in the FAQ (a forum thread "Anti AI licences?" is open) · endorsement, likeness: not in the FAQ.
- `Can be made Fresing's own:` CC0 items yes; others only the changes.
- `Scan of real things or AI-made:` per item; not stated in the FAQ.
- PPE search (3D art): "hard hat" and "safety helmet" – **no results**; "construction worker" – one unrelated hit (Freeciv units); "vest" – one unrelated hit (butler suit). No PPE here.
- `Suggested verdict:` CC0 items → ship in the app · ship in the pack; **nothing to take for PPE**.

## 10a. Smithsonian Open Access 3D

- `Source:` Smithsonian Open Access
- `Pages:`
  - https://github.com/Smithsonian/OpenAccess and its LICENSE – READ 10 Dec 2026 (the metadata repository: CC0 1.0 Universal, standard text, nothing added)
  - https://www.si.edu/openaccess, /termsofuse, https://3d.si.edu – NOT READ – hosts not allowed
- `Licence:` CC0 1.0 for items marked CC0 (per item). The 3D site's own terms were not read.
- `Quotes:` read: only the CC0 text. **Snippets only – not read** (Open Access FAQ / Terms of Use): "you may use
  Smithsonian Open Access assets designated as CC0 for commercial purposes without any attribution, permission, or
  fee"; "Third-party or legal restrictions may still apply"; the Smithsonian name, logo and trademarks "are not
  included in the open access program".
- `(a)` `(b)` `(c):` for an item marked CC0: yes (snippet + CC0 text); items not marked CC0: no.
- `(d) asks:` credit no · share-alike no · AI not mentioned · **no endorsement / no use of the Smithsonian name or marks: yes** (snippet) · third-party rights may remain.
- `Can be made Fresing's own:` yes for a reworked CC0 item; never "Smithsonian" in its name.
- `Scan of real things or AI-made:` scans of museum objects.
- PPE: none searched on the site (not reachable); museum helmets and space suits exist there, no work PPE known from what I read.
- `Suggested verdict:` **not judged for 3d.si.edu (NOT READ)**; not a PPE source.

## 10b. NASA 3D Resources

- `Source:` NASA 3D Resources
- `Pages:`
  - https://github.com/nasa/NASA-3D-Resources (README, raw) – READ 10 Dec 2026
  - https://www.nasa.gov/nasa-brand-center/images-and-media (the usage guidelines the README points to) – NOT READ – host not allowed
- `Licence:` no named licence; README statement + NASA's media usage guidelines.
- `Quotes:`
  - "These assets are free and without copyright." (README)
  - "Please read the [usage guidelines]" (README → nasa.gov brand centre)
  - **Snippet only – not read** (guidelines): NASA 3D model content "generally are not subject to copyright in the United States"; the insignia is "for Non-Commercial/ Educational Use Only" and may not imply endorsement.
- `(a)` `(b)` `(c):` yes with conditions – no NASA insignia / logotype on the item, nothing that suggests NASA endorses the product (conditions from the unread guidelines).
- `(d) asks:` credit not required in the README · **endorsement / insignia: yes** (snippet) · likeness: the guidelines are known to cover astronauts' images – not read.
- `Can be made Fresing's own:` the README says "without copyright"; "generally … in the United States" (snippet) leaves other countries open – the text does not say.
- `Scan of real things or AI-made:` modelled by NASA centres and named contributors (README table) – some contributors are companies (Ball Aerospace, DigitalSpace): third-party rights not stated.
- PPE: the README shows top folders "3D Models", "3D Printing", "Images and Textures"; no glove / helmet item was looked up.
- `Suggested verdict:` **user's own download only** (guidelines not read; no PPE need).

## 11. Thingiverse / Printables

- `Source:` Thingiverse, Printables
- `Pages:` https://www.thingiverse.com/, https://www.printables.com/ – NOT READ – hosts not allowed.
- `Licence:` per model, chosen by the uploader (CC family incl. CC0 / public domain; Printables also has its own non-CC licences) – not read.
- CC0 hard hat? **Snippet only – not read:** hard-hat pages exist on Printables (e.g. /model/302805 "Construction Hat /
  Hard Hat", imported from Thingiverse; /model/1226366 keychain hardhat; /model/1532645 for a brick figure) but no
  snippet shows the licence; **none confirmed CC0**. They are print models (thick shells, toy scale) anyway.
- `Suggested verdict:` **not judged (NOT READ)**; not worth a second pass for PPE.

## 12a. Fab (Epic) – Standard licence

- `Source:` Fab
- `Pages:`
  - https://www.fab.com/eula and ?lang=en – READ 10 Dec 2026: only the **summary** is in the page ("not legally binding"); the full EULA text is loaded by script and was NOT READ
  - https://www.unrealengine.com/eula/content – NOT READ – 403
- `Licence:` "Fab Standard License" (plus CC BY for some listings: "governed by the terms of the Creative Commons license"). Fab offers no CC0.
- `Quotes (summary, https://www.fab.com/eula):`
  - "You may not: Resell or redistribute the asset for free on a standalone basis or allow others to do the same"
  - "Share the asset (directly, via a private repository or in the Project) with your collaborators that are working on the Project with you"
  - "Commercially distribute your Projects with the Fab assets incorporated into it"
  - "This summary of license terms is for your convenience only and is not legally binding."
- `(a) public GPL app:` no – a public repository gives the asset to everyone "for free on a standalone basis"; sharing is allowed only "via a private repository" with collaborators.
- `(b) assets pack, sold:` no – an assets pack is the asset resold / redistributed standalone (the summary says nothing about "even when modified"; the full EULA was not read).
- `(c) users' commercial outputs:` renders and video yes ("Use the assets commercially"); a 3D web page whose .glb lets a visitor take the mesh – the summary does not say; "allow others to do the same" points to no.
- `(d) asks:` credit no ("You are not required to give credit") · share-alike no · no standalone redistribution **yes** · AI clause: not in the summary (snippet: the full EULA forbids using "NoAI" content for generative-AI datasets / training) · endorsement, likeness: not in the summary.
- `Can be made Fresing's own:` no.
- `Scan of real things or AI-made:` per listing (Fab has a CreatedWithAI tag – snippet).
- `Changed since Nov 2026 or surprising:` no date on the summary.
- `Suggested verdict:` **user's own download only**.

## 12b. TurboSquid

- `Source:` TurboSquid (Shutterstock)
- `Pages:` https://www.turbosquid.com/licensing, help article "Royalty Free License", blog.turbosquid.com – NOT READ – hosts not allowed.
- `Licence:` "TurboSquid 3D Model License" / Royalty Free – not read.
- `Quotes:` none read. **Snippet only – not read:** use inside "Creations" allowed; the buyer stays responsible for
  what a recipient does with a shared asset; use in machine-learning programs or AI-generated content needs prior authorisation; free models carry the same licence.
- `(a)` no (expected; not read) · `(b)` no (expected; not read) · `(c)` renders yes (snippet); a .glb with the mesh – the licence is known to have rules for "extractable" models; not read.
- `(d) asks:` AI clause yes (snippet); rest not read.
- `Can be made Fresing's own:` no.
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: user's own download only.

## 12c. CGTrader

- `Source:` CGTrader
- `Pages:` https://help.cgtrader.com/hc/en-us/articles/360015124437-Royalty-Free-License, https://www.cgtrader.com/pages/terms-and-conditions – NOT READ – hosts not allowed.
- `Licence:` Royalty Free License (also Editorial, Custom) – not read.
- `Quotes:` none read. **Snippet only – not read:** the buyer "cannot resell" the model in its digital form; rendered
  still or moving images are allowed, also resold in film / broadcast / stock photography.
- `(a)` no (expected) · `(b)` no (expected) · `(c)` renders / video yes (snippet); a .glb with the mesh not seen.
- `Can be made Fresing's own:` no.
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: user's own download only.

## 13. AI model generators (Meshy, Tripo, Rodin)

- `Source:` Meshy · Tripo · Rodin (Hyper3D)
- `Pages:` https://www.meshy.ai/terms-of-use, https://help.meshy.ai/…, https://www.tripo3d.ai/…, https://hyper3d.ai/… – all NOT READ – hosts not allowed.
- `Licence:` not read. **Snippets only – not read:**
  - **Meshy** (help centre + pricing docs): free plan output "licensed under CC BY 4.0" – commercial use allowed with credit to Meshy, models are public; paid plans: subscribers "own all assets they create", private, no credit. ToS "last updated March 7, 2026" (clause not seen).
  - **Tripo** (third-party guide quoting Terms "last updated July 11, 2025"): Tripo "retains all rights in the inputs and outputs of Free Users"; paid users "generally have all rights". Free = non-commercial, public.
  - **Rodin / Hyper3D:** free-tier rights not stated on the pricing page (guides); "any use" from the Creator plan up.
- `(a)` `(b)` `(c):` not read. From the snippets: a paid-plan output would be the user's to ship anywhere; a Meshy free output is CC BY (credit Meshy, see CC BY rows above); a Tripo free output: no.
- `(d) asks:` Meshy free: credit yes; rest not read. None of the snippets says whether an AI-made mesh has any copyright at all, or what the generator was trained on.
- `Can be made Fresing's own:` paid plans: per snippets yes; whether such an output can be protected at all – the texts (as far as seen) do not say.
- `Scan of real things or AI-made:` AI-made by definition.
- `Changed since Nov 2026 or surprising:` Meshy's and Tripo's galleries now show public models labelled "CC0" /
  free download (search hits: meshy.ai/tags/safetygear, a "T-Pose Construction Worker" post whose metadata says
  CC0; studio.tripo3d.ai gallery "7100 Construction Worker 3D Models") – AI-made, licence not read, and at odds with "free outputs are CC BY" – read before use.
- `Suggested verdict:` **not judged (NOT READ)**. Provisional: not in app or pack until the terms are read; a paid plan is the only route the snippets support.

## 14. Other sources for CC0 PPE / work clothes / hands / gloves

### 14a. MakeHuman / MPFB (Blender extension) – bundled assets

- `Source:` MakeHuman and MPFB2
- `Pages:`
  - https://raw.githubusercontent.com/makehumancommunity/makehuman/master/LICENSE.md – READ 10 Dec 2026
  - https://raw.githubusercontent.com/makehumancommunity/mpfb2/master/LICENSE.md and LICENSE.ASSETS.md – READ 10 Dec 2026
  - https://static.makehumancommunity.org/assets/assetpacks.html (asset packs, community clothes) – NOT READ – host not allowed
- `Licence:` code AGPL (MakeHuman) / GPLv3 (MPFB); **bundled assets CC0 1.0 Universal**.
- `Quotes:`
  - "The assets are defined as any data contributing to the output from MPFB. This includes: The base mesh and proxies … Textures … Clothes (any MHCLO-based asset) … Rigs, poses and expressions" (mpfb2 LICENSE.md)
  - "These assets have been released under CC0 1.0 Universal." (both)
  - "the MakeHuman team makes no claim whatsoever over output such as: Exports to files (FBX, OBJ, DAE, MHX2...) … Renderings" (mpfb2)
  - "If you use a third part asset, such as one downloaded from the asset repositories, it is your own responsibility to make sure you abide by its specific license." (makehuman LICENSE.md)
- `(a)` yes (bundled assets, CC0) · `(b)` yes (bundled assets) · `(c)` yes.
- `(d) asks:` credit no · share-alike no (for assets; the code is GPL / AGPL – do not copy code into the pack) · AI not mentioned · endorsement not mentioned.
- `Can be made Fresing's own:` yes for reworked bundled assets (body, hands, rigs, bundled clothes). Community clothes: per item (CC0 or CC BY) – not read.
- `Scan of real things or AI-made:` modelled; no likeness of a real person stated.
- `Changed since Nov 2026 or surprising:` snippet: the community site shows "Community services shut down" / moving to Discord – asset repositories may move.
- `Suggested verdict:` **ship in the app · ship in the pack** (bundled CC0 assets: hands, body, basic clothes, shoes). Work PPE among the community clothes: none found by search; not read.

### 14b. Kenney · Quaternius · KayKit (low-poly CC0 packs)

- `Pages:` kenney.nl, quaternius.com, kaylousberg.itch.io – NOT READ – hosts not allowed.
- **Snippet only – not read:** all three publish packs as CC0, no credit needed (KayKit adds a request not to resell
  unmodified copies). No hard-hat worker found by search. Style is toy-like low-poly – props for scale at most.
- `Suggested verdict:` **not judged (NOT READ)**.

### 14c. "CC0" hits of unknown origin (treat with suspicion)

- https://womp.com/assets/safety-helmet-lz81hs8vks/ – "Safety Helmet", snippet says CC0 – NOT READ; maker and method unknown.
- https://grab3d.com/models/characters/construction-worker/ – "Construction Worker: Free Rigged 3D Model (CC0)", hard hat + orange vest – NOT READ; maker and method unknown (looks like an AI-model site).
- https://www.meshy.ai/posts/t-pose-construction-worker-rig-ready-character-01a0c2e4-c860-74e0-9465-afc1e5ed28dc – metadata says CC0 – NOT READ; AI-made.
- `Suggested verdict:` **no** until the page, the maker and the method are read; a "CC0" label on an AI-made or re-uploaded model proves nothing about where the shape came from.

---

## Creative Commons texts read (creativecommons.org, 10 Dec 2026) – what the CC rows above rest on

- CC0 1.0, 4(a): "No trademark or patent rights held by Affirmer are waived, abandoned, surrendered, licensed or otherwise affected by this document."
- CC0 1.0, 4(c): "Affirmer disclaims responsibility for clearing rights of other persons that may apply to the Work or any use thereof" (so a CC0 scan of a branded helmet does not clear the brand, and CC0 on a model someone else made clears nothing).
- CC BY 4.0, 2(a)(6): "Nothing in this Public License constitutes or may be construed as permission to assert or imply that You are … connected with, or sponsored, endorsed, or granted official status by, the Licensor".
- CC BY 4.0, 2(b)(1): "Moral rights … are not licensed under this Public License, nor are publicity, privacy, and/or other similar personality rights".
- Neither text mentions AI or machine-learning training.

---

## PPE candidates found

Format: item · URL · author · licence as shown on its own page · triangles · scan / AI / modelled · READ or NOT READ.
For every "NOT READ" line the licence is what a **search snippet** showed – the model page itself was not reachable.

**Poly Haven (pages READ 10 Dec 2026)**
- Life jacket · https://polyhaven.com/a/life_jacket · PierreB3D · CC0 · 9K · not stated (site: made by people, no AI) · READ
- Rubber boots · https://polyhaven.com/a/rubber_boots · "L" · CC0 · 35K · not stated · READ
- Garden / work gloves · https://polyhaven.com/a/garden_gloves_01 · Satyaki Mandal · CC0 · ~7K · not stated · READ
- Old gas mask · https://polyhaven.com/a/old_gas_mask · Michał Wiśniewski · CC0 · 19K · not stated · READ
- Fisherman's hat · https://polyhaven.com/a/fishermans_hat · PierreB3D · CC0 · 10K · not stated · READ
- Lifebuoy · https://polyhaven.com/a/lifebuoy · Hank Kaamura · CC0 · 11K · not stated · READ

**Sketchfab – model pages READ 10 Dec 2026 that offer a download (24; none is CC0)**
- Bulldog Construction Manager - Rigged Character · https://sketchfab.com/3d-models/bulldog-construction-manager-rigged-character-21ab02f138e242978a8d7090105c829b · SouthWake_Coresto (@SouthWake_) · CC Attribution · 8.1k · not stated · READ
- Construction Worker · https://sketchfab.com/3d-models/construction-worker-ec3c8d6bab6841648dd10259c8708a08 · saurabh.buradkar7 · Free Standard · 816 · not stated · READ
- Construction Worker in High-Visibility Vest · https://sketchfab.com/3d-models/construction-worker-in-high-visibility-vest-5330ec123bcd440292197b7b89f5453a · restore50 · CC Attribution · 302.7k · AI-made (CreatedWithAI tag) · READ
- Construction Worker in Orange Safety Vest · https://sketchfab.com/3d-models/construction-worker-in-orange-safety-vest-1a97c94b13114a1cac814e063da45399 · restore50 · CC Attribution · 239.7k · AI-made (CreatedWithAI tag) · READ
- Construction Worker in Training · https://sketchfab.com/3d-models/construction-worker-in-training-428d8fc1ddff4e6facdd8c60bf90f246 · restore50 · CC Attribution · 323.1k · AI-made (CreatedWithAI tag) · READ
- Hard hat · https://sketchfab.com/3d-models/hard-hat-a1328e74b0f44b4284af05eb2aa5cfb6 · Naira (@naira001) · CC Attribution · 2.8k · not stated · READ
- Hard Hat (Large Crown) · https://sketchfab.com/3d-models/hard-hat-large-crown-0b2c9268652246dd9639ccf2cec10a1c · abdillaamy · CC Attribution · 3.6k · not stated · READ
- Industrial Helmet / Climbing Helmet · https://sketchfab.com/3d-models/industrial-helmet-climbing-helmet-d4b0738c10fc4b6a9ccfaaffdedbf52c · Mayday Academy (@Mayday-Academy) · CC Attribution · 17.2k · not stated · READ
- Rescue Stretcher Harness | Fire Fighters · https://sketchfab.com/3d-models/rescue-stretcher-harness-fire-fighters-35b221bd9e674882876a45b08d047b04 · Aadarsh Upadhyay (@aadarshupadhyay) · CC Attribution · 145.1k · not stated · READ
- Safety Helmet - 3D Asset · https://sketchfab.com/3d-models/safety-helmet-3d-asset-f91ddc8e1e334324ba9b0f9e87e3c12c · themaayur · Free Standard · 5.8k · not stated · NoAI tag · READ
- Safety Helmet · https://sketchfab.com/3d-models/safety-helmet-aa3542a0f84542919f871319df86c4a9 · Onur (@onurpearl) · CC Attribution · 72.3k · not stated · READ
- Safety Helmet · https://sketchfab.com/3d-models/safety-helmet-f9c17905f17a45d885442ebace25a66f · Hovo Muradyan (@muradyanhovo1117) · CC Attribution · 2.4k · not stated · READ
- Safety Helmet · https://sketchfab.com/3d-models/safety-helmet-17725e7ba38d4e4fadde777f4a9ba930 · jura (@ant_jura) · CC Attribution · 4.5k · not stated · READ
- hard-hat · https://sketchfab.com/3d-models/hard-hat-96b56289116a4cf889ef4ee176fd4c53 · Mylom · CC Attribution · 562 · not stated · READ
- hard-hat · https://sketchfab.com/3d-models/hard-hat-8ac8e6656cda48d6b040096dfcbd57f6 · Mylom · CC Attribution · 2.8k · not stated · READ
- Hard Hat · https://sketchfab.com/3d-models/hard-hat-880b24a55f9448138d812ad87b2c1bbd · sean (@seana5) · CC Attribution · 6.2k · not stated · READ
- Construction helmet · https://sketchfab.com/3d-models/construction-helmet-47a4490dc6024782a057e529a266dba0 · pavanahirrao · CC Attribution · 36k · not stated · READ
- High visibilty vest 1 · https://sketchfab.com/3d-models/high-visibilty-vest-1-5a75d007bcb64ad29a326669d67a30dc · Issa (@holdmydrink) · CC Attribution · 4.4k · not stated · READ
- Realityscan - Safety boots · https://sketchfab.com/3d-models/realityscan-safety-boots-8ddebecd37df4c25beae9aabe33cae5b · brian-aa · CC Attribution-NonCommercial · 88.1k · scan · READ
- Steel-toed boots 3D Model · https://sketchfab.com/3d-models/steel-toed-boots-3d-model-eea45a3da1584fc6be256818344b1dbd · ℜ𝔢𝔞𝔩 𝔖𝔩𝔦𝔪 𝔖𝔥𝔞𝔡𝔶 (@real_slimshady) · CC Attribution · 50.3k · not stated · READ
- work gloves · https://sketchfab.com/3d-models/work-gloves-991e775b6b5b4fdab682af56d08bb119 · Aleksandr Sagidullin (@jintrim3) · CC Attribution · 14.4k · not stated · READ
- Safety Shoes .::RAWscan::. NO TEXTURE · https://sketchfab.com/3d-models/safety-shoes-rawscan-no-texture-4c1dcf8b965f4805844d15b137150d15 · Andrea Spognetta (Spogna) (@spogna) · CC Attribution-NonCommercial · 17.2M · scan · READ
- Life Vest / Life Jacket (low poly) · https://sketchfab.com/3d-models/life-vest-life-jacket-low-poly-f1e8b0bb85dd4abe866e2c8de7a91e95 · Akimkhan · CC Attribution · 2.3k · not stated · READ
- Life Vest / Life Jacket · https://sketchfab.com/3d-models/life-vest-life-jacket-8481ac383f5348529d366c99cf86ab8e · DPMA (@DanTronMcTronDan) · CC Attribution · 21.2k · not stated · READ

Read as well, **no download offered** (35 pages – view only, no licence shown): Cartoon construction worker; Construction Foreman Outfit; Ear Muff; Ear Muffs; EarMuffs; Earmuffs; Goggles; Hard Hat; Hard Hat Construction; Helmet; Helmet $20; Industrial Boots; KGHM Miner’s Helmet, Model for 3D USB Drive; Man in Hazmat Suit 1 - Rigged; Man in Overall 1 - Rigged; Man in Overall 2 - Rigged; Miner's Helmet - low poly; Safety Earmuffs; Safety Glasses; Safety Glasses – 3D Scan textured; Safety Harness; Safety Helmet; Safety Helmet 2; Safety Shoes; Woman in Hazmat Suit 1 - Rigged; Woman in Overall Outfit 2 - Rigged; Worker Carries a Bag on His Shoulder; [Game-Ready] Earmuffs; _ Worker_in_full_PPE__0930214931_texture_fbx; earmuff💮📷.

**Sketchfab – NOT READ** (empty "202" answer twice; licence from a search snippet only, where one was seen):
- https://sketchfab.com/3d-models/garden-gloves-game-assets-dd1858df40274d86a1b5f6d7e6c9c29c · NOT READ
- https://sketchfab.com/3d-models/hard-hat-scan-medpoly-10edb2bd02444f3a8a3067b9da7ac2d5 · NOT READ
- https://sketchfab.com/3d-models/irish-setter-by-red-wing-leather-boot-f70c1b9728504f5fa46a40165cbe745c · NOT READ
- https://sketchfab.com/3d-models/miner-helmet-6b607fb9f54c49a0b5f78adff4b3aaa0 · NOT READ
- https://sketchfab.com/3d-models/mining-helmet-ad4be70b16fc46b199174f241dbf2fba · NOT READ
- https://sketchfab.com/3d-models/pointing-construction-worker-823c6c3f35574543b5efa715ce469b5c · NOT READ
- https://sketchfab.com/3d-models/safety-glasses-pyramex-f7d8beea78484e509fc04bdcbfe149ad · NOT READ
- https://sketchfab.com/3d-models/safety-helmet-f0fe125b7b8d4bf6b099c8d7f70e5ac5 · NOT READ
- https://sketchfab.com/3d-models/safety-helmet-low-poly-1-02f570fa37014c3fb582aa2d25a7d34f · NOT READ
- https://sketchfab.com/3d-models/worn-leather-work-gloves-game-ready-13c45136b3ab4dc0be954efdc2d19205 · NOT READ
- https://sketchfab.com/3d-models/yellow-hardhat-9f7b47f1474947aebad8863eb12c1d93 · NOT READ
- https://sketchfab.com/3d-models/safety-helmet-58fa0ea90a4649e1a42ba285de0a053f · NOT READ
- https://sketchfab.com/3d-models/miners-helmetsafety-helmet-5d3a82aa27af4e9eb61baa90627be346 · NOT READ
- https://sketchfab.com/3d-models/safety-helmet-16a7921e62f44fb1b6e6f4796fbb829a · NOT READ
- https://sketchfab.com/3d-models/high-visibility-safety-vest-e3bd8246dc4745f7af42cba9988ebea7 · NOT READ
- https://sketchfab.com/3d-models/safety-vest-ba34bca6f6a94e36a4c131528d0928c9 · NOT READ
- https://sketchfab.com/3d-models/construction-worker-in-safety-vest-0ee4e54dc78b45f9bb7e26fb0d000f7e · NOT READ
- https://sketchfab.com/3d-models/work-boot-48bbfc1990c7448187d188afbe9bda42 · NOT READ
- https://sketchfab.com/3d-models/worn-work-boot-3a6447657c2e4c7482446c89dbc5323d · NOT READ
- https://sketchfab.com/3d-models/life-jacket-98481565dd9e42f1af2d134a84f512f3 · NOT READ
- https://sketchfab.com/3d-models/safety-harness-3087d394c40940ce973ecbaa50a4ec7d · NOT READ
- https://sketchfab.com/3d-models/ww2-headwear-cc0-7092309d3b0d4ca6bcd4bfeec9640e29 · NOT READ
Snippet-only licences for some of these: Safety helmet (3Dji) CC Attribution · Miner's helmet (Stephen) CC Attribution ·
High-visibility safety vest (Dom_vx) CC Attribution, AI-made with Rodin · Safety Vest (saurabh.buradkar7) Free Standard ·
Construction Worker in Safety Vest (Nitoktris) CC Attribution · Work Boot (csheffield) CC BY-NC · Worn Work Boot
(itsskud) CC BY-NC-SA · LIFE JACKET (tomian) CC BY-NC · WW2 headwear (britdawgmasterfunk) "CC0", military helmets.
**No immersion / survival suit and no fall-arrest harness with lanyard was found with a download; ear defenders,
safety glasses and coveralls only as view-only or unread pages.**

**Elsewhere (all NOT READ – snippet only)**
- Safety Helmet · https://womp.com/assets/safety-helmet-lz81hs8vks/ · unknown · "CC0" · – · unknown · NOT READ
- Construction worker (hard hat + vest, rigged) · https://grab3d.com/models/characters/construction-worker/ · unknown · "CC0" · – · unknown, possibly AI · NOT READ
- T-pose construction worker · https://www.meshy.ai/posts/t-pose-construction-worker-rig-ready-character-01a0c2e4-c860-74e0-9465-afc1e5ed28dc · a Meshy user · "CC0" in page metadata · – · **AI-made** · NOT READ
- Construction hat / hard hat (print model) · https://www.printables.com/model/302805-3dtakotuesday-construction-hat-hard-hat · – · licence not shown · – · modelled for printing · NOT READ
- helmet 2 / bucket helmet (not hard hats) · https://opengameart.org/content/helmet-2 · https://opengameart.org/content/bucket-helmet · – · CC0 per snippet · – · modelled · NOT READ (item pages not opened: not PPE)

**Answer to the key question:** no CC0 hard hat and no CC0 hi-vis vest was found. Poly Haven (read) has neither.
On Sketchfab 59 candidate pages were opened in round 2: every downloadable hard hat, vest, boot, glove and life
jacket is CC Attribution, CC Attribution-NonCommercial or Free Standard – same result as study 0303. Sketchfab's own
CC0 filter could not be used, so this is "none found", not "none exists". OpenGameArt has no PPE. The three "CC0"
hard-hat hits elsewhere (Womp, grab3d, a Meshy post) are of unknown or AI origin and unread.

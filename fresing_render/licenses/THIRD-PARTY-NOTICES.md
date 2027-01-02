# Third-party notices

Fresing Render itself is free software under **GPL-3.0-or-later** (`LICENSE`), © 2026 Fresing. It uses and ships parts
that others made, under their own licences. This file lists them: what, which version, where it is, which licence,
where it comes from, and the credit line it asks for. Written 18 Nov 2026 (task 0205) for version 0.2.158; every
licence was looked at at its source (the project's own licence file or the package's own metadata) unless a line says
"not checked".

Short: **the app's own code is GPL-3.0-or-later; every library below is under a licence that allows this use.** The
licence texts – Fresing Render's own and those of the libraries inside the OpenCascade package – ship with every install
since 0.2.162 (task 0206): `licenses\` in the install folder and inside the extension.

## The Fresing name and logo (owner to check – a lawyer may word it)

The GPL covers the **software**. The **Fresing name, the Fresing and Fresing Render logos and icons**
(`fresing_render/brand/`, `site/brand/`, `app_template/fresing_render/splash.png`) are Fresing's brand, **not** licensed
for other products. A fork or a changed copy that you give to others must use its own name and its own logo.
Fresing's own pictures, videos and 3D pages on the landing page (`site/media/`, other than the credited third-party
models below) are Fresing's too: all rights reserved unless the owner says otherwise.

## 1. Downloaded by the installer (not in our zip)

| What | Version | Where | Licence | Source | Credit |
| --- | --- | --- | --- | --- | --- |
| **Blender** (the program the app runs in; Cycles, Python, its own libraries) | 5.2.3 LTS, Windows x64 portable | `%LOCALAPPDATA%\FresingRender\blender-5.2.3-windows-x64\` – downloaded by `Install.bat` from `download.blender.org`, SHA-256 checked | **GPL-3.0-or-later** (© Blender Foundation); its own third-party list: `license\license.md` and `copyright.txt` in its folder | https://www.blender.org – https://download.blender.org/release/Blender5.2/ | "Blender" is a trademark of the Blender Foundation; Fresing Render is not made or endorsed by it |

Blender's `license\` folder (the GPL text, `license.md`, `licenses.json`, the licence texts of its libraries) and
`copyright.txt` come with the Blender zip that the installer unpacks as it is (checked on the Linux build of the same
version; the Windows zip has the same layout – checked on Windows by the Windows install test since task 0206, and
linked from the app: Fresing > About Fresing Render).

## 2. Inside the extension zip (`fresing_render-<version>.zip`, and so inside the installer zip)

### 2.1 Python packages (wheels, `tools/build_release.py`)

| What | Version | Licence | Source | Where on the PC |
| --- | --- | --- | --- | --- |
| **cadquery-ocp-novtk** ("OCP": Python bindings of OpenCascade, with OpenCascade's own libraries `TK*.dll` inside) | 8.0.1.1.0 (OCCT 8.0.1, no VTK) | bindings: **Apache-2.0** (package metadata; CadQuery/OCP `LICENSE`); the OpenCascade libraries: **LGPL-2.1 with the "Open CASCADE exception 1.0"** (OCCT's `LICENSE_LGPL_21.txt`, `OCCT_LGPL_EXCEPTION.txt`) | https://pypi.org/project/cadquery-ocp-novtk/ – https://github.com/CadQuery/OCP – https://github.com/Open-Cascade-SAS/OCCT | the extension's `wheels/` folder in the zip; unpacked into Blender's extension site-packages (`cadquery_ocp_novtk.libs\` next to `OCP\`) |
| **cadquery-ocp-proxy** | 8.0.1.1.0 | Apache-2.0 (package metadata) | https://pypi.org/project/cadquery-ocp-proxy/ | as above |
| **manifold3d** (mesh booleans for milling) | 3.5.4 | **Apache-2.0** (`LICENSE` and `AUTHORS` inside the wheel's `dist-info`); © 2022–2026 the Manifold authors, Google LLC | https://github.com/elalish/manifold | as above; its `LICENSE` stays inside the installed package |
| the Microsoft Visual C++ runtime libraries (`msvcp140*.dll`, `vcomp140*.dll`) inside the two wheels above | – | Microsoft's redistribution terms for the Visual C++ runtime | https://learn.microsoft.com/cpp/windows/redistributing-visual-cpp-files | inside the wheels (put there by their makers) |
| **pypdfium2** (a page of a PDF as a floor plan, task 0619; Python bindings with PDFium's own library `pdfium.dll` inside) | 5.15.2 (PDFium 159.0.8149.0, built by pdfium-binaries) | pypdfium2: **Apache-2.0 or BSD-3-Clause** (our choice: BSD-3-Clause); **PDFium**: BSD-3-Clause (© 2014 The PDFium Authors); the PDFium build by **pdfium-binaries**: MIT (© 2014–2026 Benoit Blanchon) – checked at the source on 10 Dec 2026: pypdfium2's `README.md` (Licensing), `REUSE.toml` and `LICENSES/`, its `BUILD_LICENSES/` (byte for byte the texts in the wheel's `dist-info/licenses/`, line endings apart), pdfium-binaries' `LICENSE` | https://pypi.org/project/pypdfium2/ – https://github.com/pypdfium2-team/pypdfium2 – https://pdfium.googlesource.com/pdfium/ – https://github.com/bblanchon/pdfium-binaries | as above; its licence texts stay inside the installed package (`pypdfium2-5.15.2.dist-info/licenses/`) |

LGPL notes for OpenCascade: the libraries are separate `.dll` files next to the bindings, not linked into a program of
ours, so a user can replace them; the source is at the OCCT address above, version tag matching 8.0.1.

The OCP bindings include **pybind11** (BSD-3-Clause, https://github.com/pybind/pybind11). OCCT's glTF
library includes **RapidJSON** (MIT, https://github.com/Tencent/rapidjson). These components are compiled
into the binaries. The OCP attribution and both licence texts are in `licenses/third-party/`.
The [wheel maker's licensing notes](https://pypi.org/project/cadquery-ocp-novtk/8.0.1.2.0/#licensing)
describe the separate terms for the bindings and the bundled libraries.

**Libraries that the OpenCascade wheel brings along** (the wheel's maker bundles them; the wheel itself carries **no
licence texts** for them – listed from its file names; their licences are those of their own projects and are not
checked file by file here): Imath and OpenEXR / OpenEXRCore (BSD-3-Clause), FreeType (FreeType Licence or GPL-2.0),
libpng (libpng-2.0), libjpeg (IJG / BSD-style), libtiff (libtiff), libwebp / libsharpyuv (BSD-3-Clause), Lerc
(Apache-2.0), OpenJPEG `openjp2` (BSD-2-Clause), OpenJPH (BSD-2-Clause), Little CMS `lcms2` (MIT), xz `liblzma`
(0BSD / public domain), libdeflate (MIT), zlib (Zlib), zstd (BSD-3-Clause or GPL-2.0, our choice: BSD), **FreeImage**
(FreeImage Public License or GPL-2.0 / GPL-3.0 – used under the GPL-3.0 option, compatible with this app), **LibRaw**
(LGPL-2.1 or CDDL-1.0). The Linux build of the same wheel (used only in the tests) lists the same family
(`auditwheel` SBOM inside it). Their licence texts ship since 0.2.162 (task 0206): `licenses/third-party/` inside the
extension and the install folder (`SOURCES.txt` there says where each came from).

**Libraries inside PDFium's `pdfium.dll`** (pypdfium2's wheel, task 0619; their licence texts ship inside the wheel's
`dist-info/licenses/BUILD_LICENSES/`, as pypdfium2's README asks of a binary distribution): abseil (Apache-2.0), Anti-Grain
Geometry 2.3 (AGG licence: permissive), dragonbox (Apache-2.0 with LLVM exception or Boost-1.0), fast_float (MIT /
Apache-2.0 / Boost-1.0), FreeType (FreeType Licence), HarfBuzz (MIT-style "Old MIT"), Highway (Apache-2.0 or BSD-3-Clause),
ICU (Unicode licence), Little CMS (MIT), libjpeg-turbo (IJG + BSD-3-Clause), OpenJPEG (BSD-2-Clause), libpng (libpng-2.0),
libtiff (libtiff), simdutf (Apache-2.0 or MIT), zlib (Zlib), LLVM libc (Apache-2.0 with LLVM exception) – all permissive,
compatible with GPL-3.0. Never **PyMuPDF** (AGPL-3.0; owner's pick pdf=yes, study 0571).

### 2.2 The web viewer (`fresing_render/web/`, written into every Web 3D page the app makes)

| What | Version | Licence | Source | Where |
| --- | --- | --- | --- | --- |
| **three.js** with OrbitControls, GLTFLoader, Sky, HDRLoader (bundled as `three-viewer.min.js`) | r180 (npm three 0.180.0) | MIT, © 2010-2025 three.js authors | https://threejs.org – https://github.com/mrdoob/three.js | `fresing_render/web/three-viewer.min.js`; licence text `web/LICENSE-three.txt` |
| **meshoptimizer** decoder (inside `three-viewer.min.js`) | as in three.js r180 | MIT, © 2016-2026 Arseny Kapoulkine | https://github.com/zeux/meshoptimizer | inside the bundle; its licence text ships as `licenses/third-party/meshoptimizer-MIT.txt` (since 0.2.162, task 0206) |
| **model-viewer** (`model-viewer-umd.min.js`, used by the landing page's bare `.glb` view; not by the app's exports since task 0134) | 4.4.0 | Apache-2.0, © Google LLC; inside it **three.js** (MIT, © 2010-2026 three.js authors) and **lit** (BSD-3-Clause, © Google LLC), with their `@license` notes kept in the file | https://modelviewer.dev – https://github.com/google/model-viewer | `fresing_render/web/model-viewer-umd.min.js`; licence text `web/LICENSE-model-viewer.txt` |

`fresing_render/web/fr_*.js` are Fresing's own. Nothing is loaded from the internet by these pages.

### 2.3 Fresing's own, inside the zip

All other code, the test models in `fresing_render/data/` (made by the makers in `tools/`: invented machines, written by
Fresing Render's own test-model makers; the glTF and OBJ test files say "Fresing test models (invented), CC BY 4.0"),
the built-in crane classes (`data/lifting/`, invented classes), `data/sample-house.hpscene` (a made-up house from
`Fresing-nl/house-scene-format`), the user guide (built from `docs/guide/` with the Python package `markdown`,
BSD-3-Clause – only its output is shipped) and the brand files (see the brand note above).

**The Toolbox format's reference code** (task 0217, tag `v0.2` since task 0437): `fresing_render/core/tbf/` holds `names.py`, `detect.py` and
`types.json` of https://github.com/Fresing-nl/toolbox-format, tag `v0.2` (MIT, © 2026 Fresing – checked in that
repository's `LICENSE` at the tag), byte for byte but one marked line; the MIT notice is in `core/tbf/__init__.py`.
A copy of the whole tag (text, schemas, checker, made-up samples) is in `tests/data/toolbox/tbf-v0.2/` (repository only).

**Font metrics in the PDF writer** (task 0412): `fresing_render/core/pdf.py` holds the character widths of the PDF
standard fonts Helvetica and Helvetica-Bold (Adobe's Core 14 font metrics, 95 + 17 numbers per font) so that the lift
plan's tables wrap their words; no font is embedded – every PDF reader has these two. The numbers were typed in and
checked against the copy in ReportLab 5.1.2 (BSD licence; `reportlab/pdfbase/_fontdata_widths_helvetica*.py`) on
29 Nov 2026; Adobe's own AFM files were not reachable from the work machine (see "Needs the owner").

**Average tides of the Dutch coast** (task 0873b): the table in `fresing_render/core/place_nl.py` (33 gauges: mean, low and
high water of 2011, and where they stand) holds numbers from D. Dillingh, *Kenmerkende waarden Kustwateren en Grote Rivieren*,
Deltares for Rijkswaterstaat, 2013, published at https://open.rijkswaterstaat.nl (read there on 23 Dec 2026). No text or
picture of it is used. Heights of land and sea bed are not shipped.

**The Netherlands' border on land** (task 0863f): `fresing_render/data/nl_border.json` is the outline of the country from
**Kadaster / PDOK, Bestuurlijke Gebieden** (`Landgebied`), licensed under **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/;
read on 30 Dec 2026 at https://data.overheid.nl and in the service `service.pdok.nl/kadaster/bestuurlijkegebieden`). **Changed by
Fresing:** only the border on land and the parts of Baarle, simplified to 60 m. It only tells the app on which side a place
lies. Nothing of the heights, the photo from above or the roofs of a real place is shipped: they come from their makers'
servers when the user asks for a place, with their credit.

**Sizes of flanges and pipe fittings** (task 0859e): numbers in `fresing_render/core/parts/pipes.py` and `fittings.py` come from the tables of
**Huabo Pipe Industry Co., Ltd.** (https://hbpipe.com/flcad/), © 2026, licensed under **CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/) – https://github.com/xhwang070-lang/stainless-flange-fitting-standards-cad, commit
1e38285, licence read there on 24 Dec 2026. Changed by us: the rows PN 16, DN 15 – 600 put into tables of our own; none of its text or models is used.

**Which plants grow where** (task 0818a): `fresing_render/data/plant_regions.npz` is made from **Ecoregions2017 © Resolve**,
licensed under **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/) – Dinerstein et al. 2017, "An Ecoregion-Based
Approach to Protecting Half the Terrestrial Realm", BioScience 67(6), 534–545, https://doi.org/10.1093/biosci/bix014.
Source: https://storage.googleapis.com/teow2016/Ecoregions2017.zip; the licence was read in the dataset itself (its field
LICENSE says "CC-BY 4.0" in all 847 records) on 22 Dec 2026. Changed by us: the outlines are turned into fields of
0.05°, lakes get the land round them (`tools/make_plant_regions.py`). The plants themselves are grown by our own code.

**The letters on vehicles** (task 0883k): `fresing_render/data/vehicle_letters.png` is a picture of invented names drawn with the fonts **Inter Display** (© 2016
The Inter Project Authors), **Carlito** (© 2013 The Carlito Project Authors) and **Caladea** (© 2012 The Caladea Project Authors), all under the **SIL Open Font
License 1.1** (read in the font files themselves on 25 Dec 2026). The fonts are not in the app, only the drawn letters (`tools/make_vehicle_letters.py`).

No pictures, HDRIs, sounds or music of others ship with the app. (360° photos and music are the user's own, chosen in
the app; `docs/SURROUNDINGS.md` only links to where free ones can be found.)

## 3. In the repository only (not in a release zip)

| What | Licence | Source | Notes |
| --- | --- | --- | --- |
| **IBM Plex Sans**, **IBM Plex Mono** (`site/fonts/`; Mono: Medium, Latin-1 subset from `@ibm/plex-mono` 2.5.0) | SIL Open Font License 1.1 (`site/fonts/OFL-IBM-Plex.txt`), © 2017 IBM Corp. | https://github.com/IBM/plex | landing page |
| Pictures, videos and 3D pages of **third-party models** on the landing page (`site/media/`): Thor robot arm (Ángel L. M.), CEB press (Open Source Ecology), IEA 15 MW reference turbine (IEA Wind TCP Task 37) | **CC BY-SA 4.0** (Thor, CEB press – these pictures and 3D pages stay CC BY-SA 4.0, not GPL); **Apache-2.0** (IEA 15 MW; modified, changes listed in `site/CREDITS.md`) | https://github.com/AngelLM/Thor – https://github.com/goscommons/CEB-Press – https://github.com/IEAWindSystems/IEA-15-240-RWT | credit lines, licences and changes: `site/CREDITS.md` and `site/media/media.json`; licences checked at their repositories on 18 Nov 2026 |
| Models that the landing page's render kit can use (`site/render_kit/models.ini`): Mekanika EVO, OpenArm, FarmBot Genesis | CERN-OHL-S-2.0 (EVO's `cad/*.step`, OpenArm); CC0 1.0 claimed (FarmBot) | https://github.com/mekanika-dev/evo – https://github.com/enactic/openarm_hardware – https://genesis.farm.bot/ | **the models themselves are not in the repository**; EVO and OpenArm re-checked 18 Nov 2026; FarmBot **not** confirmed (see "Needs the owner") |
| Sheets that describe how those models move (`site/render_kit/projects/*.json`, from `tools/site_projects/`) | follow the model they describe | as above | made by Fresing from the models' own files, cloned at pinned commits when the kit is built |
| `tests/data/house/hsf-v1.0.2/` – a pinned copy of the house scene format's checker, schemas and made-up samples (and the example house, `fresing_render/data/example-house.hpscene`) | the owner's own repository `Fresing-nl/house-scene-format` (**MIT, © Fresing**, tag v1.0.2; `LICENSE` in the pinned copy) | https://github.com/Fresing-nl/house-scene-format | invented samples only |
| Development and test tools, **not shipped and not copied**: `bpy` 5.2.3 (GPL-3.0), `cadquery-ocp` 8.0.1.1.0 (development build with VTK, Apache bindings and OCCT terms as above), `numpy` 2.5.4 (BSD-3-Clause and others), `pillow` 13.1.0 (MIT-CMU), `pytest` 9.2.0 (MIT), `pytest-xdist` 3.8.0 (MIT), `execnet` 2.1.2 (MIT), `markdown` 3.11.2 (BSD-3-Clause), `jsonschema` 4.26.0 (MIT); `esbuild` and `three` through npm, only to rebuild `three-viewer.min.js` (`tools/build_web_viewer.py`) | as stated (metadata of the installed packages) | PyPI / npm | `tools/requirements-dev.txt` |
| `tests/data/polyhaven/` (task 0509) – stand-in answers in the shape of Poly Haven's public API (`api.polyhaven.com`), written by hand for the tests | Fresing's own (GPL-3.0-or-later) | the API's shape from https://github.com/Poly-Haven/Public-API (`swagger.yml`, commit a923789, read 8 Dec 2026) | **no Poly Haven asset, picture or text is in the repository or the app**: the user downloads CC0 assets from Poly Haven in the app (`docs/COMPANY-USE.md` row 10) |
| `tests/data/ambientcg/` (task 0510) – stand-in answers in the shape of ambientCG's open API v3 (`ambientcg.com/api/v3/assets`), written by hand for the tests | Fresing's own (GPL-3.0-or-later) | the API's shape from https://docs.ambientcg.com/api/v3/assets/ and one real answer, read 10 Dec 2026 | **no ambientCG asset, picture or text is in the repository or the app**: the user downloads CC0 assets from ambientCG in the app (`docs/COMPANY-USE.md` row 11); their licence (CC0 1.0, https://docs.ambientcg.com/license/) lets anyone use them, credit appreciated, not required |
| Film stills and wake comparisons in `tasks/1037/a/` | CC BY-SA 4.0 for the comparisons and film. Source frames under CC BY-SA 4.0, CC BY 3.0 or free use | [Authors, sources, times and licences](tasks/1037/a/REVIEW.md#film-credits) | Extracted, resized and paired with simulated views |
| The documentation pictures (`docs/img/`, `tasks/*/img/`) show Blender's own interface and Fresing's invented test models | Fresing's own; the Blender interface in them is the program's | – | – |

## 4. Needs the owner (nothing was deleted or moved because of these)

| # | What | Why it matters | What to do |
| --- | --- | --- | --- |
| 1 | Brand note (above) | wording of "name and logo not licensed" – a lawyer may word it | owner to check |
| 2 | **Pictures, videos and 3D pages in `site/media/`** that are Fresing's own (milling video, test-mill pages) and the **logos** | they sit in a GPL-3.0 repository, but the GPL is meant for the software | decide: "all rights reserved" (what the brand note now says) or a licence such as CC BY 4.0 |
| 3 | ~~`Fresing-nl/house-scene-format` has no licence file~~ | **Closed in 0413:** the format repository has an MIT `LICENSE` (© Fresing) since tag v1.0.2, copied into the pinned folder | nothing |
| 4 | **FarmBot Genesis**: `site/CREDITS.md` says "CC0 1.0 (to be confirmed on genesis.farm.bot)" – the site was not reachable from the build machine, and the licence was **not confirmed** here | a model used for pictures without a confirmed licence | confirm on genesis.farm.bot, or do not use it for the page (nothing of it is in the repository) |
| 5 | Licence texts on the PC: Fresing Render's own GPL, the OpenCascade package's bundled libraries, meshoptimizer | MIT/LGPL/BSD ask that the notice goes with the copies | **Done in 0206:** the licence files are in both release zips and every install (`licenses\`); nothing |
| 6 | The installer **switches Blender's online access on** (`Install-FresingRender.ps1`, the `set_prefs.py` block) for the app's own update check. Blender's own extension repository `extensions.blender.org` is set to sync at start-up by default in Blender 5.2.3 | **Done in 0206:** the installer sets `use_sync_on_startup = False` on every remote repository, and an older install gets the same once at its first start after the update (`blender/ext_sync.py`); the Windows test checks it | nothing |
| 7 | CC BY-SA 4.0 pictures of Thor and the CEB press sit in a GPL repository | CC BY-SA 4.0 stays on them; fine as long as the credit lines stay (they are on the page and in `site/CREDITS.md`) | nothing now; keep the credits when the page changes |
| 8 | No contact address in `SECURITY.md` and `CONTRIBUTING.md` | none was given in the start line, so GitHub's private report form is the only private route | give an address if you want one |
| 9 | **Helvetica widths** in `core/pdf.py` (task 0412): checked against ReportLab's copy, not at Adobe's AFM files (not reachable here); Adobe's Core 14 AFM files allow use and copying with their notice | 112 numbers of font metrics, no font file | a later task with network to adobe.com checks the AFM notice and adds it here if it asks for one |

## Cab lettering outlines (1017s)

The six outline sets in `core/vehicles/cab_things_list/_outlines.json` are modified font data distributed under the SIL Open Font License 1.1 below.
`tools/make_cab_type.py` samples the Latin and extended Latin outlines. The sources and their LICENSE files were checked in the following Fontsource packages (5.2.5), with copyright notices taken from their WOFF files.

- [barlow-semi-condensed](https://www.npmjs.com/package/@fontsource/barlow-semi-condensed/v/5.2.5) · Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow)
- [caladea](https://www.npmjs.com/package/@fontsource/caladea/v/5.2.5) · Copyright 2012 The Caladea Project Authors (https://github.com/huertatipografica/Caladea)
- [nunito](https://www.npmjs.com/package/@fontsource/nunito/v/5.2.5) · Copyright 2014 The Nunito Project Authors (https://github.com/googlefonts/nunito)
- [oswald](https://www.npmjs.com/package/@fontsource/oswald/v/5.2.5) · Copyright 2016 The Oswald Project Authors (https://github.com/googlefonts/OswaldFont)
- [pacifico](https://www.npmjs.com/package/@fontsource/pacifico/v/5.2.5) · Copyright 2018 The Pacifico Project Authors (https://github.com/googlefonts/Pacifico)
- [saira-stencil-one](https://www.npmjs.com/package/@fontsource/saira-stencil-one/v/5.2.5) · Copyright 2019 The Saira Stencil Project Authors (https://github.com/Omnibus-Type/Saira)

This Font Software is licensed under the SIL Open Font License, Version 1.1.
This license is copied below, and is also available with a FAQ at:
http://scripts.sil.org/OFL


-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded,
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.

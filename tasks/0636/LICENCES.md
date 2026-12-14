# Study 0636 – what the map data may be used for (read 10 Dec 2026)

**How to read this.** Every fact carries a mark:

- **read** – the text itself was read in this session, at its source or at the publisher's own copy on GitHub / its
  public file store (address given);
- **snippet** – this session's network refused the publisher's site, so the fact comes from a web-search result
  (the page it belongs to is named). **A snippet is a pointer, not proof: the build task reads each credit line at its
  source before it goes into the app**;
- **not found / memory** – not confirmed today.

Hosts this session could not open (the owner's environment allows only a few): `openstreetmap.org`,
`osmfoundation.org`, `wiki.openstreetmap.org`, `opendatacommons.org`, `overpass-api.de`, `pdok.nl`, `ahn.nl`,
`3dbag.nl`, `open-meteo.com`, `emodnet-bathymetry.eu`, `gebco.net`, `copernicus.eu`, `esa-worldcover.org`, `usgs.gov`,
`esri.com`, `google.com/maps` terms, `mapbox.com`, `met.no`, `knmi.nl`, `komoot.io`, `ssd.jpl.nasa.gov`,
`aa.usno.navy.mil`, national mapping agencies. Reachable were GitHub, PyPI and Amazon's public file stores (where
Overture, the Copernicus height model, the terrain tiles, ESA WorldCover and the Sentinel-2 photos are kept).

## Part 1 – the sources the plan rests on

| Source | What it gives | Licence | Credit and where it shows | Sold render? | Data in a project that goes to a client? | Mark |
| --- | --- | --- | --- | --- | --- | --- |
| **OpenStreetMap** (through Overpass, or as Overture) | roads, water, land use, buildings (+ height / floors / roof where mapped), piers, quays, tanks, fences, single trees | ODbL 1.0 | "© OpenStreetMap contributors" + that the data is under the ODbL (link `openstreetmap.org/copyright`; in print the full address). A picture is a *Produced Work*: any licence, but with a notice that makes a viewer aware of the source – for a video where the map is not the subject: end credits or the description (snippet) | **yes** | **Unsettled.** A picture / video: yes. The *geometry* (a project file with the roads and footprints in it) handed outside the company is, by the community's reading, a *Derivative Database*: it must then be offered under the ODbL too (the data or the way it was made). Inside one company: no duty. No ruling of the OSM Foundation on 3D meshes was found | read: `github.com/openstreetmap/openstreetmap-website` `config/locales/en.yml` (the copyright page's text), ODbL 4.3 at GitHub; snippets: OSMF Attribution Guidelines, Produced Work guideline |
| – its free servers | Overpass `overpass-api.de`: about 10,000 requests and 1 GB a day per user, "apps for many users: far less"; tiles `tile.openstreetmap.org`: only tiles being looked at, no bulk or offline download, own User-Agent, cache ≥ 7 days; search `nominatim.openstreetmap.org`: ≤ 1 request a second, no search-as-you-type, name the app | – | – | – | – | snippets (the policy pages were refused); OSM's own page says "we cannot provide a free-of-charge map API or map tiles for third-parties" (read) |
| **Overture Maps** (what the prototype read: release 2026-11-18.0) | the same OpenStreetMap content tidied into tables, plus buildings from Esri Community Maps, Microsoft and Google machine-drawn footprints | Buildings, Transportation, Base, Divisions: **ODbL**; (Places: CDLA-Permissive 2.0) | "© OpenStreetMap contributors, Overture Maps Foundation" | yes | as OpenStreetMap | read: `github.com/OvertureMaps/docs` `attribution.mdx` |
| Microsoft Global ML Building Footprints | machine-drawn footprints, a height for part of them | CDLA-Permissive 2.0 (inside Overture: ODbL) | – | yes | yes | read: `github.com/microsoft/GlobalMLBuildingFootprints` |
| **Copernicus DEM GLO-30** | heights worldwide, 30 m, a *surface* model (roofs and tree tops included) | Copernicus DEM licence – free, also commercial | "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" (a second form when the data was changed); in the documentation / credits | yes | yes, with the notice | read: the store's own readme (`copernicus-dem-30m.s3.amazonaws.com/readme.html`); notice text: snippet |
| **Terrain tiles** (Mapzen / Tilezen "terrarium", Amazon open data) | heights as picture tiles, one address worldwide; inside: England 2 m lidar, Norway 10 m, Austria 10 m, USA 3–10 m, **the Netherlands and Germany only 30 m**; frozen since 2017 | no single licence: each source's own, all open | a list of credit lines, one per source (ours to show: the ones of the area) – in the credits list | yes | yes | read: `github.com/tilezen/joerd` `docs/attribution.md`, `docs/data-sources.md` |
| **ESA WorldCover 2021** | land cover, 10 m: trees, shrubs, grass, crops, built-up, bare, water, wetland | CC BY 4.0 | "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium" | yes | yes, keep the credit | read: the store's readme; licence name from Overture's page (read) |
| **Sentinel-2** (photo from above, 10 m, the whole world every few days) | a real photo for the far land and for views from high up | Copernicus Sentinel data: free, full and open, also commercial | "Contains modified Copernicus Sentinel data [year]" | **yes** | yes | snippet (legal notice); the files themselves were read (three scenes, see the report) |
| Open-Meteo (weather + waves, past and forecast, no key) | cloud, wind, rain, visibility, wave height / period | **free server: non-commercial only** (< 10,000 calls a day); data CC BY 4.0; a company needs the paid plan or its own source | "Weather data by Open-Meteo.com" | – | – | read: `github.com/open-meteo/open-meteo` README; price not found |
| MET Norway `api.met.no` (weather + ocean forecast, worldwide weather) | the same kind of values | NLOD 2.0 + CC BY 4.0, **commercial use allowed** | "Data from MET Norway"; rules: an identifying User-Agent with contact, cache, ≤ 4 decimals in coordinates | – | – | read (GitHub copy of the terms) |
| Place search | Nominatim (above); Photon's public server "very occasional searches" only (read); PDOK Locatieserver for the Netherlands (terms not found) | – | – | – | – | – |

## Part 2 – everything else looked up (national height data, photos from above, sea bed, weather, the almanac)

The table and notes below were gathered by a helper that only searched (46 searches) – same marks as above.

# Licence facts of open map / height / imagery / weather sources – part 2 (10 Dec 2026)

How to read the marks:

- **[read]** = a GitHub-hosted text I actually opened (URL given). For licence texts this is the SPDX copy of the licence, not the data provider's own page.
- **[snippet]** = taken from a web-search result summary; the URL is the page the search tool attributed it to. I could not open these pages (network), so wording may be shortened or a little off. Verify verbatim credit lines at the source before they go into the app.
- **[NOT FOUND]** = searched, nothing usable.
- **[memory, unverified]** = my own recollection, not confirmed today.

46 web searches were run; direct fetches only from raw.githubusercontent.com.

Column meaning used throughout: *commercial* = may a company use it; *sold render* = may a picture/video made with it be sold without further restriction; *travels* = may the data or a mesh made from it be handed to a client inside a project file.

---

## A. Netherlands

### AHN (Actueel Hoogtebestand Nederland)
- Licence **CC0 1.0** for DTM and DSM datasets and for the PDOK ATOM / WMS / WCS services. [snippet] https://data.overheid.nl/dataset/47567-actueel-hoogtebestand-nederland--ahn--dtm , https://data.overheid.nl/dataset/36461-actueel-hoogtebestand-nederland-dsm--ahn4-
- Credit: none required (CC0). No credit line found. [snippet, same pages]
- Resolution: raster 0.5 m (DTM and DSM); a harmonised INSPIRE DTM of ~1 m also exists, CC0. [snippet] same + https://data.overheid.nl/dataset/38665-hoogte---maaiveld-nederland-ca--1-meter--dtm---in-ontwikkeling-
- Addresses: WCS `https://service.pdok.nl/rws/ahn/wcs/v1_0` (WCS 2.0.1); tile downloads via ATOM, e.g. `https://service.pdok.nl/rws/ahn/atom/downloads/dsm_05m/R_31HZ2.tif`. [snippet] https://data.overheid.nl/dataset/47567-actueel-hoogtebestand-nederland--ahn--dtm , https://github.com/jellest/rahnextract
- Which AHN generation (4 / 5 / 6) the PDOK service serves today: [NOT FOUND]. The snippets name AHN4 for the DSM record only.
- Cost: free. Rate limits: see PDOK below.
- Commercial yes · sold render yes · travels yes (CC0).

### BAG, BGT, BRT / TOP10NL (Kadaster)
- **BAG: CC0 1.0** ("Publiek Domein"). [snippet] https://wiki.openstreetmap.org/wiki/NL:Permissions , https://community.openstreetmap.org/t/licentie-voorwaarden/76176
- **BGT: CC0 1.0** per the PDOK OGC API metadata. [snippet] https://api.pdok.nl/lv/bgt/ogc/v1/collections . A community page says "CC-BY" for BGT – conflicting, the PDOK API record is the stronger source. [snippet] https://community.openstreetmap.org/t/licentie-voorwaarden/76176
- **BRT TOP10NL: CC BY 4.0** (not CC0). [snippet] https://data.overheid.nl/dataset/54176-brt-top10nl , https://api.pdok.nl/kadaster/brt-top10nl/ogc/v1/collections
- Exact credit line Kadaster asks for TOP10NL: [NOT FOUND]. From memory, unverified: "© Kadaster" / "Bron: Kadaster".
- Commercial yes (all three) · sold render yes · travels yes (TOP10NL with credit kept).

### 3DBAG (TU Delft 3D geoinformation + 3DGI)
- Licence **CC BY 4.0** for all downloadable files and web services. [read] https://raw.githubusercontent.com/3DBAG/3dbag-docs/master/docs/en/copyright.md
- Required credit, verbatim: **"© 3DBAG by tudelft3d and 3DGI"**. "In digital media you must also provide a link to this copyright page (https://docs.3dbag.nl/en/copyright). In printed media, or where links are not possible, its best if you expand the credit to "3DBAG by 3D geoinformation research group (TU Delft) and 3DGI" and direct the readers to "3dbag.nl"." "If you integrate the 3DBAG data in a browsable electronic map, the credit should appear in the bottom right corner of the map." [read] same file
- Conditions listed: give credit, link the licence, indicate changes. [read] same
- Content: LoD1.2 / 1.3 / 2.2 building models made from BAG + AHN. [snippet] https://3d.bk.tudelft.nl/projects/3dbag/
- Commercial yes · sold render yes (credit) · travels yes (CC BY: keep credit, licence link, say it was changed). No share-alike.
- API / download address and rate limits: [NOT FOUND] (from memory, unverified: https://3dbag.nl download page, api.3dbag.nl).

### PDOK fair use / rate limits
- A published PDOK fair-use policy or a requests-per-second figure: **[NOT FOUND]**. The search returned only PDOK's product/service catalogue PDFs (titles, not text) and a third party's (Planviewer) fair-use addendum, which is not PDOK's. [snippet] https://www.pdok.nl/documents/d/pdok/pdok_pdc_afnemers-oktober-2023-v1-1
- Cost: PDOK services free. [memory, unverified]

### PDOK Locatieserver (place search)
- API documented on GitHub; `rows` max 50, `start` max 10,000. No terms, licence or rate limit in the API wiki. [read] https://raw.githubusercontent.com/wiki/PDOK/locatieserver/API-Locatieserver.md
- PDOK says it is "used very heavily" and offers the newer "PDOK Location API" beside it. [snippet] https://pdok.nl/documents/d/pdok/handout-location-api-2
- Terms of use: [NOT FOUND]. Underlying data are BAG / BRT etc. (CC0 / CC BY 4.0, above).

### PDOK aerial photo – older years
- 25 cm RGB "open data" years are listed **CC BY 4.0** for e.g. 2018, 2022, 2024; WMS / WMTS "25 cm open data" also CC BY 4.0. [snippet] https://data.overheid.nl/dataset/75785-luchtfoto-beeldmateriaal-2018-25cm-rgb-open-data , https://data.overheid.nl/en/dataset/47935-luchtfoto-beeldmateriaal-2022-7-5cm-rgb-open-data
- "25 cm available as open data since 2016; high resolution (7.5–8 cm) since 2021" – unofficial catalogue. [snippet] https://source.coop/cholmes/portolan-nl/beeldmateriaal/llms.txt
- **Not every older record carries the licence**: the 2017 10 cm RGB record says "Onbekende licentie", and an OSM forum post says the 2020 WMTS layer carried no CC BY 4.0 mark. [snippet] https://data.overheid.nl/dataset/54451-luchtfoto-beeldmateriaal-2017-10cm-rgb , https://community.openstreetmap.org/t/luchtfotos-beeldmateriaal-nederland/78369/166
- Credit asked (as relayed by Google Earth Engine): reference to the source as "opendata.beeldmaterial.nl" [sic in the snippet]. Kadaster's own wording: [NOT FOUND]. [snippet] https://developers.google.com/earth-engine/datasets/catalog/Netherlands_Beeldmateriaal_LUCHTFOTO_RGB
- "Quick" ortho products are not open data. [snippet] same search

---

## B. United Kingdom

### Environment Agency LIDAR Composite DTM / DSM (1 m, 2 m)
- Licence **Open Government Licence v3.0**. [snippet] https://www.data.gov.uk/dataset/lidar-composite-dtm-2017-1m ; [read] https://raw.githubusercontent.com/tilezen/joerd/master/docs/attribution.md
- Attribution statement, as in the catalogue records: **"© Environment Agency copyright and/or database right 2022. All rights reserved."** (the year follows the dataset version – 2015, 2019, 2021, 2022 all appear). [snippet] https://ckan.publishing.service.gov.uk/dataset/lidar-composite-dtm-2020-1m ; 2015 form [read] joerd file above
- OGL v3 text: free to "copy, publish, distribute and transmit", "adapt", "exploit the Information commercially and non-commercially … by including it in your own product or application"; must "acknowledge the source … by including or linking to any attribution statement specified by the Information Provider(s) and, where possible, provide a link to this licence"; several providers → one link to a page with all statements is allowed. Fallback statement: "Contains public sector information licensed under the Open Government Licence v3.0." Logos are not covered. [read] https://raw.githubusercontent.com/spdx/license-list-data/main/text/OGL-UK-3.0.txt
- Where the credit must show: "in your product or application" – no placement rule. [read] same
- Download: environment.data.gov.uk (Defra Data Services Platform). [snippet] https://environment.data.gov.uk/dataset/9ba4d5ac-d596-445a-9056-dae3ddec0178 . Rate limits: [NOT FOUND]. Cost: free.
- Commercial yes · sold render yes · travels yes (with statement).

### OS OpenData (OS Open Zoomstack, OS Terrain 50)
- Licence **OGL v3.0** (replaced the OS OpenData Licence in Feb 2015). [snippet] https://www.ordnancesurvey.co.uk/products/open-data , https://wiki.openstreetmap.org/wiki/Ordnance_Survey_OpenData_Licence
- Credit: **"Contains OS data © Crown copyright and database right [year]"** – one OS style guide writes "rights". [snippet] https://www.ordnancesurvey.co.uk/documents/partner-documents/ordnance-survey-style-guide-for-third-parties.pdf , https://www.data.gov.uk/dataset/os-open-zoomstack
- OS Terrain 50 "free to view, download and use for commercial, educational and personal purposes"; 50 m grid. [snippet] https://ordnancesurvey.co.uk/products/os-terrain-50
- Commercial yes · sold render yes · travels yes.

---

## C. Germany

### Datenlizenz Deutschland 2.0 – the two variants
- **dl-de/by-2-0**: commercial and non-commercial use; may be copied, changed, "an Dritte übermittelt", merged, built into products. Source note must hold (1) the provider's name as the provider specifies, (2) the mark "Datenlizenz Deutschland – Namensnennung – Version 2.0" or "dl-de/by-2-0" with a reference to www.govdata.de/dl-de/by-2-0, (3) a reference to the dataset (URI) – only as far as the provider supplies 1–3. Changes must be flagged in the source note. No placement rule. No share-alike. [read] https://raw.githubusercontent.com/spdx/license-list-data/main/text/DL-DE-BY-2.0.txt
- **dl-de/zero-2-0**: "Jede Nutzung ist ohne Einschränkungen oder Bedingungen zulässig." No credit needed. [read] https://raw.githubusercontent.com/spdx/license-list-data/main/text/DL-DE-ZERO-2.0.txt

### Which states give open DGM1 and under what
All from community-kept overviews (checked 2024), so verify per state:
- **NRW: dl-de/zero-2-0** (state press release: zero licence now governs NRW's open geodata). [snippet] https://www.land.nrw/pressemitteilung/amtliche-daten-koennen-ohne-einschraenkungen-genutzt-werden , https://opendem.info/opendtm_de.html
- **Berlin: dl-zero-de/2.0** – the search summary attributes this to "a Berlin DGM1 CKAN record"; the page URL was not clear in the results, so treat as weak. [snippet]
- **Hamburg: dl-de/by-2-0.** [snippet] https://opendem.info/opendtm_de.html , https://wiki.openstreetmap.org/wiki/User:Mafeu/OpenGeoData_Services_der_Bundesl%C3%A4nder_in_Deutschland_und_Stand_der_Verwendbarkeit_f%C3%BCr_OSM
- **Bayern: CC BY 4.0.** [snippet] same two pages
- Other states (Sachsen, Thüringen, Brandenburg, Hessen, Niedersachsen, Sachsen-Anhalt, SH, RLP, BW …): [NOT FOUND] individually today. The opendem.info table is the place that lists them all.
- Federal BKG products: "© GeoBasis-DE / BKG (Jahr des Datenbezugs)", dl-de/by-2-0. [read] https://raw.githubusercontent.com/ajnisbet/opentopodata/master/docs/datasets/bkg.md
- Nationwide free merged model "OpenDTM-DE" exists at opendem.info. [snippet] https://opendem.info/opendtm_de.html

### Hamburg (Transparenzportal: DGM1, LoD2 buildings, DOP20)
- DGM1 exists as a state-wide 1 m model from LGV Hamburg. [snippet] INSPIRE record via search
- Licence: dl-de/by-2-0 per the community lists above. Hamburg's LGV says its geodata in the Transparenzportal fall under "the usage terms of the Transparenzportal Hamburg". [snippet] https://www.hamburg.de/resource/blob/243578/957068ca6a63ded2bb85ffaeb43a4eb2/d-nutzungsbedingungen-data.pdf
- Exact Quellenvermerk ("Freie und Hansestadt Hamburg, Landesbetrieb Geoinformation und Vermessung …"): [NOT FOUND] – that wording is [memory, unverified].
- LoD2 and DOP20 licence specifically: [NOT FOUND] (from memory, unverified: same dl-de/by-2-0).

---

## D. Denmark, Norway, France, Switzerland

### Denmark – Dataforsyningen (SDFI → Klimadatastyrelsen): DHM terrain, GeoDanmark orthophotos
- Terms found: "Vilkår for brug af frie geografiske data" (versions 2021 and Nov/Dec 2022, issued under the agency's older names). Use right for commercial and non-commercial use; the source must be credited with a fixed wording ("Indeholder data fra <agency>" pattern); when other sources are named on a front page, the agency must be named there too; the user must make the terms available to third parties (typically a link); data as-is; the agency may change the terms, data fetched earlier stay under the earlier terms. [snippet] https://www.SDFE.dk/Media/638052180760639799/Vilkår for brug af frie geografiske data, opdateret november 2022.pdf
- Whether the current licence is CC BY 4.0: **[NOT FOUND]** in any Danish source today. [memory, unverified]: SDFI moved its free data to CC BY 4.0 around 2023.
- Exact current credit line and the agency name to use (Klimadatastyrelsen): [NOT FOUND].
- Resolution DHM 0.4 m, orthophoto resolution, token/API address: [NOT FOUND] today ([memory, unverified]: 0.4 m grid; dataforsyningen.dk needs a free user token).
- Commercial yes [snippet] · sold render yes with credit [snippet-level] · travels: yes, but the terms must be passed on (link). [snippet]

### Norway – Kartverket / hoydedata.no
- Licence **CC BY 4.0** for Kartverket's free products; the "Høyde DTM1" record on data.norge.no lists CC BY 4.0. [snippet] https://data.norge.no/en/datasets/1a7327eb-1fa5-3432-8dea-fc198a5ede13/hoyde-dtm1 , https://proxy.kartverket.no/en/api-and-data/terms-of-use ; [read] https://raw.githubusercontent.com/tilezen/joerd/master/docs/attribution.md
- Credit: **"© Kartverket"** [read] joerd file; Kartverket's terms show the pattern "… ©Kartverket" with a link to kartverket.no [snippet] terms-of-use page; OpenTopography uses "Elevation data provided by the Norwegian Mapping Authority (Kartverket), licensed under Creative Commons Attribution 4.0 International". [snippet] OpenTopography NO_1mDEM metadata
- One older Geonorge record for DTM 10 (UTM32) lists CC BY-NC 4.0 – looks like an outlier, others say CC BY 4.0. [snippet] geonorge.no test catalogue record
- Resolution: DTM1 = 1 m, from laser point clouds on høydedata.no. [snippet] data.norge.no record
- Commercial yes · sold render yes · travels yes (credit).

### France – IGN (RGE ALTI, BD ORTHO, LiDAR HD)
- Since **1 Jan 2021** all IGN public data (vector and ortho-images, BD ORTHO and RGE ALTI named) are free and open; "pas de droits de reproduction, ni de diffusion". Not covered: data with third-party rights or copyright (maps, SCANs). [snippet] https://trameverteetbleue.fr/sites/default/files/cp_gratuite_donnees_2020.pdf
- LiDAR HD: all data of the programme (raw and classified point clouds, derived models) under **Licence Ouverte / Etalab 2.0**; restrictions over ZICAD zones (no-aerial-capture areas). [snippet] https://www.data.gouv.fr/datasets/mnt-lidar-hd
- Licence Ouverte 2.0 text: reuse "à des fins commerciales ou non, dans le monde entier et pour une durée illimitée"; may reproduce, adapt, redistribute, "l'exploiter à titre commercial … en l'incluant dans son propre produit ou application". Condition: "mentionner la paternité de l'« Information » : sa source (au moins le nom du « Concédant ») et la date de dernière mise à jour". A hyperlink to the source can do it. Example in the text: « Ministère de xxx - Données originales téléchargées sur http://www.data.gouv.fr/fr/datasets/xxx/, mise à jour du 14 février 2017 ». Compatible with CC BY and ODC-BY. No placement rule. [read] https://raw.githubusercontent.com/spdx/license-list-data/main/text/etalab-2.0.txt
- IGN's own preferred credit line (e.g. "© IGN"): [NOT FOUND]. Resolutions (RGE ALTI 1 m, BD ORTHO 20 cm, LiDAR HD MNT 0.5 m): [memory, unverified]. Download: geoservices.ign.fr / data.geopf.fr [memory, unverified].
- Commercial yes · sold render yes · travels yes (source + date).

### Switzerland – swisstopo (swissALTI3D, SWISSIMAGE)
- Free as Open Government Data since **1 March 2021** (digital maps, aerial photographs, landscape models). [snippet] https://www.admin.ch/gov/de/start/dokumentation/medienmitteilungen.msg-id-82509.html
- Terms: "free use for all purposes" and the user must indicate the source. [snippet] https://www.swisstopo.admin.ch/en/conditions-geodata
- Credit: **"Source: Federal Office of Topography swisstopo"** or **"© swisstopo"**. [snippet] https://www.ub.unibe.ch/research/fachinformationen/portal_natural_sciences/geodata/index_eng.html
- Caveat: the OSM wiki notes swisstopo "changed their position on the terms for use of imagery" – this concerns tracing imagery into OSM, but check SWISSIMAGE's own terms. [snippet] https://wiki.openstreetmap.org/wiki/Swisstopo_data_use
- Resolutions (swissALTI3D 0.5 m / 2 m, SWISSIMAGE 10 cm): [memory, unverified]. Rate limits: [NOT FOUND].
- Commercial yes · sold render yes · travels yes (credit).

---

## E. USA

### USGS 3DEP (1 m, 1/3 arc-second ≈ 10 m)
- "All 3DEP products available through The National Map are in the public domain and may be used without restriction." USGS requests credit "when used for redistribution, resale, presentation or publication": **"3DEP data courtesy of the U.S. Geological Survey"**. [read] https://raw.githubusercontent.com/tilezen/joerd/master/docs/attribution.md
- USGS FAQ: National Map data are free and public domain, no download restrictions; asks for a statement beginning "Data available from U.S. Geological Survey …". Full sentence not in the snippet. [snippet] https://usgs.gov/faqs/are-there-any-costs-or-restrictions-usage-data-downloaded-national-map
- AWS registry: "US Government Public Domain". [read] https://raw.githubusercontent.com/awslabs/open-data-registry/main/datasets/usgs-lidar.yaml
- Commercial yes · sold render yes · travels yes. Credit requested, not required.

### NAIP aerial photos (USDA)
- AWS registry licence field: **"Public Domain with Attribution"**; 30–100 cm; 2010–2023; the `naip-analytic` bucket is Requester Pays; managed by Esri. [read] https://raw.githubusercontent.com/awslabs/open-data-registry/main/datasets/naip.yaml
- USDA's own credit wording: [NOT FOUND].
- Commercial yes · sold render yes · travels yes.

---

## F. Global height data

### SRTM
- Public domain; MIL spec text: copyright asserted only for distribution outside the US in the old spec, "NO COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C."; USGS requests **"SRTM data courtesy of the U.S. Geological Survey"**. [read] https://raw.githubusercontent.com/tilezen/joerd/master/docs/attribution.md
### NASADEM
- NASADEM's own page: [NOT FOUND]. General LP DAAC statement: "LP DAAC data and products have no restrictions on reuse, sale, or redistribution"; citation kindly requested. [snippet] https://www.fisheries.noaa.gov/inport/item/59575 . A third-party credit used: "Courtesy of NASA/JPL-Caltech". [snippet] alltrails attribution PDF
- Commercial yes · sold render yes · travels yes.

### ALOS AW3D30 (JAXA)
- Usable "for any of the commercial and non-commercial purposes … free of charge" under its Terms of Use; registration page exists. [snippet] https://www.eorc.jaxa.jp/ALOS/en/dataset/aw3d30/aw3d30_e.htm , https://www.eorc.jaxa.jp/ALOS/en/aw3d30/registration.htm
- Attribution is **required** by the original terms (OSM wiki notes this as a difference to other DEMs). Exact wording ("©JAXA" …): [NOT FOUND]. [snippet] https://wiki.openstreetmap.org/wiki/AW3D30
- A general JAXA data-policy page speaks of notifying JAXA before commercial use – unclear whether it applies to AW3D30. [snippet] https://earth.jaxa.jp/en/data/policy/
- Redistribution of the tiles themselves: [NOT FOUND] ([memory, unverified]: redistribution of the original data to third parties is restricted; derived products are fine with credit).
- 30 m DSM (not bare earth).

### FABDEM (University of Bristol / Fathom)
- **CC BY-NC-SA 4.0** – non-commercial and share-alike. Commercial use: licence from Fathom ("available under a commercial license or free for non-commercial use"; fabdem@fathom.global). [snippet] https://www.fathom.global/product/global-terrain-data-fabdem/ , https://gee-community-catalog.org/projects/fabdem/
- FathomDEM (newer) is likewise CC BY-NC-SA 4.0. [snippet] https://zenodo.org/records/14511570
- Commercial **no** without paid licence · sold render **no** · travels no. 30 m, forests and buildings removed.

### Copernicus DEM GLO-30 / GLO-90 – extra details
- GLO-30 Public leaves out "a small subset of tiles covering specific countries … not yet released to the public"; a non-released tile list is published; the public set "can be updated if the public tile list changes". [read] https://raw.githubusercontent.com/awslabs/open-data-registry/main/datasets/copernicus-dem.yaml
- Which countries: older catalogues say **Armenia and Azerbaijan** are excluded. [snippet] https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_DEM_GLO30 , https://hyp3-docs.asf.alaska.edu/dems/ . The Copernicus Data Space change log says release **2023_1 (Dec 2023): "GLO-30: Free & Open release of the restricted countries: Armenia, Azerbaijan and Moldova"**. [snippet] https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM . So: gaps existed before the 2023_1 release; mirrors (AWS = "2021 release") may still lack those tiles. GLO-90 has full coverage. [read] yaml
- Distribution: the licence has a notice duty when distributing the data to the general public and a separate notice for adapted / modified data. [snippet] https://dataspace.copernicus.eu/node/1306 . The exact derivative-works clause: [NOT FOUND] today. Note: the notice text exists in a "WorldDEM-30" and a "WorldDEM-90" spelling in different documents. [snippet] same search
- Commercial yes · sold render yes · travels yes with the notice ([snippet-level]; clause not read).

---

## G. Sea bed

### EMODnet Bathymetry DTM
- "Made publicly available for browsing and downloading and can be freely used under the condition that it is acknowledged (see How to cite)". A named licence (CC BY 4.0): **[NOT FOUND]** in the snippets. [snippet] https://emodnet.ec.europa.eu/geonetwork/srv/api/records/cf51df64-56f9-4a99-b1aa-36b8d7b743a1
- Credit form: **"EMODnet Bathymetry Consortium (2018): EMODnet Digital Bathymetry (DTM)"** + DOI (10.12770/18ff0d48-b203-4a65-94a9-5fd8b0ec35f6); each release (2018, 2020, 2022, 2024) has its own DOI. [read] https://raw.githubusercontent.com/ajnisbet/opentopodata/master/docs/datasets/emod2018.md ; [snippet] https://sextant.ifremer.fr/record/18ff0d48-b203-4a65-94a9-5fd8b0ec35f6
- Resolution 1/16 arc-minute ≈ 115 m. [snippet] same
- Commercial: free use with acknowledgement [snippet]; an explicit "commercial" word: [NOT FOUND]. General EMODnet terms page: https://emodnet.ec.europa.eu/en/terms-use-emodnet-online-services-data-and-data-products (not read).

### GEBCO grid
- "The GEBCO Grid is placed in the public domain and may be used free of charge." Conditions: acknowledge the source (form given in the grid's documentation); do not suggest official status or endorsement by GEBCO / IHO / IOC; do not misrepresent. [snippet] https://www.gebco.net/data-products/gridded-bathymetry/terms-of-use ; [read] https://raw.githubusercontent.com/ajnisbet/opentopodata/master/docs/datasets/gebco2020.md
- Credit: **"GEBCO Compilation Group (2025) GEBCO 2025 Grid (doi:10.5285/37c52e96-24ea-67ce-e063-7086abc05f29)"**; a GEBCO_2026 grid with its own DOI is listed too. [snippet] https://www.gebco.net/data-products-gridded-bathymetry-data/gebco2025-grid
- 15 arc-second (~450 m), 43200 × 86400. [snippet] same
- Commercial yes · sold render yes · travels yes.

---

## H. Photos from above – may a draped photo show in a render that is sold?

| Source | Answer | Support |
|---|---|---|
| **Sentinel-2 (Copernicus)** | **Yes.** "No restriction on use or reproduction and redistribution, with or without adaptation, for commercial or non-commercial purposes." Notice when adapted: **"Contains modified Copernicus Sentinel data [Year]"**. 10 m. | [snippet] https://sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice |
| **EOX Sentinel-2 cloudless 2016** | **Yes**, CC BY 4.0. Credit: older releases used the "Sentinel-2 cloudless - https://s2maps.eu" wording; the full line "… by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017)" is [memory, unverified]. | [snippet] https://cloudless.eox.at/documentation/license , https://www.eox.at/2017/03/sentinel-2-cloudless-original-tiles-available/ |
| **EOX cloudless 2018–2024** | **Only with a paid licence.** CC BY-NC-SA 4.0; commercial users get the "EOX Commercial Attribution-RestrictedUse 1.1 License". Credit e.g. "EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2023)". | [snippet] https://cloudless.eox.at/license-non-commercial , https://eox.at/2024/08/sentinel-2-cloudless-2023/ |
| **Esri World Imagery** | **No without Esri's permission / a licence.** Static maps may go into reports and presentations for colleagues and customers, with attribution "on or near your map or image"; "For any other uses, you must first obtain permission from Esri … commercial monetization and direct resale". "Use content from ArcGIS Living Atlas for commercial use in your application or product" is not allowed without a licence. The standard layer "is not intended to be used to export tiles for offline"; a separate "World Imagery (for Export)" layer is for offline use in ArcGIS apps. Tracing vectors from it is allowed. | [snippet] https://doc.arcgis.com/en/arcgis-online/reference/static-maps.htm , https://www.esri.com/content/dam/arcgisonline/docs/tou_summary.pdf , https://community.esri.com/t5/arcgis-image-server-questions/arcgis-online-basemap-imagery-licensing/m-p/257788 |
| **Google Maps / Earth / Earth Studio** | **No.** Geo Guidelines: Google Earth content may not be used for commercial or promotional purposes; no use "in TV, print, or online commercials or promotional videos for your company or product" (news, films, documentaries, education are allowed). Attribution must stay on screen: "Moving the attribution to the end credits or having it fade out after a few seconds is not allowed"; "We currently do not offer a license to use Google Earth imagery without attribution". Terms forbid to redistribute or sell any part, to create a new product or service based on it, and mass downloading. A clause naming "3D models" verbatim: [NOT FOUND]. | [snippet] https://about.google/brand-resource-center/products-and-services/geo-guidelines/ , https://about.google/brand-resource-center/guidance/entertainment , https://earth.google.com/studio/docs/attribution/ , https://www.google.com/help/terms_maps-earth/ |
| **Bing Maps imagery** | **No for this use.** Never "access, download, transmit or save the 'raw' data (tiles)"; terms bar data generation from imagery; print rights exist for screenshots (commercial prints allowed in one tier, personal-only in another); broadcast has separate "Media, Entertainment and Broadcast" terms. Bing Maps for Enterprise is being retired. Azure Maps imagery terms: [NOT FOUND]. | [snippet] https://microsoft.com/maps/product/print-rights.html , https://www.microsoft.com/en-us/maps/bing-maps/product/print-rights-may-2018 |
| **Mapbox Satellite** | **Only with a paid / written licence.** Attribution "© Mapbox", for Satellite also "© Maxar"; static and print maps are credited like a photograph, in text near the image; "to print images generated from the Mapbox Studio print export option for any use, contact us"; derivative vector tilesets from imagery for commercial purposes only under a "Mapbox Commercial Satellite license"; otherwise no tracing / extracting. Offline / 3D-render clause: [NOT FOUND]. | [snippet] https://docs.mapbox.com/help/dive-deeper/attribution/ , https://docs.mapbox.com/data/tilesets/guides/imagery/ |
| **Maxar Open Data Program** | **No.** CC BY-NC 4.0; commercial use = buy from Maxar. Disaster areas only. (2016 Ecuador release was CC0; Maxar's main page words it loosely.) | [read] https://raw.githubusercontent.com/awslabs/open-data-registry/main/datasets/maxar-open-data.yaml ; [snippet] https://satnews.com/2021/07/21/maxars-open-data-response-to-european-flooding/ |
| National open orthophotos (PDOK CC BY 4.0, IGN BD ORTHO, SWISSIMAGE, NAIP, Hamburg DOP20, GeoDanmark) | **Yes**, with the credit of each (sections A, C, D, E). | see those sections |

---

## I. Weather / sea-state history

### MET Norway (api.met.no)
- Licence: "Unless specified otherwise, all data and products are licensed under the Norwegian Licence for Open Government Data (NLOD) 2.0 and Creative Commons 4.0 BY International". Credit: "Credit should be given to The Norwegian Meteorological Institute, shortened *MET Norway*, as the source of data. Some suggestions: «Data from MET Norway», «Based on data from MET Norway»." A link to the source "would also be appreciated". [read] https://raw.githubusercontent.com/metno/weatherapi-docs/master/doc/License.md
- User-Agent: "All requests must (if possible) include an identifying User Agent-string (UA) in the request with the application/domain name, optionally version number. You should also include a company email address or a link to the company website … If we cannot contact you in case of problems, you risk being blocked without warning." Examples: "acmeweathersite.com support@acmeweathersite.com". [read] https://raw.githubusercontent.com/metno/weatherapi-docs/master/doc/TermsOfService.md
- Limits: "Anything over 20 requests/second per application (total, not per client) requires special agreement"; respect `Expires`, use `If-Modified-Since`, cache, truncate coordinates to max 4 decimals (5+ → 403 for new products), spread requests, no SLA, HTTPS only. [read] same
- NLOD 2.0 fallback credit: «Contains data under the Norwegian licence for Open Government data (NLOD) distributed by [name of licensor]»; no misleading presentation. [read] https://raw.githubusercontent.com/spdx/license-list-data/main/text/NLOD-2.0.txt
- Commercial yes · cost free.

### ECMWF ERA5 (Copernicus Climate Data Store)
- ERA5 "is under the CC-BY licence" (CC BY 4.0), commercial use allowed with credit. Credit wording as the snippet gives it: a "Generated using or contains modified Copernicus Climate Change Service information" line (with year), plus citing the CDS catalogue entry and crediting the Copernicus programme. [snippet] https://confluence.ecmwf.int/spaces/DAC/pages/576396026/How+can+I+attribute+and+cite+ECMWF+data
- When the switch to CC BY happened and whether an account is needed: [NOT FOUND] ([memory, unverified]: a free ECMWF/CDS account and accepting the licence per dataset are needed; CC BY 4.0 replaced the older Copernicus licence in 2025).

### KNMI
- KNMI Data Platform: all datasets free of charge, provided under the Dutch open-government policy (Woo). Named licence (CC BY 4.0 / CC0): [NOT FOUND] ([memory, unverified]: mostly CC BY 4.0, some CC0). [snippet] https://dataplatform.knmi.nl/about
- Access: API keys; a shared anonymous key (rate limit and quota shared by everybody using it); registered keys with own limits; EDR API 200 requests/second and 1000 requests/hour; HTTP 429 beyond; do not create several accounts for more quota; do not poll the Open Data API excessively. [snippet] https://developer.dataplatform.knmi.nl/fair-use , https://developer.dataplatform.knmi.nl/edr-api

### NOAA GFS / WaveWatch III
- "NOAA data disseminated through NODD are open to the public and can be used as desired. … NOAA requests attribution for the use or dissemination of unaltered NOAA data. However, it is not permissible to state or imply endorsement by or affiliation with NOAA. If you modify NOAA data, you may not state or imply that it is original, unaltered NOAA data." [read] https://raw.githubusercontent.com/awslabs/open-data-registry/main/datasets/noaa-gfs-bdp-pds.yaml
- NWS: "The information on government servers are in the public domain, unless specifically annotated otherwise, and may be used freely by the public". [snippet] https://www.weather.gov/disclaimer
- WaveWatch III-specific page: [NOT FOUND] (same NOAA rule applies – [memory, unverified]).

### Copernicus Marine (CMEMS waves)
- Credit lines: "Generated using E.U. Copernicus Marine Service Information" (derived work), "E.U. Copernicus Marine Service Information" (redistribution). [snippet] https://eds.hub.copernicus.eu/licences/CMEMS-licence
- Commercial-use sentence of the licence: [NOT FOUND] ([memory, unverified]: free, full and open like other Copernicus services, account needed).

### Open-Meteo commercial plan price today
- Free API is for non-commercial use; fair use, "If your application exceeds 10'000 requests per day, please contact us"; "For commercial use of Open-Meteo APIs, please contact us"; data CC BY 4.0; server code AGPLv3 (self-hosting possible). [read] https://raw.githubusercontent.com/open-meteo/open-meteo/main/README.md
- Paid tiers are named API Standard / Professional / Enterprise; commercial use allowed on those. [snippet] https://open-meteo.com/en/terms
- **Price: [NOT FOUND]** – third-party pages contradict each other (one lists €4.99–€19.99 tiers dated May 2026, another says negotiated). [memory, unverified]: Standard was €29/month for 1 million calls.

---

## J. Place search

- **Photon (photon.komoot.io):** "It is okay to also use this server in projects where you have very occasional searches to make. For anything else, please set up your own instance of photon." "There are no guarantees for availability of the demo server and we reserve the right to implement changes and experimental features without notice." Own instance: planet database ~95 GB, Java 21+. [read] https://raw.githubusercontent.com/komoot/photon/master/README.md . Komoot's site text relayed by an R package: be fair, extensive usage will be throttled; package default 1 request/second. [snippet] https://rdrr.io/cran/photon/src/R/photon-package.R . Data = OSM (ODbL).
- **Geoapify:** free plan may be used commercially in production within its quota (secondary source: 3,000 credits/day, 5 requests/s) with a "Powered by Geoapify" follow-link plus data-source attribution. [snippet] https://geoapify.com/pricing
- **MapTiler:** "usage of the Free Plan is limited to non-commercial use and research & development"; logo on the map; attribution on screen. [snippet] https://www.maptiler.com/terms/cloud/
- **LocationIQ:** free plan usable in commercial projects ("limited commercial use") with a prominent link "Search by LocationIQ.com"; secondary sources: 5,000 requests/day, 2/s. [snippet] https://web.locationiq.com/pricing , https://help.locationiq.com/support/solutions/articles/36000216093-what-is-limited-commercial-use-

---

## K. OSM-specific

### (1) 3D models / meshes from OSM – Derivative Database or Produced Work?
- ODbL definitions: "Produced Work" = "a work (such as an image, audiovisual material, text, or sounds) resulting from using the whole or a Substantial part of the Contents"; "Derivative Database" = "a database based upon the Database, and includes any translation, adaptation, arrangement, modification, or any other alteration …". [read] https://raw.githubusercontent.com/spdx/license-list-data/main/text/ODbL-1.0.txt
- **ODbL 4.3 wording:** "Creating and Using a Produced Work does not require the notice in Section 4.2. However, if you Publicly Use a Produced Work, You must include a notice associated with the Produced Work reasonably calculated to make any Person that uses, views, accesses, interacts with, or is otherwise exposed to the Produced Work aware that Content was obtained from the Database, Derivative Database, or the Database as part of a Collective Database, and that it is available under this License." Example notice: "Contains information from DATABASE NAME, which is made available here under the Open Database License (ODbL)." [read] same
- **ODbL 4.6:** "If You Publicly Use a Derivative Database or a Produced Work from a Derivative Database, You must also offer to recipients … a copy in a machine readable form of: a. The entire Derivative Database; or b. A file containing all of the alterations made to the Database or the method of making the alterations". "Publicly" = "to Persons other than You or under Your control". [read] same
- OSMF Produced Work guideline: the published result is either one or the other; if it is meant for extracting the original data it is a database, otherwise a Produced Work; raster images (PNG, JPG, PDF, SVG) and printed maps are usually Produced Works, database dumps are not. **The guideline gives no 3D example** ("Examples: None"). [snippet] https://osmfoundation.org/wiki/Community_Guidelines/Produced_Work_-_Guideline
- No OSMF ruling on 3D meshes was found. Community opinion is split: a forum answer calls an .obj made for visualisation a Produced Work; on legal-talk C. Hormann says "the scene geometry for a 3D rendering is quite clearly more database-like in its use", and another reply says 3D models generated from footprints + heights give a derivative database. [snippet] https://help.openstreetmap.org/questions/34454/osm-3d-maps-for-games , https://lists.openstreetmap.org/pipermail/legal-talk/2021-February/009059.html (thread)
- Trivial Transformations guideline: re-casting / format conversion of unmodified OSM data with no other source is "trivial" (not a derivative database with its conditions); adding or correcting data is never trivial. [snippet] https://osmfoundation.org/wiki/Community_Guidelines/Trivial_Transformations_-_Guideline
- Collective Database guideline (board-endorsed 2016-06-17): OSM and non-OSM data stay independent (a Collective Database, share-alike only on the OSM part) "so long as the data used for a particular data type is either all OSM or all non-OSM within the same regional cut". Horizontal Map Layers guideline exists (text not retrieved). [snippet] https://osmfoundation.org/wiki/Community_Guidelines (and sub-pages)
- OSMF Attribution Guidelines (adopted by the board 2021-06-25) have sections "Static images", "Books, magazines, and printed maps", "Artwork, household goods, and clothing", "TV, film, or video productions". Retrieved wording: several static images in one document → one attribution is enough; print: "Map data from OpenStreetMap" or "©OpenStreetMap" with the URL "openstreetmap.org/copyright"; images without hyperlinks follow the print rule. **The text of the film/video and artwork sections was not retrievable** – [NOT FOUND]. ([memory, unverified]: film/video – credit may go in the end credits; small-extract exemption below 100 features / 10,000 m² comes from the Substantial guideline.) [snippet] https://osmfoundation.org/wiki/Licence/Attribution_Guidelines (via https://osmfoundation.org/wiki/Attribution and the Licence and Legal FAQ)
- Geofabrik extracts terms: [NOT FOUND] ([memory, unverified]: free download server, data ODbL, bulk downloads asked to be considerate).

### (2) Google Open Buildings
- Dual licensed: **CC BY 4.0 and ODbL v1.0**, the user picks. Made from high-resolution imagery; the temporal dataset uses Sentinel-2. Exact credit wording: [NOT FOUND]. [snippet] https://sites.research.google/open-buildings/ , https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1
- Coverage is Africa, South / South-East Asia, Latin America – not Europe [memory, unverified].

### (3) CORINE Land Cover / Copernicus Land Monitoring Service
- "Full, open and free access" under Regulation (EU) No 1159/2013, on the conditions: inform the public of the source when distributing or communicating; do not convey that the user's activities are officially endorsed by the Union; state clearly where data were adapted or modified. [read] https://raw.githubusercontent.com/ajnisbet/opentopodata/master/docs/datasets/eudem.md (same CLMS terms, quoted for EU-DEM); [snippet] https://land.copernicus.eu/api/en/products/corine-land-cover/clc2018
- Credit pattern used for CLMS products: "Produced using Copernicus data and information funded by the European Union – EU-DEM layers" [read] joerd file; the CORINE-specific English line: [NOT FOUND] ([memory, unverified]: "© European Union, Copernicus Land Monitoring Service <year>, European Environment Agency (EEA)").
- CLC 2018: 100 m raster / vector, Europe. [snippet] same. Commercial yes.

---

## L. Almanac for checking a sun-position calculation

- **JPL Horizons:** free public system, no login; web API `https://ssd.jpl.nasa.gov/api/horizons.api` (GET, settings as URL parameters), file API `https://ssd.jpl.nasa.gov/api/horizons_file.api` (POST); observer tables give azimuth and elevation of the Sun for a site and time span, extra-precision option. Formal terms / "public domain" statement: [NOT FOUND]. [snippet] https://ssd-api.jpl.nasa.gov/doc/horizons.html , https://ssd.jpl.nasa.gov/horizons/manual.html
- **USNO:** Astronomical Applications data services have an API (https://aa.usno.navy.mil/data/api) whose results "can be embedded within a web page or mobile application". The "Sun or Moon Altitude/Azimuth Table" page itself and current terms: [NOT FOUND]. An archived 2004 USNO notice: "all information presented on these pages is considered public domain and may be distributed or copied unless otherwise specified", credit requested. [snippet] https://aa.usno.navy.mil/data/api , archived notice via webharvest.gov
- **NREL SPA (now "NLR"):** the C code is downloadable only after accepting NREL's licence and registering; pvlib states: "Due to licensing issues, the SPA C files can _not_ be distributed with `pvlib-python`. You must download the SPA C files from the NLR website (https://midcdmz.nlr.gov/spa/)". [read] https://raw.githubusercontent.com/pvlib/pvlib-python/main/pvlib/spa_c_files/README.md ; [snippet] https://midcdmz.nrel.gov/spa
- Re-implementing from the paper is established practice: pvlib ships its own implementation, "Calculate the sun's position using the NREL Solar Position Algorithm (SPA) either using numpy arrays or compiling the code to machine language with numba", in `pvlib/spa.py` under pvlib's BSD 3-Clause licence. [read] https://raw.githubusercontent.com/pvlib/pvlib-python/main/pvlib/spa.py , https://raw.githubusercontent.com/pvlib/pvlib-python/main/LICENSE . Paper: Reda & Andreas, NREL/TP-560-34302 (doi:10.2172/15003974). [read] the README above
- So: do **not** ship NREL's `spa.c`; write the algorithm from the report (or study pvlib's BSD code, keeping its notice if code is copied).

---

## Things that contradict common belief, and gaps

1. TOP10NL / BRT is CC BY 4.0, not CC0 – only AHN, BAG and BGT are CC0.
2. Only the **2016** EOX cloudless mosaic is free for commercial use; every later year is non-commercial.
3. FABDEM is not usable commercially without Fathom's licence, and it is share-alike.
4. Google Earth / Earth Studio: no advertising or promotional video at all, and the credit may not be moved to the end credits.
5. Esri World Imagery is not "free with attribution" for monetised output; Esri's permission is needed.
6. Maxar Open Data is CC BY-NC.
7. OSM: the OSMF has no 3D example; respected community voices call scene geometry from OSM a derivative database. A rendered picture or video is a Produced Work (credit only); a mesh file handed to a client is the open question, and ODbL 4.6 would then oblige offering the derived data or the method.
8. Copernicus DEM GLO-30 gaps (Armenia, Azerbaijan, Moldova) were lifted in the Dec 2023 release, but older mirrors may still lack them.
9. Hamburg's and Bavaria's open geodata need a credit (dl-de/by-2-0, CC BY 4.0); NRW's and Berlin's do not (zero).
10. Not confirmed today and still to check at the source: Denmark's current licence and credit line; PDOK fair-use numbers; Open-Meteo's price; the OSMF film/video and artwork attribution text; ERA5 account rule; AW3D30 redistribution; exact Kadaster, IGN and USDA credit lines; Geofabrik's terms; Horizons / USNO formal terms.

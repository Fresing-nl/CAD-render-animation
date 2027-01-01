# 0993l – Far land, Dutch detail and weather

**Keep the credit with the particular layer and date.** A licence for Dutch ground heights cannot clear a roof mesh or a photo of the same square. Store the dataset, edition, footprint, request time, source page, terms, credit and changes with each saved result. Show the relevant lines with each exported picture, film or map. Keep them with a travelling project too.

**Evidence.** Opened means the linked repository record or implementation was read here. A search extract is the earlier study's extract. The network policy prevented a fresh reading of the publishers' terms. The exact strings below identify existing or previously recorded credits. **Current permissions remain unverified.**

## Dutch detail · 0863f

| Layer | What to request | Licence and storage evidence |
|---|---|---|
| Ground | [AHN DTM](https://data.overheid.nl/dataset/47567-actueel-hoogtebestand-nederland--ahn--dtm) bare ground, [DSM](https://data.overheid.nl/dataset/36461-actueel-hoogtebestand-nederland-dsm--ahn4-) includes objects. [Search extract](../../0636/LICENCES.md#L56-L63) gives 0.5 m. Ask [WCS](https://service.pdok.nl/rws/ahn/wcs/v1_0?service=WCS&request=GetCapabilities) for coverage IDs, then subset a coverage or take intersecting ATOM tiles. | [Opened coast report](../../0873/COAST-NL.md#L55-L66) records CC0 1.0 directly from the service for AHN4 ground. No mandatory credit under CC0. The optional [app line](../../../fresing_render/core/place_nl.py#L149-L151) is “Land heights: AHN (CC0)”. Use DTM below buildings to avoid lifting them onto their own roofs. |
| Roofs | [3DBAG](https://3dbag.nl/) tiles intersecting the square. [Search extract](../../0636/LICENCES.md#L76-L78) lists LoD 1.2, 1.3 and 2.2. Choose the last for roof planes. Count a boundary building once by ID. | [Opened prior reading](../../0636/LICENCES.md#L72-L77) of the [publisher's text](https://raw.githubusercontent.com/3DBAG/3dbag-docs/master/docs/en/copyright.md) records [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep attribution and licence, identify changes in copies and exports. |
| Aerial RGB | [WMTS capabilities](https://service.pdok.nl/hwh/luchtfotorgb/wmts/v1_0?request=GetCapabilities&service=WMTS) → fixed year, layer, matrix set, level, row and column. [Opened track study](../../0904/REF-track.md#L765-L776) reports 8 cm nationwide, 5 cm locally. [Search extract](../../0636/LICENCES.md#L89-L94) gives 25 cm alternatives. | [2026 catalogue](https://data.overheid.nl/dataset/77581-luchtfoto-beeldmateriaal-2026-5cm---8cm-rgb-open-data) was a CC BY 4.0 search extract. Exact provider line unknown. Hold bundling and offline copies pending the edition's terms. Avoid Quick and unclear [2017 and 2020 layers](../../0636/LICENCES.md#L89-L94). |

Digital credit recorded for roofs is [© 3DBAG by tudelft3d and 3DGI](https://docs.3dbag.nl/en/copyright). Place it bottom right on a browsable map. The [same reading](../../0636/LICENCES.md#L74) recommends “3DBAG by 3D geoinformation research group (TU Delft) and 3DGI” with 3dbag.nl in print.

**Ground request.** [Opened request builder](../../../fresing_render/core/place_nl.py#L192-L207) generated [this GeoTIFF request](https://service.pdok.nl/rws/ahn/wcs/v1_0?service=WCS&version=1.0.0&request=GetCoverage&coverage=dtm_05m&crs=EPSG:28992&bbox=92069,436703,93112,437746&width=1043&height=1043&format=image/tiff) offline here for a 1 km square at 51.92° N, 4.48° E. [Previous live trials](../../0873/COAST-NL.md#L55-L66) got 0.04–1.9 MB at 1 m spacing. Split around 2000 samples per side. [Check NAP against EGM2008](../../0802/HEIGHT-API.md#L43-L47) at the far join. The [Dutch transform error reached 21 cm](../../0873/COAST-NL.md#L76-L77), several high-resolution photo pixels.

**Memory estimate.** Per square kilometre, [0.5 m heights](../../0873-dutch-coast.md#L100) take 16 MB as four-byte floats. [RGB at 25 cm](../../0636/LICENCES.md#L89-L94) takes 48 MB, [8 cm and 5 cm](../../0904/REF-track.md#L770) take about 469 and 1200 MB respectively. Area divided by pixel area times three bytes, before mipmaps. Crop high resolution to close shots. Roof tile sizes, current roof API and service quotas unverified.

## Far land · 0863d

[Opened prototype](../../0636-study-real-place.md#L264-L269) used 20 m spacing to 5 km and 150 m to 30 km. Stitch the inner edge to the detailed ground. Use canopy colour in the distance. Finer output spacing cannot recover missing survey detail.

| Layer | How to ask and size | Rights evidence |
|---|---|---|
| Surface heights | [GLO-30](https://copernicus-dem-30m.s3.amazonaws.com/) includes canopy and roofs. [Opened tile rules][tiles] select 1° files, then HTTP byte ranges. [Opened measurements][sizes] at 30 m source spacing read 1.0 / 3.8 MB for 1 / 10 km sides. | [Earlier licence reading](../../0863-a-real-place.md#L151-L156) and [current notice][credits]. Keep the full credit and disclaimer. Check original tile redistribution separately from rendered terrain. |
| Land cover | [WorldCover](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/) classes. [Opened][tiles] 3° tiles, window reads, nearest class. [Opened measurements][sizes] at 10 m read 0.1 / 0.3 MB for the same extents. | [Opened prior study](../../0636/LICENCES.md#L29) records CC BY 4.0. Keep licence, source and changes with derived layers. |
| True colour | [Opened satellite prototype](../../0636/s2.py#L21-L68) lists Level-2A scenes by tile and month, reads metadata, ranks cloud and missing pixels and reads a window of `TCI.tif`. [Estimate at 10 m](../../0636/s2.py#L1-L6) for 10 km square is 3 MB RGB decoded. Check clouds over the chosen patch and mosaic across tile edges. | [Search extract](../../0636/LICENCES.md#L236) of [Sentinel notice](https://sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice) gives “Contains modified Copernicus Sentinel data [Year]” for adapted imagery. Fill in acquisition year. Verify unmodified redistribution separately. |

[Offline tile check][tiles] at the Dutch example above selected [height](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N51_00_E004_00_DEM/Copernicus_DSM_COG_10_N51_00_E004_00_DEM.tif) and [cover](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E003_Map.tif) from different southwest corners. [Live transfer including both layers](../../0863-a-real-place.md#L153-L156) took 3.5–4.4 MB for 1 km². Budget transfers separately from decoded samples.

### Existing credit lines

[Opened output formatter](../../../fresing_render/core/place_store.py#L799-L827) run on [the current source table][credits] produced these lines, including the parenthetical links.

- © OpenStreetMap contributors (openstreetmap.org/copyright)
- Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved (dataspace.copernicus.eu)
- © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium (esa-worldcover.org)

The [DEM note][credits] goes into the file's per-source section only. “The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.” Check required placement before exporting a standalone image.

**Map geometry.** [Opened request](../../../fresing_render/blender/place_fetch.py#L666-L681) posts a form field named `data` with [south, west, north, east](../../../fresing_render/core/place_store.py#L302-L313) to [Overpass](https://overpass.private.coffee/api/interpreter). Roads, buildings and water vary with survey coverage. [Earlier trial](../../0863-a-real-place.md#L153-L156) took 4 MB including terrain and cover for a 500 m square. [Server terms recorded here](../../0863/FETCH-API.md#the-map-server) exclude military use. [OSM rights](https://www.openstreetmap.org/copyright) are separate. Credit the render. For a shared editable database keep [ODbL obligations](../../0636/LICENCES.md#L23) with the map portion, including any required offer of adapted data. Classification of an exported mesh remains open.

## Weather · 0863h

[Opened brief](../../0863-a-real-place.md#L209-L218) calls for forecasts and manual past conditions. Query a rounded point using [location](https://api.met.no/weatherapi/locationforecast/2.0/documentation) and, where covered, [ocean](https://api.met.no/weatherapi/oceanforecast/2.0/documentation) forecasts. Select by UTC valid time. Check available fields, units and direction convention. The [prototype fields](../../0636/weather_map.py#L27-L32) came from a different provider. Leave absent visibility, wave period or direction editable. Model grid, time intervals and payload sizes unverified.

[Opened earlier reading](../../0636/LICENCES.md#L250-L255) of [licence](https://raw.githubusercontent.com/metno/weatherapi-docs/master/doc/License.md) and [service terms](https://raw.githubusercontent.com/metno/weatherapi-docs/master/doc/TermsOfService.md) records NLOD 2.0 and CC BY 4.0 by default. Suggested credit “Data from MET Norway” or “Based on data from MET Norway”. Identify app and contact, truncate coordinates to at most 4 decimals, respect Expires and revalidate with If-Modified-Since. Above 20 requests/s **across the application** needs agreement. Preserve the selected forecast for replay, separate from the live cache.

## What to keep out

- No bulk or offline [public map tiles](https://operations.osmfoundation.org/policies/tiles/) per [prior search extract](../../0636/LICENCES.md#L24). Keep authorised vector answers separately. Avoid commercial use of the [alternative free forecast endpoint](../../0636/LICENCES.md#L31).
- Exclude [commercial basemaps and non-commercial mosaics](../../0636/LICENCES.md#L237-L243) from bundled textures, caches and sold scenes absent specific rights. A viewable web layer alone gives no redistribution evidence.
- [Opened storage design](../../0863/FETCH-API.md#L39-L53) keeps permitted windows and credits beside the project. Get consent for new hosts. Never send project contents. Check changes of year, provider and licence before reusing a credit.

No provider responses fetched here. No photos verified. [Brief-based view estimates](../../0863-a-real-place.md#L5) at 2 m need local materials, at 5 m roof and paving edges, at 30 m roof outlines and ground alignment. Use the satellite layer on the horizon. Vehicle dimensions and weights do not apply.

Second AI · GPT-6 · 29 Dec 2026. Brief requested GPT-6.3 Astra · High. Actual picker and effort unavailable. High suits the rights and data checks.

[tiles]: ../../../fresing_render/core/place_store.py#L316-L346
[sizes]: ../../0802/HEIGHT-API.md#L75-L82
[credits]: ../../../fresing_render/core/place_store.py#L71-L102

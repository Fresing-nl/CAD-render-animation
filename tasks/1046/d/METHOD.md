# What the numbers mean

**A test of what the building core can express.** I read five Commons photographs in this chat, using the AI as a stand-in for the user's linked reader. I set the front divisions by eye, then measured pixel strips in memory. I checked the Bath rhythm against a listing. The same observations were the instructions for the edited houses and the key for scoring them. The last column therefore measures transfer of labels. It cannot measure recognition accuracy. There was no independent annotator or live customer AI session.

[Pictures and originals](../../1046_page/d/README.md) · [30 rows](data.csv) · [rights](SOURCES.md)

| Street | Known out of 100 | Map material matches | Core matches | After edits | Dark runs right | Median colour right |
|---|---:|---:|---:|---:|---:|---:|
| Telč | 90 | 7/29 | 38/90 | 90/90 | 1/10 | 6/10 |
| Bath | 100 | 0/30 | 64/100 | 100/100 | 1/10 | 0/10 |
| Nyhavn | 90 | 12/30 | 41/90 | 89/90 | 0/9 | 5/10 |
| Total | 280 | 19/89 | 143/280 | 279/280 | 2/29 | 11/30 |

On just the same three material fields the row generator matched 29/89 and the edits 89/89. Blank fields never earn points. Absences are easy wins. For example, the generator gets 29 balcony answers right by placing none. The one miss after editing is H05, where I left a projecting detail out because its depth and support were unclear. Counting it as a balcony is itself uncertain.

## Read the CSV

Each of seen, guess and edited holds ten characters. A hit is an equal character at the same position, excluding ? in seen. Map code contains positions 3, 4 and 6. The CSV keeps each house's numerator and denominator.

| Position | Meaning | Core hits / known |
|---|---|---:|
| 1 | apparent full levels to eaves, including street level, excluding attic | 14/30 |
| 2 | bays in first upper row | 12/29 |
| 3 | face apparent finish b brick, r render, s dressed stone | 4/30 |
| 4 | dominant colour r red/brown, w white, y yellow, c cream, B blue, d dark, p pink | 7/30 |
| 5 | frame w light, d dark | 16/21 |
| 6 | roof R red/orange, D dark/grey | 18/29 |
| 7 | raised gable towards street, 1 yes, 0 no | 22/30 |
| 8 | projecting balcony, same convention | 29/30 |
| 9 | ground h ordinary entrance, a arcade, g carriage gate, ? obscured | 10/21 |
| 10 | street roof dormer present | 11/30 |

These coarse categories hide errors. Stone columns are missing in Bath. Telč has shaped parapets and arches, represented by triangles and rectangular open bays. A gable can conceal a roof running the other way. The red roofs are drawn as tiles and dark roofs as slate for the exercise. Neither is proof of the material. Frame colour says nothing about timber versus plastic. A shop or door behind a canopy stays unknown, even when the generator draws a door.

**Check outside the scoring key.** The [Bath listing](https://historicengland.org.uk/listing/the-list/list-entry/1394736) describes three storeys, dressed stone, dormers and four-window fronts at 14–17. I used the run towards the middle, modelled as 25 through 16, with two four-bay fronts. The strips are approximate samples of that arc, not surveyed house boundaries. [Nyhavn 67](https://en.wikipedia.org/wiki/Nyhavn_67#Architecture) gives three bays but five floors above a high cellar. [Nyhavn 63](https://en.wikipedia.org/wiki/Nyhavn_63#Architecture) gives exposed brick and dormers but three stories over a high cellar. The photo reading gave four rows on each. On these five external checks the reading agrees on three and differs on both floor counts. Keep both readings as visible rows only. A high cellar and a roof floor can each shift the count by one. Do not write a storey count into a register field.

## Repeat the picture sums

Use the linked Commons files at 1920 pixels wide. In CSV order T0 is the square, R13 the crescent, C5 the harbour group, A0 and D0 the individual views of 67 and 63. Crop origins as fractions of image width and height are (.34,.33), (.25,.44), (0,.13), (0,0), (0,0). Round to nearest pixel. Multiply strip coordinates in the CSV by 1920/1100 for C5, 4.8 for A0 and D0, otherwise 1. Round. Right and bottom are exclusive. Strips were hand picked and can cross plot boundaries.

Take per-channel medians and choose the closest RGB by Euclidean distance among w eeeae2, y e5c074, p e6b7b2, c dcc5a4, r ab5140, B 7198b8, d 42454a. These are also the colour choices for the drawings. Average RGB equally for brightness. Count runs of adjacent columns whose mean is below the strip mean minus 0.35 times the strip's pixel standard deviation. H10 gives 39 runs for five bays. Glazing bars, columns and masts break this very simple rule. Bath stone measured in shade never matched the cream swatch. More advanced vision was not tested.

## Repeat the models on c80ccb751

* First row of each drawing is a neutral 9 m block at the CSV width and 12 m depth. These dimensions and the 0.32 m drawing gaps are assumptions. No actual parcel or measured height was imported.
* Separately, run real-place **place_fit.dress** on Workshop rectangles of those dimensions, eaves 9 m, pitched 31°, no material tags. Each street starts at (0,0) and advances in x. Keep the two returned materials. This current map path has no comparable bay prediction. Its choices depend on location. Moving the origin east by 110, 220 and 330 m yielded respectively 19, 38 and 21 matches out of 89. Do not generalise one street's score.
* Second row uses **building_gen.make** on local rectangles, row, front 0, year 1800, three storeys. Seeds 1–10 town, 11–20 Bath and 21–30 harbour. No exact 1800 row fit from **building_styles.fitting** in CZ, GB or DK. I chose plain for CZ and DK, gb_byelaw for GB. This is a fixed control, not a live country selector.
* Last row regenerates with apparent floors, 3.5 m ground and 3.1 m above. Set main wall rows, looks and roof, then round trip through **building.to_data/from_data**. Count placed upper openings with **building.openings**. All 60 variants passed **building_check.check**. The first attempt failed on five attic windows. A 0.70 × 0.85 m opening at 0.58 m sill fit. **tools/building_sheet.py** draws all three rows at a common scale per sheet. No Blender render or photographic texture.

For instance T06 has rows `OO`, `WWWW`, open bays below four 1.22 × 1.80 m two-leaf windows at 0.78 m sill, `render_smooth #ab5140`, `timber white`, `tiles_pan red`, gable ends 0 and 2. Bath uses sash windows. Keep a separate slot per floor and bay. Use D for a confirmed entrance, G for a carriage gate, S for a clear display window and B for a confirmed balcony door. Leave unknown slots at their previous values. The trial uses default doors where hidden. A future reader should return a confidence and source for each suggestion, never a business name or sign.

# Waves on a shore – hand-over note (task 0842a)

For **0842b** (the sea draws the surf) and **0842c** (wet sand, a coast that changes). One module, Python + NumPy, no
Blender: `fresing_render/core/shore.py` (`Q` below), on `core/terrain.py` (`T`), `core/water.shore` (`W`) and
`core/sea.Spec` (`S`). Tests: `tests/test_shore.py`, `tests/test_shore_breakers.py` (the independent tester's).
Metres, seconds, radians; maps are `[row = y, column = x]` float32, row 0 = south, point (i, j) at
`x0 + j step`, `y0 + i step`.

## 1. Making them

```
Q.make(t, level, spec, *, shore=None, old=None, groups=12, step=None, tick=None) -> Maps | None
Q.steps(…same…)            the same as a generator: yields (done 0…1, words) after each piece, returns the Maps
Q.key(t, level, spec, …)   a name for the cache file; "" = no coast here, nothing to make
maps.save(path); Q.Maps.load(path) -> Maps | None       (None: not there, damaged, or of an older VERSION)
```

- `t` = the terrain, `level` = the sea's still level (`fr_waterline_z`; there is no second one), `spec` = what
  `maker_water._sea_spec(scene)` gives. Pass `shore=` when `maker_water.shore()` has it already (saves 0.1–0.5 s).
- **None = no coast** (all water, all land, no waves): draw the open sea as today, make nothing.
- **Stop:** `tick(done, words)` returning False, or just not asking `steps` on. ~60–70 pieces for 1 km², the longest about 1.5 s.
- **The file goes in the cache folder**, `<key>.npz`, ~21 MB for 12 groups on 1 km² (never in the project).
- The same input gives the same maps, bit for bit, on one machine.
- **Times** (web machine, one core): 1 km² 8–9 s (map points 4 m apart); with 9 piers or 12 islets in
  it 10–11 s; 260 m site about 4 s (2 m).
- `groups=24` halves the difference with "every row on its own" (below) and takes about 1.7 x as long.
- Refused with `Q.ShoreError` (a `T.TerrainError`): settings, level, `groups` or `step` that are no numbers, and a `shore=`
  made for another ground or level.
- Warnings in words (a hollow behind the beach …) are `W.shore(…).warnings`: ask there, the maps do not keep them.

### After a change of the ground

`old=` the maps from before. What is made again:

| Change | Made again |
| --- | --- |
| Dry ground more than ~24 m from the water, or more than 1 m above it before and after | nothing (`key` stays the same) |
| A place deeper than a group feels (0.9 x its deep-water length), or that none of its rays came near | not that group |
| Any other place in the water, the shoreline, the ground's edge | that group whole; breaking and run-up always |

`Maps.made` lists the groups worked out. **Be honest in the text:** a trench in the surf changes nearly every group, so
it takes nearly the whole time again. A part of a group is never patched: a ray that is bent lands somewhere else, and
what it left behind is not known from the map. The result with `old=` is bit for bit the one without (tested).

## 2. Drawing the water

`Maps.height(x, y, t)` is the reference: what the scene must draw. Per row n of `maps.rows` (the same rows, order, phases
and amplitudes as `S.drawn(spec).rows`), group `g = row_group[n]`, all maps read bilinear:

```
open  = k (dx x + dy y) + phase - omega t                       today's sea
row   = amp K[g] sat sin(open + dphi[g] + row_dw[n] tau[g] + row_da[n] turn[g])
row   = amp min(K[g], 1) sat sin(open)                          where row_short[n] (waves under 20 m: only their height)
z     = fade x sum(row) + (1 - fade) x sum(amp sin(open))
```

- **`fade`** is 1 on the ground and 0 at the outer edge of a 64 m wide apron round it: from there on it is the open sea's
  own formula, so there is no step. Draw the open sea outside the maps.
- `omega` is the row's own (the current is in it); `rows.wave` is the frequency in the water, only for the maps.
- **Per group two textures are enough**: (dphi, K, tau, turn) as one RGBA float image each. **Filtering:** `dphi` is
  continuous but reaches hundreds of rad; keep 32-bit floats. It jumps where two wave trains meet (behind an island,
  along the middle of its lee); K goes down there as far as the jump asks
  for (not always to 0), so the drawn water is at most 1.8 x as steep as the open sea's (tested at an island and a level bed).
- **Slopes and normals:** differentiate the drawn height (or `open + dphi…`); near the beach the wave vector is
  k d + grad(dphi), up to 5 x the open sea's.
- **Not in here:** the crest push (`chop`), the waves' lean and the rollers' shape (0842b's own work). Waves stand up by K
  and `sat`; at `white` > 0 they break.

| Map | What |
| --- | --- |
| `hs` | significant height after breaking, m (never over 0.78 x depth) |
| `sat` | share of the height left after breaking |
| `white` | white water 0 … 1: the share that breaks, 1 = as high as the depth allows; thins out over 25 m |
| `depth` | the water's depth as the waves feel it (≤ 0 = dry) |
| `setup`, `swash`, `r2`, `near` | run-up within 60 m of the waterline (`near`): metres above the still level |
| `lit` | per group: where its waves come straight (not round an end) |
| `peak` | the main group. A crest passes where `sin(peak_phase - peak_omega t) = 1`: rollers and foam move with it |

`Q.swash_level(setup, swash, phase, omega, t)` = the water's edge on the beach at time t: the wet sand of 0842c reaches
`r2` at most (2 % of the waves reach higher).

## 3. How it is worked out, and how good it is

- **Groups.** The 64 rows go into 12 groups by period (12 %) and direction (12°); `tau` and `turn` carry each row's own
  phase to first order. Against every row on its own (North Sea, the test coast): heights within 1–3 %; the water
  surface itself differs by 14 % of its size in water over 8 m deep, 30 % in 1–8 m (24 groups: 7 % / 14 %). Each row
  is still a whole, continuous wave – it stands a little elsewhere.
- **A straight beach** (1 : 30, 20 m and 30 m deep, waves up to 60° off): phase within 0.002 rad of Snell's law, height
  within 0.3 % (99 of 100 points; the worst 0.4–0.6 %). At 75° the same; at 85° the coast's end at 1 km shows.
- **A coast askew on the ground** goes on along itself past the ground's sides (from where its waterline leaves the ground to
  where it comes back), so a straight beach stays straight at any angle. A headland (its waterline leaves on one side, or it
  has the sea nearly all round) has open sea round it.
- **Ground with the sea all round** lies in water as deep as its own edge: it does not bend the waves by its outline.
- **Waves along the shore, at exactly 90° and from the land** give full maps. The coast is taken to go on as it is for
  1 km; from the land only what the wind makes anew on the way out (JONSWAP's fetch law).
- **Round an island or breakwater:** where a ray hits land and the one beside it runs on, a fan of rays starts at that
  end. Its height is Fresnel's integral for a half-plane, argument = how much longer the way round is; the two ends of
  one obstacle add up, behind several the most open one counts; the lit side dips to half on the shadow line and comes back to 1. Against Sommerfeld's exact
  numbers behind a 300 m breakwater: within 0.07 of the open wave. At most 10 ends per group and 48 over all groups (by
  energy, the longest shadows first): among a dozen islets a weak group's smallest ends are left out. Not in it: the wiggles on the lit side, waves thrown
  back by a wall, the crossed pattern where two trains meet (the first one there counts).
- **Breaking:** Baldock et al. 1998's energy loss along the main group's rays, breaker height 0.73 x depth, so waves go
  on smaller behind a bar. Hs is capped at 0.78 x depth (0597's rule).
- **Run-up:** `W.runup` per 4 m of shore from the waves that get there. Note `r2` **already holds the set-up** and counts
  from the still level (see the report's wish for `core/water.py`, which adds it twice).
- The run-up formula was made for beaches: a slope over 1 : 5 (a quay, a cliff) is taken as 1 : 5, else it says 38 m.
- **What still shows:** inside a small lagoon or harbour the height is spotty near the shore; the edge of the swash can
  step a few metres along a coast that lies askew on the map.
- A wall or cliff is steeper than 1 : 2 beside the water: rays do not bend on it. A wall thinner than the grid stays a
  wall.

## 4. The formulas, read again (22 Dec 2026)

The papers themselves could not be opened from here (their sites are blocked by the session's network): what was read is
named, and what could be checked by numbers was.

| Formula | Read in | Kind |
| --- | --- | --- |
| Run-up, Stockdon et al. 2006: R2 = 1.1 (0.35 b sqrt(H0 L0) + sqrt(H0 L0 (0.563 b² + 0.004)) / 2), and 0.043 sqrt(H0 L0) for an Iribarren number under 0.3; H0 in deep water, from the still level, **set-up inside** | [py-wave-runup, models](https://py-wave-runup.readthedocs.io/en/latest/models.html) | the code of an open package, not the paper |
| Breaking, Baldock et al. 1998: D = ¼ α Qb f (Hb² + Hrms²), Qb = exp(−(Hb / Hrms)²) | [XBeach manual](https://raw.githubusercontent.com/openearth/xbeach-docs/master/source/xbeach_manual.rst) | a model's manual |
| Breaker height 0.73 x depth (Battjes & Stive 1985's mean, SWAN's default) | [arXiv 1705.00559](https://arxiv.org/pdf/1705.00559) | only a search result's summary |
| 0.78 (McCowan) is the height of **one solitary wave** over the depth, not Hs. Here it is only the ceiling on Hs, as in 0597 – on the high side | – | kept from 0597 |
| Waves off the land, JONSWAP: ωp = 22 (g² / (U F))^⅓, g Hs / U² = 0.0016 sqrt(g F / U²) | [Manchester, wave statistics](https://personalpages.manchester.ac.uk/staff/david.d.apsley/lectures/hydraulics3/WavesStatistics.pdf) | lecture notes |
| Round an end: Fresnel's integral, Abramowitz & Stegun 7.3.32–33 | – | checked against the integral itself, within 0.004 (`test_the_knife_edge_is_the_fresnel_integral`) |
| Refraction, shoaling | – | checked against Snell's law, worked out apart from the module (`test_a_straight_beach_is_the_closed_form`) |

# Smooth surfaces: the check, and how a smooth surface is drawn (task 0891b part 2)

Owner, 25 Dec 2026: "there are some bumps/not fine curves. This should be made nice. And a check for these kinds of surfaces around the machine."
**The code is on branch `claude/blissful-goodall-75q6rt`, commit `b008c1a2c` or newer:** merge that branch until 0891b is on `main`.

## Use the check, before the owner sees anything

```bash
~/venv/bin/python tools/smooth_check.py <what> --level close --most 20 --pictures <folder>
```

`<what>` = a machine's id (`forklift_diesel`), `frame:diesel_3_5t` = a machine put together from its pieces, a vehicle design's id, or `package.module:function` that gives `Part`s (boats). `--only <word>` = pieces with that word in the name, `--views rear_left,left` = only
those sides. Run it at `close` and at `near`. It gives a list, worst first (place, size, piece), and pictures: **stripes_…** = dark gloss under long striped lights, where a good surface shows stripes that run in
even curves; **map_…** = grey, faults red; **close_…** = the four worst places. Look at the stripes too: the list is only as good as its limits.

| Fault | What one sees | Limit |
| --- | --- | --- |
| `steps` | flat – kink – flat round what should be one corner | 3.5° |
| `dent` | in and out again | 2.5° |
| `light` | the shine (`N`) says another way than the surface runs: streaks, wedges, a dome on a flat face | 6° |
| `edge` | an edge that should be one line wavers | 2.0 mm |

Limits are set so that a true cylinder, ball and ring give nothing and the forklift's old back gives over 100 places. Not a fault: a corner that turns more than 10° at once, a step deeper than 7° (someone drew it), what
no one can see from outside, a place shorter than 5 cuts (5 cm), pieces under 7 cm. What is rough or ribbed on purpose is in `MEANT` with its reason: add yours there **with a reason**, never to hide a bump.
What the check does not see: a wrong shape that is smooth. That is what the photos beside it are for.

## Draw it smooth – never more triangles or a softer light over a bad curve

1. **Long lines** (a counterweight from above, a wheel arch, a roof): few points read from the real one, then `faired(points, off, bow=True)` in `machine_kit.py`: the bend changes as evenly as it can and goes one way only; it may
   pass a point by `off` (7 mm). Never arcs and straights put end to end.
2. **Corners of an outline:** `soft(points, r)` for a body (`ext`); its bend starts and ends at nothing. `rounded` only for cut plate (`slab`).
3. **A step in the skin** (a shoulder, a flare): `ease(x)`, not `smoothstep`. Its height may run along the machine, but as one `ease` of one coordinate. Two skins that differ all round = two outlines, eased one into the other.
4. **Cuts that meet a skin:** `less(a, b, r)` / `meet(a, b, r)` with one `r` ≥ 12 mm where one looks; keep the cut's edge 25 mm away from a shoulder or let it run right through, never along it.
5. `cast(…)` makes the triangles even by itself: `even=1` = painted skins and big covers, 2 = black and grey castings, 0 = rough iron. About three times the triangles of a plain cast at `even=1`: spend it on what one sees.
6. **Pressed, turned and boxed pieces:** inside `flats_keep()` (`kit.py`; machines have it) a flat face keeps its own shine and the bevel beside it does the turning. Trucks, vans and boats do not have it yet: 0910 decides.
7. **Too many triangles?** Thin what is hidden or small (chains, nuts) at its source. `fewer` thins what is left over the limit, and thinning a curved piece brings bumps back: run the check on the finished machine, not on one piece. Pieces of the frame that need more than their kind's limit say `budget=(close, near, light)`
   (`tasks/0891/MACHINE-API.md`).

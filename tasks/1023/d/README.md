# 1023d · Crane rope checks

## AT-40 before the change

Repeated on the finished 1023a branch at `ccce9b7a8`. At rest the checker returned exactly 15 findings on the 291 parts including the drawn rope. The numbers are the checker's zero-based indices.

| Parts | Count | Measured | M5 minimum for 16 mm rope |
| --- | ---: | --- | --- |
| #234, #236, #244 guide rollers | 3 | 128 mm pitch diameter | 320 mm |
| #250–254 head sheaves | 5 | 311.8 mm | 320 mm |
| #266–270 block sheaves | 5 | 311.8 mm | 320 mm |
| #216 winch drum | 1 | Departure 12.8° off tangent | |
| #234 foot roller | 1 | Arrival 28.2° off tangent | |

With Luff 61.5°, Hoist 19,359.6 mm and the other joints at zero, five falls cross #2 CARRIER DECK at x = 4,187 mm and five cross #159 OUTRIGGER BEAM FR at x = 4,499 mm. The hook saddle is 8,149 mm below ground. This reproduces the travel finding but excludes that pose from the working sample. Reducing the hoist to 11,209.425 mm leaves the saddle 1 mm above ground and still gives all ten crossings.

Run from the root with the project's Python, using a separate output directory per pose.

```sh
python tools/build_check.py mobile --out /tmp/at-rest
python tools/build_check.py mobile --pose '{"Luff":61.5,"Hoist":19359.6}' --out /tmp/at-below
python tools/build_check.py mobile --pose '{"Luff":61.5,"Hoist":11209.425}' --out /tmp/at-above
```

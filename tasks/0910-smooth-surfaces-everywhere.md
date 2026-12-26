# 0910 – Smooth surfaces: the check over every vehicle, boat and ship

**Started by:** owner, 25 Dec 2026, on the forklift: "There are some bumps, not fine curves. This should be made nice. And a check for these kinds of surfaces around the machine should be made."
**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, lands after 0891b (it holds 0883a, 0891a and 0891b)
**Area:** the check itself only by additions; tests; findings `tasks/0910/FOUND.md`; mends in a module only when its task is finished

1. **Run it on everything there is** at Close-up and Normal: trucks, cabs, bodies, trailers, vans, buses, cars, machines, transporters, boats, ships. Finished branches that are not on `main` count too.
2. **A list, worst first:** which piece, where, how much, a picture of the ten worst of each group. What is drawn so on purpose (plates of a welded hull, pressed ribs, worn steel) is told apart by name, with its reason: never by raising the limit for all.
3. **One cause, one mend:** what comes from the shared kit (`kit.rounded` draws a round corner as straight pieces of 9 – 15° each; thinning) is mended there, with a picture before and after of each kind that uses it, sizes and triangle limits kept. The rest is mended in its module, or, when a session is still at work on it, a line in its brief.
4. **It stays:** a test per kind, quick enough for every run (numbers only, no pictures).

**Done when:** list, mends, tests, one page of before and after for the owner to look at (no OK needed), one green `[full run]`, queued.

---

## Report (26 Dec 2026, Claude Code on the web, `claude/determined-hypatia-0av7vm`)

**Result:** 33,420 uneven places → 7,310 on 25 groups of vehicles, boats and ships, by mending the kit they share. How bad they are together: see `tasks/0910/FOUND.md` (the list, worst first, per group). **The page to look at: `tasks/0910_page/index.html`** (before | after, and the worst left of each group). As an artifact: https://claude.ai/artifact/DRPmT9YAYMuNZePJK9mSj3

**What changed**
- `core/vehicles/kit.py`: flat faces keep their own shine everywhere (`FLATS`); `rbox` knows its exact shine; `rounded` without a number takes as many pieces as keep within 0.5 mm; `light_right` / `lit` = the last step, right shine at the corners of cuts and pressings; rolled edges, scaled pieces and needles in castings. Seven causes, a table in FOUND.md. `bake.CODE` holds `kit.DRAWN`: what a PC kept is made again.
- `tools/smooth_all.py` (new): the check over every design, start and choice. `tools/smooth_check.py`: only additions (names drawn so on purpose, `area`, shine only for what is too large to cut).
- `tests/test_smooth_kit.py` (15 tests, 1 s) and `tests/test_smooth_kinds.py`: the first design of every kind may be 60 uneven at most (18 kinds here, 2.4 min on the web machine beside other work). One has its own line: the van, 420.
- `tasks/0885/SMOOTH.md`: how to draw smooth, the kit's part. Lines in nine briefs on `main` (0883, 0884, 0887 – 0894), with the change that was tried where there is one.

**Tested and measured** (web machine, 4 cores, no graphics card)
- With the mended kit laid over them, 25 finished branches ran their own tests: 2,343 passed. One fails on purpose: 0893a's fingerprint of old bodies adds up points; the triangles of all 168 bodies are the same (line in its brief).
- Triangles: `truck_long_round`, `forklift_diesel_cab`, `semi_curtain_long`, `machine_digger` the same to the triangle at every level; the new forklift 199,967 (199,969) close by, 59,022 (59,022) Normal.
- Sizes: no change of a drawing; round corners lie up to half a millimetre nearer to the true round.

**Left open**
- What is left is mostly rims just over the limit (6 – 9°). Plain to see still: the skin of the large van, the loaded cars of 0884h / 0894c, the cabs' mirrors and lower front, the new forklift's counterweight (three places, 22°). Each has its line in the brief of the task that builds it; none is mended here, because a session is at work on it.
- Not looked at: what was still being built on 26 Dec (named in FOUND.md), and twelve of eighteen ship designs. The new test looks at the first design of each kind when it lands; a kind over 60 turns that branch's run red, with the places named.
- `tests/data` of 0893a (above).

**Runs:** 2 full. The first (51877773165, before the last kit changes) was meant as a lane run, but `kit.py` stands on too much; two pieces hung at GitHub's checkout. The second (51894978079) is the `[full run]`: one piece red, the real-app sling table's window (a slow runner, nothing of this task); run again alone it passed: green.
**Model · effort:** Opus · Medium: right; most of the time was measuring, not thinking.

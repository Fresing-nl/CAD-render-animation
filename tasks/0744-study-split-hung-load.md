# 0744 – Study: splitting a machine that hangs in cranes – what the bolts carry, and what each crane must hold first (findings only)

**Who:** worker · **Status:** done – findings (15 Dec 2026) · **Branch:** the session's branch
**Started by:** lead, 15 Dec 2026 (owner 13:1x, an idea from a colleague: two sections of a large machine are unbolted
while one or both hang in cranes or stand on a support frame; show the reaction and bolt forces when the cranes are not
balanced over their sections) · **Model:** Opus · effort High · **Place:** Claude Code on the web, environment
"CAD-render-animation"
**Area:** findings only. Pushes to `main` touch only `tasks/0744-study-split-hung-load.md`, `tasks/0744/`, `tasks/0744_page/`
and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only (`tasks/0744/proto/`, pure Python + NumPy;
a picture from Blender where it helps). No version, no claim, no app code on `main`.
**Not:** building anything into the app; any real machine, lift, company or photo – an invented machine only, nothing
that looks like cable-lay equipment (CLAUDE.md section 6) or the Fresing 400; a verdict "safe" anywhere.
**Running beside it:** study 0743 (project log) and app tasks – no shared files.

## Goal

The owner sees, in plain pictures and checked numbers, what happens when a bolted machine is split while it hangs: which
force the bolts carry, how much each crane must hold before the first bolt goes, and what jumps when the last one comes
out – and can pick how Fresing Render shows this in its lifting plans.

## The case

One machine = section A + section B, bolted at a flange. It hangs in one or two cranes, or A hangs and B stands on a
support frame. The bolts are taken out and the sections part: one is lifted away, the other stays. As long as the bolts
are in, it is one body, and each crane's load follows from where the hooks are – not from what its own section weighs. The
difference goes through the flange. When the last bolts go, that difference is let go at once: a section jumps, drops
or swings, and a crane's load jumps with it.

## Background

- **The app today:** `core/lifting_multi.py` (0609): one load on 2 or 3 hooks, each crane's share, supports that only push
  (`Support`, with a given stiffness), events on one master slider; 4 or more hooks, or three in one line, are refused in
  words because the shares then depend on stiffness. `core/lifting_hang.py` `solve` hangs **several bodies** with legs and
  supports. `tasks/0609/MULTI-LIFT-API.md` is the short description; 0610 – 0612 the app part, the window and the plan
  sheets; 0613 the clip and the 3D page; 0614 / 0615 overhead cranes and hoists; study 0616 cranes on a ship. The load's
  mass and CoG come from the parts (`core/lifting_load.py`); a bolt pattern is recognised in `core/lifting_own.py`, bolts by
  name in `core/fasteners.py`.
- **What is new:** the load is **two bodies with a joint between them**, and the joint's force is a result.
- **The lead's hand sums – check them first, they are your first tests.** Along x: A = 60 t with its CoG at x = 2 m, B = 40 t
  with its CoG at x = 8 m, the flange at x = 5 m; all ropes plumb.
  1. Hooks at x = 2 and x = 8 (each over its own section's CoG): 60 t and 40 t, the flange carries **nothing**.
  2. Hooks at x = 1 and x = 8: crane 1 reads 51.43 t, crane 2 48.57 t. The flange carries **8.57 t** across and **25.7 t·m**
     of bending. After the split crane 1 must hold 60 t and crane 2 40 t (± 8.57 t), and A swings until its CoG is under its
     hook, 1 m to the side. Let go at once and without damping, crane 1's load can overshoot by about the same
     8.57 t again (a weight dropped on a spring) – to ~68.6 t for a moment.
  3. A hangs in one crane at x = 2, B stands on a frame with feet at x = 6 and x = 10: the crane's pull now decides. 60 t on
     the hook = flange free, feet 20 + 20 t. At 50 t the feet carry 40 + 10 t, the flange 10 t and 30 t·m, and A drops
     when the last bolt goes. At 40 t the outer foot is off and the machine starts to tip.
- **What this seems to say (check, then put it in plain words):** with two plumb ropes the shares follow from the hook
  places alone, so hoisting one crane a little does **not** unload the bolts (it only tilts the machine); the hook has to be
  over its own section's CoG. With a frame, or a third rope, hoisting does change it – there a **load-cell target** means
  something. So the app must first say which of the two cases it is.

## Do

1. **The statics, in 2D and 3D:** flange force and bending for every way of holding it: two cranes; one crane + frame
   (the frame's feet only push, and may lift off); one crane carrying both, then a second taking over the section that
   leaves; two cranes on one section (a spreader); three ropes or a frame with many feet (depends on stiffness: give a
   range from soft to stiff, or say it cannot be said). For each: can the flange be brought to ~0, by what (hook place,
   hoisting, sling lengths, ballast, a jack), and to which reading on each load cell.
2. **The bolts:** from the flange force to each bolt (shear, tension, a bolt pattern round its own centre) with a source
   for the method; then the sequence – bolt by bolt, the rest carry more: which order keeps the worst bolt lowest, and from
   where on the remaining bolts are over their limit. Say plainly what is left out: preload and friction (a tight joint hides
   the force until the bolts are slackened), prying, dowels and fitted pins, a joint stuck by rust or paint, the
   weight of an operator's tool. Is a check per bolt wanted at all, or is "flange force near zero" the honest result?
3. **The moment of release:** how far it jumps or drops (the stretch of the ropes, the boom's give), how far it swings,
   the peak on the hook, where the sections can hit each other. A simple spring formula against a small time simulation; say
   when the simple one is good enough.
4. **How wrong can the input be?** Weights ± 5 %, a CoG 100 mm off, a hook 200 mm beside its place, a load cell ± 2 %: what
   range of flange force does that give on the example? This decides whether a target is "60 t" or "58 – 62 t".
5. **What the trade does** – lift plans and guidance for dismantling in the hook, tandem lifts and load transfer (e.g. OSHA
   1926.1432, DNV-ST-N001, the EN / ISO crane-use standards, LEEA, published method statements): how they treat load cells,
   hold points, slackening bolts in steps, guide pins and tag lines, people near the load. Each at its source, quoted short, with
   the date; a standard you could not read is named as such.
6. **How it fits the app:** the new data (two bodies from one model: the user picks the parts of section B, or a
   sub-assembly; the flange from a picked face or its bolts), what `lifting_multi` / `lifting_hang` already do and what is
   missing, which checks and events it adds ("Bolts unloaded", "Last bolt out", "Section B on crane 2"), how the
   master slider and the animation show it (arrows that grow and shrink at the flange, the hooks' readings beside them), what the
   plan sheet gets (a table per step: hook readings before / during / after, the target range, hold points). Words as the
   lifting lane uses them: what was entered, what was worked out, never "safe"; nothing entered = an amber line.
   Say what the simplest useful version is.
7. **The prototype** (branch): the three cases above + one 3D case with a CoG off the line, the bolt-by-bolt sequence, the
   release; checked by hand sums and by an independent way (e.g. each section's own balance, or a stiff-spring model that
   runs to the rigid answer). A short clip or picture series of an invented machine (two plain sections, a flange with
   bolts, two cranes): badly balanced – bolts out – it jumps, beside well balanced – it stays. The lift cranes in
   `fresing_render/data/lifting/` may be used.
8. **The pick page** `tasks/0744_page/index.html` (one offline file, readable at 1280 and 390 px; radios with ★, a short
   explanation per choice, the pictures, a Copy bar with `0744 pick: 1 … · 2 … ·`), with a **small live sketch**: drag a hook or
   change a crane's pull, see the flange force and the jump. Choices at least: which cases come first, flange force only or
   each bolt, the target as one number or a range, whether the jump is shown as a number / in the animation, how the sections
   are picked, what goes on the plan sheet, what is built first.

## Done when

- [x] The lead's three hand sums confirmed or corrected; the statement on two ropes / a frame confirmed or corrected
- [x] A table: way of holding × can the flange be unloaded, by what, to which reading
- [x] The bolt sequence and the release worked out on the example, with what is left out in plain words
- [x] The effect of wrong weights, CoG and hook places in numbers
- [x] The prototype's tests and the clip / pictures in `tasks/0744/` (code on the branch)
- [x] The pick page with the live sketch on `main`, checked in a browser at both widths, its Copy line tested
- [x] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (files, model · effort, size, lane, after
      what – against 0611, 0613, 0614, 0615 and 0616's picks), Open points; the TASKS.md row "done – findings"

## Not in this task

Any app code; a strength check of the sections, lugs or the flange itself; lifting at sea (0616, L9); four or more
cranes; a lift plan for a real job.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 15 Dec 2026. Findings only: nothing in the app changed. On `main`: this report,
`tasks/0744/` (`data.json` = every number below, `SOURCES.md`, `img/`) and the pick page `tasks/0744_page/index.html`
(+ `page_check.json`). On the branch `claude/gifted-meitner-ub9wt3` only: the prototype `tasks/0744/proto/` (`split.py`,
`experiments.py`, `test_split.py` – 25 tests, all pass in 9 s –, `clip.py`, the page maker and the page check). All numbers
were worked out on the 4-core web machine; nothing is measured on a real crane.

### In short

- **The lead's three hand sums are right**, to the digit (the prototype, the app's own `lifting_multi.plumb_shares` and a
  second model of two bodies joined by bolt springs all give them). **One correction:** case 2 does not end in "crane 1
  overshoots to ~68.6 t". With A's hook 1 m beside A's CoG, A **swings**: it comes to rest tilted 30.5° (tan = 1 m ÷ 1.7 m,
  the lug's height over the CoG), swings out to ~57°, and **crane 1 peaks at ~106 t** in the first 2 s (12 m ropes, 2 mm per
  t give, 2 % damping; 112 t undamped, 93 t at 10 %); its flange top presses into B within 0.6 s. The spring formula
  (68 t) is only good while the lug is within **~0.25 m** of its section's CoG (tilt ≤ 15°): at 0.25 m 62.3 t formula / 61.7 –
  62.2 t simulated, at 0.5 m 64 / ~69 t, at 1 m 68 / 97 – 106 t, for 4, 12 and 25 m ropes alike. With the lug over the CoG
  (frame case at 50 t) the section just drops: 20 mm, 39 mm at the bottom, 69.4 t peak – formula and simulation equal.
- **The statement on two ropes / a frame is right, with one addition.** Two plumb ropes: the shares follow from the hook
  places only; hoisting crane 1 by 50 mm changes no reading (it tilts the machine 0.41°). The flange is empty only when
  each hook is over its own section's CoG – and **equal readings don't prove it**: hooks at 1 m and 9.5 m read exactly
  60 / 40 t while the flange carries 60 t·m. On a frame the crane's pull sets the flange's shear (0.44 t per mm of
  hoist) and the hook's place its bending (60 t on the hook 0.2 m off: 0 t, 12 t·m). There a load-cell target means
  something – but only together with the hook's place.
- **Bolts:** while the joint is closed the flange force does not move as bolts come out (crane reading 50.0 → 50.2 t
  over all 24 bolts, 52.5 t if the flange were 20 × softer), so **the last bolts carry it all**. Case 2 on 24 × M30 8.8:
  10.7 kN tension, 3.5 kN shear per bolt with all in; keeping the right bolts for last, the last one reaches 0.60 of its
  EN 1993-1-8 limit (97 kN, 84 kN); taken round the circle from the top it is over from 4 bolts left (5.4 at the last).
  With M20 the last bolt is over (1.38) in any order. Preload hides all of it until the bolts are slackened.
- **Input errors:** two ropes planned over each CoG, every corner of weights ± 5 %, CoGs ± 100 mm, hooks ± 200 mm:
  **± 5.3 t and ± 15.8 t·m** left in the flange; weights alone change nothing, a hook 200 mm off 2.1 t / 6.2 t·m. Frame,
  target 60 t, the same + the cell ± 2 %: ± 4.2 t, ± 30.6 t·m, and the "empty" reading lies anywhere in **55.9 – 64.3 t**.
  So a target is a range, never one number.
- **What the trade says:** no published source sets a load-cell target for a flange split. They share three rules: take
  the force out before the connection goes (OSHA 1926.1405: no pendant pin out "when the pendants are in tension"), support
  the parts so they stay stable when it goes (1926.1404(h)(7), HSE "support parts of plant that could fall"), nobody under
  it or in the line of the release (1926.1404(f)(1), 1926.1425, HSE L113 ACOP 230–232). Multi-crane lifts need a written
  plan by a qualified person (1926.1432, L113 ACOP 212).
- **The simplest useful version (★):** a core that says which case it is – "move the hook" (two ropes), "hoist to the
  target range" (crane + frame), "statics cannot say – unload by feel" (three in a line, feet under both, 4-leg slings),
  refused (a section with no hold of its own) – with the flange force, each section's own targets as a range, the jump
  and the tilt when free, and three events on 0609's slider.

### 1. Hand sums and the ways of holding (A 60 t at x = 2 m, B 40 t at x = 8 m, flange at 5 m, lugs 1.7 m above the CoGs)

| Case | Cranes / feet | Flange: across · bending | Checked by |
|---|---|---|---|
| Hooks 2 / 8 | 60 / 40 t | 0 · 0 | prototype, `plumb_shares`, two-body springs |
| Hooks 1 / 8 | 51.43 / 48.57 t | 8.57 t · 25.71 t·m | the same + each section's own balance (Newton 3) |
| Hooks 1 / 9.5 | 60 / 40 t | 0 · **60 t·m** | prototype |
| Crane 60 t at x 2, feet 6 / 10 | feet 20 / 20 | 0 · 0 | prototype, by hand |
| Crane 50 t | feet 40 / 10 | 10 t · 30 t·m | the same |
| Crane 40 t | feet 60 / 0 (outer foot just off) | 20 t · 60 t·m | the same |
| Crane hoisted to less than 40 t | – | – | it tips about foot 6; the crane cannot read less than 40 t |

| Way of holding | Flange set by | Can it be emptied – by what | Reading on each cell when empty | Example |
|---|---|---|---|---|
| Two cranes, one plumb rope per section | hook places only (determinate) | yes – move each hook over its section's CoG (or ballast; 75 t at x 0.2 m does it for case 2 – impractical); hoisting never | each section's weight, but equal readings don't prove it | above |
| One crane on A + frame under B | pull (shear) + hook place (bending) | yes – hook over A's CoG, then hoist to A's weight | crane = A (a range: 55.9 – 64.3 t); feet = B's own split | above |
| One crane, a 2-leg sling to both sections, then crane 2 takes B | sling geometry; crane 2 can only take B by tilting the whole machine | **no, without re-rigging** – A needs its own hold over its CoG first | – | start: 8.57 t, 75 t·m bending + 29 t squeeze along; crane 2 hoisted 900 mm to 41 t: 13° tilt, crane 1's B-leg still 14 t, flange 13.9 t · 46 t·m |
| Both cranes on A (spreader), nothing on B | B hangs on the flange | **never** – B falls: refuse | – | 40 t · 120 t·m (cranes 10.5 / 89.5 t) |
| 4-leg sling / spreader to both sections | leg lengths (indeterminate) | by leg length (chain hoists in the legs) with a load link per leg | each leg = its section's own share | – |
| Three ropes in a line (two on A, one on B) | each crane's give and hoist | not by statics: 1.1 – 13.8 t, 3 – 41 t·m over gives 0.5 – 4 mm/t; 10 mm of hoist on crane 3 moves 3.3 t onto it and doubles the flange force | a range | equal gives 2 mm/t: 28.4 / 32.6 / 39.0 t, flange 1.1 t · 3.2 t·m |
| Feet under both, crane 2 lifts B | how stiff A's feet are | not by statics: at 40 t on crane 2 the flange carries 2.4 – 7.2 t (A's feet 0.1 – 10 × softer); once B's feet come free crane 2 reads 45.1 t and the flange still carries 5.1 t · 15.4 t·m | by feel (the bolts turn freely) | – |
| 3D: A's CoG 0.25 m beside the line of the lugs | the machine rolls until the whole CoG is under the line | lugs over each CoG across too | as above | bolted: rolls 5.04° (hand 5.04°), flange twist 5.98 t·m (hand 5.977), bolt shear from it 1.9 kN; free: A rolls to 8.37°, B back to 0° |

### 2. The bolts

- **Method** (EN 1993-1-8 3.6 / Table 3.4 resistances and interaction, the elastic method of AISC Manual Part 7 / Shigley
  ch. 8 for the shear and twist, a compression zone on the flange face against bolts in tension as in AISC Design Guide 1 /
  ring-flange methods): rigid flange plates, bolts as springs that only pull, the face as a contact that only pushes;
  shear = direct + twist about the bolts still in. Bolts M30 / M20 8.8, γM2 1.25: Ft,Rd 323 / 141 kN, Fv,Rd 215 / 94 kN.
  The independent check (two bodies on bolt springs) gives the same bolt forces to the digit (10.68 kN, 3.50 kN).
- **The order:** keeping for last one bolt in the tension zone (case 2: the bottom, 274°) with one about opposite it keeps
  the worst bolt lowest. Case 2 best: the last 4 at 289°, 79°, 259°, 274°; last bolt 0.60 (M30) / 1.38 (M20). A star
  ("cross") order is almost as good (0.61 / 1.39). Round from the top: M30 over from 4 bolts left (5.36 at the last), M20
  over from 6 left. On a frame at 50 t the bending turns the other way: keep the top bolts for last (109°, 259°, 79°, 94°;
  last 0.71 with M30).
- **Left out** (plain words, also on the page): preload and friction (a tight joint hides the force: the bolts only feel
  it once slackened – a bolt that is hard to turn or will not come out carries load), prying (plates that bend give the
  bolts more), dowels and fitted pins (they take the shear), a joint stuck by rust or paint (it lets go later and all at
  once), the tool's weight, the flange's own strength (not in this task).
- **Is a check per bolt wanted?** The honest first result is the flange force and "near zero or not", plus which bolts to
  keep for last and what the last one carries (pick 2 ★). A table per bolt and step says more than it knows.

### 3. The release (2D simulation, RK4, large turns, ropes from fixed tops, feet that only push; energy kept to 2e-8 of
the weight's when undamped)

| Case | Spring formula | Simulation (first 2 s) | Note |
|---|---|---|---|
| Frame 50 t, hook over A's CoG | 69.39 t, drop 20 / 39 mm | 69.40 t, 38.8 mm | feet back to 20.0 / 20.0 t |
| Hooks 1 / 8, ζ 0 / 2 / 10 % | 68.6 / 68.1 / 66.3 t | 111.7 / 105.7 / 92.9 t (128 t over 6 s undamped) | A tilts to ~57°, rests at 30.5°; flange top 0.33 m into B at 0.6 s |
| Crane 2 in the same | 31.4 t low | 31.4 – 31.9 t | B's hook is over its CoG |
| Lug 0 / 0.25 / 0.5 / 1 m beside the CoG, ropes 4 / 12 / 25 m | 60 / 62.3 / 64.3 / 68 t | within 1 % up to 0.25 m; ~69 t at 0.5 m; 97 – 106 t at 1 m | the swing (a double pendulum: rope + body) dominates beyond ~15° |

When the jump is larger than the section's own weight a rope goes slack and snatches; the sim's 2 % damping is a guess
(EN 13001-2 / ISO 8686-1's sudden-release factor φ3 was seen only in snippets: `SOURCES.md` 22 – 24).

### 4. What the trade does

`tasks/0744/SOURCES.md`: 34 sources, read 15 Dec 2026; 10 read at the source (OSHA 1926.1432, .1405, .1404, .1425, .1401,
.756, .753; HSE L113 2014, two HSE web pages), the rest by search excerpt only and marked so; DNV-ST-N001, IMCA's lifting
guidelines, G+ 3584, LEEA COPSULE, ISO 12480-1, BS 7121, EN 13001-2, FEM 1.001, VDI 2230 and the EN / AISC texts could not be
read (paid or refused by the session's network). One method statement (a wind farm's decommissioning, "the crane takes part
of the section's weight before the bolts", 80 % / 50 %) was seen only as one search summary – not to be quoted. A patent
for a demounting aid (snippet) names the problem directly: the crane load before removing dowel bolts is hard to set.

### 5. How it fits the app

- **Data:** a split = the load (0609's `Lift`) + section B (a sub-assembly or ticked parts; A = the rest) + the flange
  (place, normal, bolt circle – from B's bolts found by `core/fasteners.py` / the pattern in `core/lifting_own.py`, or a
  picked face) + tolerances (weights %, CoG mm, hook mm, cell %; nothing entered = amber line). Each section's mass and CoG
  from `core/lifting_load.py` over its own parts.
- **Reused:** `lifting_multi` (hooks, plumb shares, events, rows, the slider) and `lifting_hang.solve` (several bodies,
  fixed tops, supports; ~0.13 s for the 3D hang of the example). **Missing:** the cut between two bodies of one load (the
  sum of one section's holds and weight), each section's own targets, the case words, the target range, the jump / tilt
  when free.
- **Checks (rows, never "safe"):** SPLIT_EMPTY (the flange within the entered tolerance of 0 – amber when nothing entered),
  SPLIT_NO_HOLD (a section with no hold of its own: refused, red), SPLIT_REHOIST (the case cannot be emptied by hoisting –
  "move the hook"), SPLIT_UNKNOWN (indeterminate – "statics cannot say: unload by feel"), SPLIT_SWING (a hook beyond
  ~0.25 m of its section's CoG: the tilt and "the faces knock").
- **Events on the slider:** "Bolts unloaded" (readings in the target range), "Last bolt out" (the release: the jump as a
  number), "Section B on crane 2" (the hand-over done). The animation: an arrow at the flange that grows and shrinks, the
  readings beside the hooks; the release played as a short drop / swing is pick 4b, later.
- **The plan sheet** (0612's sheets): one table per step – readings before / target range / after, the flange force, the
  hold points ("readings within range before the first bolt is slackened", "hold: last 4 bolts"), the jump.

### Choices for the owner (★ = recommended; the page has them with their reasons)

1. Which cases first: **★ a** two cranes + one crane and a frame, the rest refused or warned in words · b also the
   indeterminate ones with a range · c two cranes only.
2. Flange or bolts: a flange force only · **★ b** flange force + which bolts to keep for last + the last bolt's force ·
   c every bolt every step.
3. Target: a one number · **★ b** a range from tolerances the planner enters · c a range + "slacken in steps, stop when one
   stays tight".
4. The jump: **★ a** a number + the tilt when free + "the faces knock" · b also simulated in the animation · c not shown.
5. Picking the sections: **★ a** B = a sub-assembly or ticked parts, the flange from B's bolts or a picked face · b a cut
   plane in the 3D view · c only a flange face.
6. Plan sheet: **★ a** a table per step (before / target / after, flange, hold points, jump) · b targets only · c the table +
   the bolt order drawn on the flange.
7. Built first: **★ a** core → window rows and events → sheet → picture · b the picture first · c all in one task.

Copy line with all ★: `0744 pick: 1 a · 2 b · 3 b · 4 a · 5 a · 6 a · 7 a ·`

### Proposed tasks (Lifting lane; numbers by the lead)

| | What | Files | Model · effort | Size | After |
|---|---|---|---|---|---|
| SP1 | the core: two sections of one `Lift`, the cut, own targets, the case words, the range from tolerances, the jump and tilt (formula + the ~0.25 m warning), bolts kept last (pick 2b), events | new `core/lifting_split.py`, `tests/test_lifting_split.py` (start from the branch's `split.py` / `test_split.py`) | Opus · High | one session | 0609 (done) – **can start**; no shared files, so it can run beside 0611 |
| SP2 | in the app: pick B and the flange, the split as a phase of the multi-crane window, its rows and the three events, the arrow at the flange; PC-check line, tour stop, guide, function entry | 0611's window files + `blender/` of the lifting lane | Opus · High | one session | 0611 and SP1 |
| SP3 | plan sheet table per step | 0612's sheet files | Sonnet · Medium | small | SP2 (0612 done) |
| SP4 | the release in the clip and the 3D page (pick 4b, if picked) and the readings in the picture | 0613a–d's files | Sonnet · Medium | small | SP2 and 0613a–d |
| SP5 | bolt by bolt (pick 2c, if picked) | `core/lifting_split.py` | Opus · High | small | SP1 |

0614 / 0615 (overhead cranes, hoists): a hoist is one more rope hold with its own give – SP1 takes the holds from
`lifting_multi`, so nothing extra; they stay after L8 / G3. 0616 (cranes on a ship): the release jump adds to the wave
dynamics – out of scope here, with L9.

### Open points

- The 0.25 m limit of the spring formula is for this machine's proportions (lug 1.7 m over the CoG); SP1 should warn by
  the tilt (offset ÷ lug height, ~15°), which carries over.
- Damping (2 %) and the cranes' give (2 mm/t) are guesses; the jump scales with the give. A crane's real give per tonne
  (boom + rope) could come from L3's crane data.
- No contact between the flange faces in the release; where they knock is shown, not what follows.
- Most standards (DNV, IMCA, LEEA, EN 13001-2) could not be read at the source; the φ3 sudden-release factor is unchecked.
- Strength of the sections, lugs and the flange itself: not in this task.

**Runs:** 0 GitHub test runs (only `[skip ci]` pushes of task files). **Subagents:** one research helper collected the
sources (read at the source where the network allowed; checked and trimmed by the worker). **Branch left:**
`claude/gifted-meitner-ub9wt3` (prototype) – the owner may delete it once the build tasks have taken what they want.

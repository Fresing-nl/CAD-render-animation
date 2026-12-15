# 0744 – Study: splitting a machine that hangs in cranes – what the bolts carry, and what each crane must hold first (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's branch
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

- [ ] The lead's three hand sums confirmed or corrected; the statement on two ropes / a frame confirmed or corrected
- [ ] A table: way of holding × can the flange be unloaded, by what, to which reading
- [ ] The bolt sequence and the release worked out on the example, with what is left out in plain words
- [ ] The effect of wrong weights, CoG and hook places in numbers
- [ ] The prototype's tests and the clip / pictures in `tasks/0744/` (code on the branch)
- [ ] The pick page with the live sketch on `main`, checked in a browser at both widths, its Copy line tested
- [ ] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (files, model · effort, size, lane, after
      what – against 0611, 0613, 0614, 0615 and 0616's picks), Open points; the TASKS.md row "done – findings"

## Not in this task

Any app code; a strength check of the sections, lugs or the flange itself; lifting at sea (0616, L9); four or more
cranes; a lift plan for a real job.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

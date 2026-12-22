# 0793 – Study: a game engine as live preview – Unreal and Godot against what we have

**Who:** worker + the owner's PC · **Model:** Opus · effort Medium · **Status:** running · **Branch:** claude/busy-thompson-kifdmg
**Started by:** lead, 22 Dec 2026 (owner: "start testing with using something like unreal engine or another for live preview of models")
**Area:** findings only: `tasks/0793-*.md`, `tasks/0793/`; prototype on its own branch only. No app code on `main`.

**This repository is public:** public test models only; nothing about customers or plans. Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

The owner sees his model in a second window, close to the final picture, and it moves smoothly when he moves a joint in Fresing Render. The study shows on his own PC whether an engine does that clearly better than the live view we have.

## Background

- **The owner's PC has Unreal Engine 5.9, Godot 4.8 and an RTX 3090.** The web machine has no graphics card, and 0679's session could not download Godot. So the worker makes a kit and the owner runs it.
- **0679 is the base:** the model as `.glb` + a small "machine file" (joints, limits, functions). A reader without Blender rebuilt the joints within 0.001 mm. Prototype: branch `claude/upbeat-clarke-mpjz2f`, `tasks/0679/proto/`. Known faults: hidden joint nodes get lost, instancing loses part ids, procedural looks turn plain (use the Web 3D bake).
- 0679 leaned to Godot for a program we hand out. This is another question: a preview on our own PC, where looks and speed count most.
- Unreal 5.9's agreement (10 Dec 2026; the lead read news pages only – read the agreement itself): no seat fee for making pictures and video. It forbids combining the engine with GPL code, so the two programs exchange only our own plain data (files, a local connection); no code of the app goes into an Unreal plug-in.
- Unreal also reads STEP itself (Datasmith). Try it once beside our export: it knows nothing of our joints and looks.

## Do

1. **The yardstick first:** the same models in Fresing Render today (EEVEE and Cycles live view) on the owner's PC. If that is good enough, say so.
2. **Kit A – still models:** test gantry, stress model (~11,000 parts), the 25k ship. One script each for Unreal 5.9 and Godot 4.8 that loads the model, light and camera and writes a result file. For the owner: at most 30 minutes, numbered clicks, what he should see.
3. **Measure:** loading time · pictures a second at 2560 × 1440 · graphics memory · what still needs handwork · the same view beside a Cycles render.
4. **Kit B – live** (only for an engine that passes kit A): a joint slider in Fresing Render moves the engine's model over a local connection. The delay; what happens when a part gets another look or is hidden.
5. **What it costs to keep:** size to install, an engine update, looks kept in two places, use on a laptop.
6. **Sand and water in the engine:** what Unreal 5.9 brings ready-made, how it looks and how fast on the owner's card – one short test each, handed to 0795 and 0796.
7. Unreal's own final render (path tracer) beside Cycles: one still, same camera.

**Stop rule:** an engine goes on only if it shows the 25k ship at 30 pictures a second or more **and** looks clearly closer to the final render than EEVEE. Otherwise: improve the live view we have.

## Done when

- [ ] kit A run by the owner: both engines and the yardstick on the same models
- [ ] kit B for at least one engine, or a plain "stopped by the rule"
- [ ] terms read at the source, with date and link
- [ ] report: In short · a table per engine and model · pictures side by side · recommended way · build tasks · at most 5 choices for the owner
- [ ] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

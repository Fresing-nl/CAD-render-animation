# 0793 – Study: a game engine as live preview – Unreal and Godot against what we have

**Who:** worker + the owner's PC · **Model:** Opus · effort Medium · **Status:** running – kit A waits for the owner's run · **Branch:** claude/busy-thompson-kifdmg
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

**Chat / date:** Claude Code on the web, 22 Dec 2026 – **state, not the result: kit A is ready, the owner's run is next.**
Scripts on the branch `claude/busy-thompson-kifdmg` in `tasks/0793/` (kit, kit_b, make_models.py, build_kit.py). To go on:
"continue task 0793 from its branch", with the owner's `SEND THIS.zip` attached.

**Tested and measured** (4-core web machine, **no graphics card**: speeds from here say nothing about the owner's PC):

| Piece | Model | Tried here |
| --- | --- | --- |
| Models from Fresing Render (own scene, sky, sun, looks as pictures, joints) | gantry 32 parts · topside 11,228 · ship 23,840 | made in about 2 minutes each |
| Yardstick (Solid, EEVEE, Cycles; turning, a joint moving, stills) | gantry, ship | runs to the end on the gantry, through all EEVEE steps on the ship |
| Godot 4.8 | all three | every part there; joints within 0.004 mm of Fresing Render; same camera, light and shadows as Cycles |
| Unreal 5.9 | – | **not run: cannot run here.** Every name checked against Epic's 5.9 documentation, logic run against a stand-in |
| Kit B, the live link (joint, hide, other look) | gantry, Godot | 198 joint steps, none lost; hide and look arrive |

Found on the way:
- **EEVEE does not light a scene with the app's own sky sun** (the picture stays dark). With a sun lamp in its place its still
  comes close to Cycles. Needed whichever way the study ends, if EEVEE becomes a live view.
- Today's Live preview is Cycles only; EEVEE as a live view would be an addition.
- Unreal's Python runs only in the editor, not in a game window (Epic,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python, read 22 Dec 2026):
  the kit measures the editor's full-window view.
- The Web 3D export's pictures are WebP; Godot did not read them that way: the kit turns them into PNG.

Terms: **Godot** – MIT licence, free for any use, its licence text goes with a program we hand out
(https://godotengine.org/license/, read 22 Dec 2026). **Unreal** – Epic's page (https://www.unrealengine.com/eula/unreal)
refuses automated reading, so **not read at the source yet**; the kit brings back the licence text if it is installed
with the engine, else the owner opens the page.

**Open points / follow-up tasks:** the owner's run of kit A, then the stop rule; kit B on his PC for an engine that passes;
Unreal's sand and water (item 6) in that second round, once Unreal is known to run the kit.

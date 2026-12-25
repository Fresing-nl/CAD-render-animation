# 0911 – Study: the app's assets, motions, maps and buildings in a game engine (findings only)

**Started by:** owner, 26 Dec 2026 · **Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start
**Area:** `tasks/0911-*.md`, `tasks/0911/` on `main` (`[skip ci]`); prototype on its own branch, never merged
**Builds on, does not repeat:** 0679 (glTF + "machine file" for joints and functions, `tasks/0679/FORMAT-NOTES.md`) · 0793 (Godot 4.8 runs on the web machine; its kit for the owner's PC waits for his run) · 0680 (real time, controls)

## What the owner said

> "Could these assets and animations/joints be used inside a game? Or be converted? Just curious." · "And the generated maps" · "And buildings"

A game with free roaming is the yardstick: 60 pictures a second, one drives or works the machine oneself, many vehicles in sight. Not a simulator with a PLC (0679, 0680), not a preview window (0793).

## Questions

1. **What goes across as it is, what is baked, what must be made again,** in one table, each tried or named "not tried": vehicles, machines, boats, ships and trains in their levels of detail · joints, cylinders, steering, suspension, tracks and chains, hoses, cables · ready moves and films as clips · lamps, glass, paint schemes, wear · people · workshops and generated buildings with their doors and cranes · terrain, roads, crossings, water, plants · a real place from the map · sea, live ground, carried material, water jets, weather and sun.
2. **Joints a player works himself** against clips that only play. What works out cylinders and links in the game: a small solver from the machine file, or tables? What does it take for wheels that carry the vehicle, and for a trailer?
3. **Speed:** draw calls, materials, triangles per level against what a game wants; pictures of paint and looks baked together (how large, how sharp at 2 m); simple bodies for collisions; which of our five levels fit.
4. **Maps:** how big a square stays quick; terrain as a height map in tiles, roads as meshes, plants as instances; what a map of 1 and of 4 km² weighs. Collision, a way to drive on it.
5. **Buildings:** inside and outside, rooms one can walk into, doors that open, far levels.
6. **Which way:** one export for all (glTF + the machine file) or one per engine (Godot, Unreal, Unity); what each reads by itself.
7. **What may be used where, each at its source with date and link, no legal advice:** the app's own models and generated things · looks and pictures of others in the app (per item: may it be handed on inside a game as a file?) · OpenStreetMap data in a map one hands out (what must be named, what must be shared) · the height, land-cover and Dutch coast sources · the engines' terms, and that no code of the app goes into a game that is not under the GPL.

## Prototype (at most a third of the effort)

One small scene from the app, in Godot 4.8 on the web machine: a truck with trailer or a forklift whose mast one moves oneself · one generated building with a door that opens · one square of invented map (never a real address) · one clip from the app. Measured: sizes, draw calls, loading time; places of the joints against the app. A folder with a start file for the owner's PC, five minutes, numbered clicks. Unreal only on paper, unless 0793's kit has been run by then.

## Report

In short, ten lines · the table of question 1 · what it would take as tasks (S / M / L, order, which part is useful for renders and the 3D page too) · pictures of the scene · at most five choices for the owner, each with a recommendation.

**Not:** a game · app code on `main` · business plans or licence plans of Fresing · anything of the owner's employer or clients.

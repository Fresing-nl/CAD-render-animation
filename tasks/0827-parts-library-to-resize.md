# 0827 – Study: a library of 3D parts you can resize (wheels and much more)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running (22 Dec) · **Branch:** `claude/fervent-heisenberg-h5by4r`
**Started by:** owner, 22 Dec 2026: "a library of 3d models like wheels and such and where fit resizable/parametric."
**Area:** `tasks/0827/`, `tasks/0827_page/`; a prototype on the session's branch, never merged
**Not:** whole vehicles (0826) · lifting gear (0825) · cranes (0626, 0807) · doors and halls (0820)

## Goal

The user picks a wheel, a motor, a handrail or a pipe from a list, types its size, and it stands in the scene at once. Later he changes the number and it follows, without a CAD program.

## Look at first

- **Shapes the app already makes:** the crane kit (`lifting_model/details.py`, `tasks/0807/KIT-API.md` on the 0807 branches: tyre, rim, ladder, handrail, lamp, hose, winch), `tools/machine_parts.py` and `model_details.py` (rails, guide blocks, servo motors, bolts), `core/workshop_steel.py` and `workshop_mezz.py` (beams, stairs, railings), `core/lifting_shapes.py`, `core/workshop_crane.py`, `core/screen_models.py`. Say per piece: use, lift out, or make new.
- **Where things live in the app:** the Assets window's tabs (0508), Mine / Department / Company (0272, 0507), Add prop, the import tree. Is a placed part a prop, or a real part with joints, looks, clash check and model update? That is the most important question of this study.

## Do

1. **What belongs in it,** from how machine builders and offshore people work. Groups to start from: wheels, tyres, castors · bearings, gears, sprockets, belts, chains · motors, gearboxes, cylinders, pumps, valves · pipes, flanges, elbows, cable trays, hoses · beams and profiles · ladders, stairs, handrails, gratings, fences · handles, buttons, signal lamps, cabinets · bolts and nuts · bollards, fenders, cleats. Rank them; name the first 25.
2. **Per part: which numbers does the user type,** which follow from a standard table (**read at the source**, one source per table), which are worked out. "M30", "DN 200" or "Ø 400 x 100" must be enough. What happens with a size that does not exist.
3. **Prototype four:** a wheel with tyre, a flanged pipe with an elbow, a handrail along a drawn line, a gear pair that meshes. In the 3D view: placed on a clicked face or hole, resized by a handle and by a typed number. Time per change, also in a model of 25,000 parts.
4. **Set-up that comes along:** a wheel knows its axle, a gear pair its ratio, a motor its shaft: a joint with one click.
5. **Saving and passing on:** only the kind and its numbers in the project; own parts saved to Mine or Company; on the 3D page and as STEP out, if cheap. Older projects keep their shape when a part is improved.
6. **Whose:** everything code-made and Fresing's own. Compare with free sources only to learn what users expect; no outside model goes in.
7. **Pick page** in the owner's form: the list with pictures, where it sits, how a size is changed, what comes first, each with a ★.

## Done when

- [ ] the four prototypes shown in a clip or pictures, full size, with their times
- [ ] the first 25 parts as a table: numbers to type, source of the sizes, what exists, size of the work
- [ ] rows for the build tasks: the frame first, then sets side by side, one owner per file
- [ ] report below; `tasks/`-only pushes, `[skip ci]`

---

## Report (filled in by the chat that did the task)

_Not started._

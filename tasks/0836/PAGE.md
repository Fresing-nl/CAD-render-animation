# The vehicles' page – for who adds to it (task 0836g; 0883m, 0887b, 0883c …)

**A new design or kind: nothing to do here.** The page asks `spec.kinds(group, offered=True)` and `PG.designs(group)`; a design with `offered=True` has its picture among the others, a type
without one is greyed.

**A new choice of a kind: nothing to do here either.** `ui_truck_page.draw_groups` draws `vehicles.fields(sp)`: every `Field.group` is a fold with that heading (order: as the fields
come), every field by its sort –

| sort | drawn as |
| --- | --- |
| `one` | up to 4 short options: buttons side by side; more: a menu. An option that does not fit is greyed, `spec.why_not` is its tooltip |
| `number` | a slider with its unit + **Auto** (None = automatic, `spec.value` says what it is then) |
| `text` | a box to type in + **Auto** (`spec.Text`: at most `most` letters, of `letters`; 0888b: a bus's sign and number). What cannot be written is refused with a sentence |
| `several` | **Add…** + one row per thing with its own fields and an X |
| `text` (0905b) | a box to type in; empty = automatic (a number) or nothing. Also inside a thing of `several` (a container's number). What is typed goes through `Page.choose`: too long is refused with a sentence |

A new **sort** = a branch in `ui_vehicles.field_row`, its change in `page.Page` (a method that ends in `_set`) and a small operator like `FRESING_OT_veh_set`.

**Since 0883m** the page is drawn by `ui_truck_page.py`, its buttons are in `ops_truck_page.py`: groups with **Random: only …** and a lock, pictures of every option on the left
(`veh_show(what="field", arg=<field id>)`), paint schemes, names and logos, **Save as mine…** (`core/vehicles/own.py`), **Ready-made** (`data/ready_vehicles.json`: add a type's
ones there – `id`, `name`, `vehicle`). A new field gets its pictures by itself. **Set by dragging (0893a)** has its greyed line at the end of `draw_groups`: put its buttons there.

**Rules.** Buttons of the page change no project (no undo step; `_Page`). Place and Change do, one step each. The page keeps working for a vehicle whose design is no longer offered.
`Page.locks` holds names of fields, `group`, `design`, `paint`, `dirt`; Random (`PG.another`) leaves them as they are.
**A truck with its trailer (0884m):** `Page.whole` is all of it, `Page.at` which one is changed, `Page.sp` that one. Place, save and the large picture use `whole`; groups and pictures of options use `sp`.
Ask `Page.why_not(field, option)`, not `spec.why_not`: it looks at the others of the row too.
After every change of `PAGE["page"].sp` call `ready()`: it declares the sliders, asks for the picture, draws the windows again.

**Many:** `many.ask(...)` = the wishes as JSON; a new way of standing = a function that returns `Put`s, a name in `many.WAYS`, a branch in `many.plan` and in `vehicle_sets._ways`.

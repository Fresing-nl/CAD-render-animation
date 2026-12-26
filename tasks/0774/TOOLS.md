# The helper's tools (task 0774) – `fresing_render/core/helper_tools.py`

One line per tool: what it does, whether it reads or changes, and the lowest project AI level it needs. Read by 0780
(the tools in Blender) and 0781 (the link for an AI app). The list itself, with the descriptions the model reads and
the input schemas, is `helper_tools.TOOLS`; a test fails when a tool is missing here.

| Tool | What it does | Reads / changes | Level |
| --- | --- | --- | --- |
| `model_summary` | what the project holds: parts, joints with limits, cameras, scenes, animations, look, labels, queue, lock | reads | Text only |
| `find_parts` | parts by name words, and fasteners by kind (bolt / bout / Schraube …); what each sits in | reads | Text only |
| `find_function` | the app's function list: where a function sits and its guide section | reads | Text only |
| `guide_answer` | the user guide's best 3 sections for a question, with their text | reads | Text only |
| `explain_pc_check_line` | one PC-check line: what it tests, its functions | reads | Text only |
| `go_there` | opens the side panel at a function and points at its button (changes nothing in the project) | reads | Text only |
| `list_changes` | the review list's records by state (0749) | reads | Text only |
| `list_notes` | notes on the model or film by state (0749) | reads | Text only |
| `note` | one note: text, links with values now, its moment | reads | Text only |
| `card_state` | what became of a card: waiting / accepted (+ values, checks) / changed by the user / skipped | reads | Text only |
| `view_picture` | a small picture of the 3D view or a camera's view | reads | Text and pictures |
| `film_still` | a small still of an animation at a moment | reads | Text and pictures |
| `set_joint` | moves a joint, measures (moved, stopped at a limit, left behind + one fix sentence per kind of part, left the rail), puts it back; no record | test move | Text only |
| `add_joint` | a ROTATE / SLIDE joint: axis pin: / along: / x y z / z@; plus up / down / out / away:<part> / toward:<part> / any; rides_on; limits → records make + rot_/slide_min/max | changes (card) | Text only |
| `add_parts_to_joint` | parts left behind move with a joint (refuses a cylinder's barrel / rod) | changes (card) | Text only |
| `add_cylinder` | a cylinder on two pins; proposes the stroke's ends only where they are tighter than the user's stops, says which it kept | changes (card) | Text only |
| `light_look` | a ready-made light look; says SUN / OVERCAST also set sky (and sun) | changes (card) | Text only |
| `surroundings` | where the machine stands, sun height where there is a sky | changes (card) | Text only |
| `add_camera` | a camera view, made active | changes (card) | Text only |
| `save_scene` | a saved scene (camera, light, pose) – in the project, not a file | changes (card) | Text only |
| `new_animation` | an empty animation, optionally from a saved scene | changes (card) | Text only |
| `add_joint_step` | a joint step in an animation; refused past the joint's limits | changes (card) | Text only |
| `captions` | step labels as captions on / off | changes (card) | Text only |
| `build_animation` | builds an animation (refused without steps) | changes (card) | Text only |
| `add_label` | a label with a line to a part | changes (card) | Text only |
| `hide_parts` | hides parts (never deletes) | changes (card) | Text only |
| `queue_render` | a scene's picture or an animation's video into the queue, never started; builds an unbuilt animation first | changes (card) | Text only |
| `set_look` | a material (+ RAL / hex colour, wear) on parts and what is under a sub-assembly | changes (card) | Text only |
| `propose_fix` | records that answer a note (thing, field, value with unit, why) | changes (card) | Text only |
| `answer_note` | a proposed answer to a note (fix / later / ignore + reason) – the person gives it | changes (card) | Text only |

**Kinds.** *reads*: answered at once, also in the Client view. *test move*: the joint moves, the app measures and puts
it back; no record, no card (0749 §9); not in the Client view. *changes (card)*: hands proposals to
`ProposalSink.propose(run, [proposal, …])` and answers `{"card": …, "state": "waiting for the user"}` – nothing in
the project changes before Accept (or the run's level). Not in the Client view.

**The gate** – `allowed(tool, ai_level, client_view)`: **No AI** refuses every call with one sentence; **Text only**
refuses `view_picture` and `film_still`; the **Client view** gets the reading tools only. `offered(ai_level,
client_view)` = the `tools/list` an AI app sees. Never offered (`NEVER`, `refusal_for`): delete, save / export, send /
upload, open / import, scripts, settings / keys / workspaces / the lock, starting a render – a call to such a name gets
the list's sentence.

**A proposal** holds only `title` (plain words, with the unit), `thing` (by name), `field` (the app's own name; "" for
a make), `value` (the app's own units: radians, metres, seconds; a make: a dict with `"make"`: joint, cylinder,
camera, scene, animation, step, label, queue_job), `why`. The app fills `before`, `parts`, `checks`, the ids (0776 /
0780). Fields used: joint `rot_min` / `rot_max` / `slide_min` / `slide_max` / `parts`; scene `light_look` /
`background` / `sun_elevation`; animation `fin_captions` / `built`; part `hide_render` / `material` (a dict: material,
colour, wear); note `answer`.

**Run levels** – `RUN_LEVELS`: "Every step" (`each_step`: every card waits) and "Stops when in doubt"
(`stop_at_doubt`): `waits(level, checks_say_something=, choose=, users_value=, always_ask=)` is the card's rule
(0749 §3 A6; `IN_DOUBT`, `ALWAYS_ASK`).

**For 0780 (the real `Project` and sink):** `try_joint` measures as study 0750 said the build should – a part left
behind judged relative to the move (a 100 mm test move missed the Z rail), and `off_rail` when the moving parts leave
the part they slide along (the trolley 245 mm off the boom); `cylinder_stroke` gives the driven joint and the rod's
in / out range. The 60-s wait for Accept (pick 5) belongs to the link (0781): the tool returns at once.

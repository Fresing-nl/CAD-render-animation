<a id="ready-made-steps"></a>
### Ready-made steps: a good film in one click

The **+** next to the steps lists every kind of step and, under **Ready-made**, four groups of steps that make a good
film at once. Each adds ordinary steps after the last one – change any of them afterwards, or remove them – and is one
Ctrl+Z.

| Ready-made | What it adds | How long |
| --- | --- | --- |
| **Take apart · hold · back** | the sub-assembly selected (in the 3D view or 2 Structure; nothing selected: the whole model) taken apart part by part, fasteners first; a hold; then put together again (two Assembly sequence steps – the second starts at a set time, 2 s after the first ends: make the take-apart longer and move Put together's start too – its box says so in red while it starts before the take-apart ends) | about 4 s each way (the time per part follows the number of parts, at most 1 s a part) + 2 s |
| **Explode · hold · back** | three Explode to view steps: 0 → 100 %, held at 100 %, 100 → 0 %. Pick the view from the list, or **Make one now** – a new view of the whole model by assembly level, ready to edit in Fresing > Exploded views… | 3 s + 2 s + 3 s |
| **Turn around** | a Camera step that goes once round the model (Orbit 360°) at an even speed | 8 s |
| **Fly through the cameras** | a Camera step that flies a smooth path through your saved cameras (5 Scene & Render > Cameras) in their order, looking at the model. Needs two saved cameras | 3 s from one camera to the next |

The times are fixed starting values, not worked out from the film: the film grows by the group's length. A take-apart
that runs a part into another says so under Build ("runs into …"): pick a smaller sub-assembly, or change the step's
Direction or Order. Nothing moves when you click: the steps play at **Build & play**.


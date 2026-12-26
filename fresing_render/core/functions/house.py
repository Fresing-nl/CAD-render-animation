"""The functions of the family "house" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

fn(id="house.import", order=1970, task_ws=('houses',), short="House import", title="House from House Planner", family="house", panel="FRESING_PT_house",
   button="fresing.house_import", guide="house", tour=("house",), pccheck=("house.bake",), lesson="ws_houses:2", since="0.2.92", changed="0.2.318")
fn(id="house.toolbox", order=1980, task_ws=('houses',), short="House alone", title="A house from House Planner by itself (Bake now, sent back)", family="house",
   panel="FRESING_PT_house", button="fresing.toolbox_start", guide="house-toolbox", tour=("house_toolbox",),
   pccheck=("house.toolbox",), since="0.2.173", changed="0.2.326")

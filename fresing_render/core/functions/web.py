"""The functions of the family "web" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

fn(id="web.for_customer", order=1690, short="For the customer", title="For the customer: finished pictures, videos and 3D pages in one folder next to the project; the 3D page as one file; Film ticked by itself",
   family="web", panel="FRESING_PT_web3d", prop="animation_shown", guide="for-the-customer", tour=("web3d",),
   pccheck=("outputs.customer",), since="0.2.400")
fn(id="web.export", order=1990, task_ws=('sales', 'animator', 'video', 'houses'), title="Web 3D model", family="web", panel="FRESING_PT_web3d", button="fresing.web3d_export",
   guide="web3d", tour=("web3d", "travel_check"), pccheck=("web3d.export", "web3d.small", "web3d.look_size"), since="0.2.77", changed="0.2.647",
   manual_estimate=("use", 7200, "bake the materials, export a glTF and build a viewer page"))
fn(id="web.surroundings", order=2000, task_ws=('sales', 'houses'), title="Web 3D model with surroundings", family="web", panel="FRESING_PT_web3d",
   prop="env_mode", guide="web3d-surroundings", tour=("web3d_env",), pccheck=("web3d.surroundings",),
   since="0.2.86", changed="0.2.556")
fn(id="web.around", order=2002, short="Round it on page", title="Web 3D model: the quay and its ship, the ground, the hall, people and props on the page", family="web",
   panel="FRESING_PT_web3d", prop="env_ground", guide="web3d-around", tour=("web3d_quay",), pccheck=("web3d.around",),
   since="0.2.676")
fn(id="web.sea_type", order=2005, short="Sea on 3D page", title="Web 3D model: the project's own ocean type on the page", family="web",
   panel="FRESING_PT_web3d", prop="env_sea_detail", guide="web3d-sea", tour=("web3d_sea",), pccheck=("web3d.sea",),
   since="0.2.646")
fn(id="web.wake", order=2007, short="Wake on 3D page", title="Web 3D model: the water behind the vessel on the page, with a tick at Export and a button on the page",
   family="web", panel="FRESING_PT_web3d", prop="env_wake", guide="web3d-wake", tour=("web3d_wake",), pccheck=("web3d.wake",),
   since="0.2.682")
fn(id="web.sail", order=2008, short="Sail on 3D page", title="Web 3D model: vessels that sail and things that float on the page; the view stays or goes with a vessel",
   family="web", panel="FRESING_PT_web3d", prop="env_sail", guide="web3d-sail", tour=("web3d_sail",), pccheck=("web3d.sail",),
   since="0.2.688")
fn(id="web.marine_detail", order=2010, title="Web 3D model: Marine detail Normal / Fine", family="web", panel="FRESING_PT_web3d",
   prop="marine_detail", guide="web3d-marine", tour=("web3d",), pccheck=("web3d.export",), since="0.2.126")
fn(id="web.light", order=2020, task_ws=('sales', 'houses'), title="Web 3D model with baked light", family="web", panel="FRESING_PT_web3d", prop="light",
   guide="web3d-light", tour=("web3d_light",), pccheck=("web3d.bake",), since="0.2.89", changed="0.2.566")
fn(id="web.moving", short="Moving 3D page", order=2030, title="Web 3D model: cables, ropes, hoses and tracks move with their looks; a milled block is cut as the program plays", family="web",
   panel="FRESING_PT_web3d", prop="animation", guide="web3d-moving", pccheck=("web3d.moving", "web3d.milling"), since="0.2.114",
   changed="0.2.441")                                  # task 0575: a milled block cut on the page
fn(id="web.under", short="3D under sea", order=2040, title="Web 3D model under the sea: seabed, sea cut-away, camera under water", family="web",
   panel="FRESING_PT_web3d", prop="env_mode", guide="web3d-under", pccheck=("web3d.under",), since="0.2.129")
fn(id="web.welds", order=2050, title="Web 3D page: welds with their ripples and heat tint", family="web", panel="FRESING_PT_web3d",
   button="fresing.web3d_export", guide="web3d-welds", pccheck=("web3d.welds",), since="0.2.265", changed="0.2.296")
fn(id="web.player", order=2060, task_ws=('sales', 'houses'), title="Web 3D page: settings, playback, saved views", family="web", panel="FRESING_PT_web3d",
   button="fresing.web3d_export", guide="web3d-player", tour=("web3d",), pccheck=("web3d.export",), since="0.2.112",
   changed="0.2.584")
fn(id="web.view_names", order=2070, task_ws=('sales', 'houses'), title="Web 3D model: View names – camera names or numbered", family="web",
   panel="FRESING_PT_web3d", prop="view_names", guide="web3d-view-names", tour=("web3d",), pccheck=("web3d.export",),
   since="0.2.140")
fn(id="web.page_views", short="3D page views", order=2080, title="Web 3D model: Page views – tick which cameras become saved views", family="web",
   panel="FRESING_PT_web3d", button="fresing.web3d_view", guide="web3d-page-views", tour=("web3d",),
   pccheck=("web3d.export",), since="0.2.253")
fn(id="web.phone", order=2090, task_ws=('sales', 'houses'), short="Web 3D, phone", title="Web 3D page on a phone: one views control, nothing overlapping, the model in the free area",
   family="web", panel="FRESING_PT_web3d", button="fresing.web3d_export", guide="web3d-phone", tour=("web3d",),
   pccheck=("web3d.export",), since="0.2.140", changed="0.2.253")
fn(id="web.film", order=2100, task_ws=('sales', 'animator', 'video'), short="Web 3D Film", title="Web 3D page: Film – the motion seen through the video's camera, with captions, labels and cards",
   family="web", panel="FRESING_PT_web3d", prop="film_captions", guide="web3d-film", tour=("web3d", "lay_film"),
   pccheck=("web3d.film", "app.lesson_lay_film"), lesson="lay_film:12", since="0.2.194")
fn(id="web.lead_motions", order=2110, short="Web 3D Motions", title="Web 3D page: the lead motions as sliders (Motions)",
   family="web", panel="FRESING_PT_web3d", prop="lead_sliders", guide="web3d-motions", tour=("web3d",),
   pccheck=("web3d.lead_motions",), since="0.2.238", changed="0.2.453")
fn(id="web.multi_lift", order=2115, short="Web 3D lift", title="Web 3D page: a multi-crane lift – one slider moves the cranes, the hooks and the load; each crane's share for the bars",
   family="web", panel="FRESING_PT_web3d", prop="lead_sliders", guide="web3d-multi-lift", tour=("multi_lift_page",),
   pccheck=("web3d.multi_lift",), since="0.2.575", changed="0.2.610")      # task 0613a; bars 0613b
fn(id="web.hoist_rope", order=2117, short="Page hoist rope", title="Web 3D page: a crane's hoist rope in its falls – it follows the sliders, the animation and the Film",
   family="web", panel="FRESING_PT_web3d", button="fresing.web3d_export", guide="web3d-hoist-rope", tour=("multi_lift_page",),
   pccheck=("web3d.multi_lift",), since="0.2.611")      # task 0613c
fn(id="web.lifting", order=2118, short="Page lift gear", title="Web 3D page: the lifting gear – slings, chains, shackles, spreaders and box loads go along and move with the crane",
   family="web", panel="FRESING_PT_web3d", button="fresing.web3d_export", guide="web3d-lifting", tour=("lifting_page",),
   pccheck=("web3d.lifting",), since="0.2.625")      # task 0735
fn(id="web.workshop", order=2119, short="Page workshop", title="Web 3D page: the workshop round the machine – its doors open with the slider and in the animation",
   family="web", panel="FRESING_PT_web3d", button="fresing.web3d_export", guide="web3d-workshop", tour=("doors_page",),
   pccheck=("web3d.workshop",), since="0.2.640")      # task 0736
fn(id="web.exploded_views", order=2120, short="Web 3D views", title="Web 3D page: the exploded views as sliders (Motions)",
   family="web", panel="FRESING_PT_web3d", prop="lead_sliders", guide="web3d-exploded-views",
   pccheck=("web3d.explode",), since="0.2.420")      # task 0480g (P3)
fn(id="web.tools", short="3D page tools", order=2130, task_ws=('houses',), title="Web 3D page: part info, measure, slice (several, by a face or X/Y/Z), fade the rest",
   family="web", panel="FRESING_PT_web3d", prop="measure_faces", guide="web3d-tools", tour=("web3d",),
   pccheck=("web3d.export", "web3d.units"), since="0.2.131", changed="0.2.296")

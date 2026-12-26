"""Task 0436: the personas' jobs and what they reach – the coverage check of the first wave.

    ~/venv/bin/python tasks/0436/coverage.py <repo at the tag> [--markdown]

Every entry of core/functions.py must be reached by at least MIN jobs, every test-tour set by a job or a tour pass,
and View / Show me / Build it yourself by at least MIN jobs each. Prints the gaps (exit 1) or the tables.
A job names the functions it will REACH if the persona does the job the obvious way – the session does not get this
list (it would steer it); the lead uses it to check the wave and to read which functions a wave did not touch.
"""

import collections
import json
import os
import re
import subprocess
import sys

MIN = 2

PERSONAS = {
    "N": ("Lotte, newcomer", "Marketing office; flyers and the website; never used Blender or 3D; plain words; "
          "takes the app's offers (welcome, lessons)."),
    "S": ("Mark, sales", "Account manager; shows machines to customers on a laptop; needs pictures, a 3D page and "
          "a video fast; not technical; uses Sales and the Client view."),
    "E": ("Pieter, CAD engineer new to rendering", "Designs in Inventor; knows assemblies, constraints, units; "
          "wants the machine to move right and look right; impatient with 'artist' words."),
    "A": ("Sanne, skilled animator", "Knows Blender (and 3ds Max): keys, curves, cameras, compositing; wants "
          "control and speed; will open Full access when the app is in her way."),
    "C": ("Joost, CNC application engineer", "Writes Fusion CAM programs; knows G-code, tools, holders, coolant; "
          "wants a true milling video for a customer demo."),
    "O": ("Ingrid, offshore project engineer", "Cable-lay and wind-park projects; thinks in sheaves, drums, payout "
          "and sea states; needs a convincing method-statement video."),
    "L": ("Ahmed, lifting planner", "Plans crane lifts at the yard; reads load charts; needs a plan sheet he can "
          "sign and a lift animation for the toolbox talk."),
    "I": ("Ria, team lead / IT", "Installs the app for a team of 8, sets the company folders, checks updates and "
          "the PC check; opens colleagues' projects on the share."),
}

# id: (persona, the job in the persona's words, start, functions reached, tour sets used, learning modes)
JOBS = {
    "N1": ("N", "The app was just installed. Learn how to make a machine move with whatever the app offers, until "
           "I could do it myself.", "fresh settings folder, no project",
           "help.welcome help.first_setup help.start_here learn.hub learn.window learn.show_me learn.build panel.left "
           "panel.essentials panel.next animation.add animation.joint_step animation.build joints.rotate joints.move "
           "help.fr_mark help.quiet_window help.show_panel panel.sections help.tour joints.stack poses.explode "
           "motion.lead_motions", "crane", "view show build"),
    "N2": ("N", "A designer emailed our crane model (a .step file). One nice picture for a flyer; then find the file "
           "on my PC.", "own STEP: Crane A.step",
           "import.step import.drop looks.light_look scene.camera scene.still scene.render_view panel.make "
           "settings.exports help.project_names scene.shapes looks.materials looks.picker structure.tree "
           "scene.blur scene.save help.backups", "", ""),
    "N3": ("N", "Learn milling the way the app teaches it, then show my boss a short clip of the mill.",
           "Learn window: the mill set", "learn.window learn.show_me learn.build learn.question learn.list "
           "milling.cut milling.workpiece milling.chips joints.slide looks.materials animation.build panel.make "
           "queue.video", "mill", "view show build"),
    "N4": ("N", "Our website needs a sunset and a stormy picture of the same machine.", "Learn window: weather",
           "learn.window learn.show_me learn.fresing_projects scene.weather scene.weather_presets "
           "animation.weather_change scene.lightning scene.still scene.night", "weather", "view show"),
    "N5": ("N", "A week later (app started 5 times): tidy the app so it shows only what I use, and find what's new.",
           "her own projects of N2–N4; app restarted between steps", "usage.favourites usage.declutter "
           "usage.my_usage learn.question learn.list learn.next panel.workspace panel.workspace_stars "
           "panel.families help.whats_new usage.profiles", "", ""),
    "S1": ("S", "Show the crane to a customer on my laptop: let him move it, but he must not break anything.",
           "a colleague's crane project (Learn: View of the crane hub, saved)", "panel.client_view help.newer_project learn.hub "
           "panel.colleague_workspace motion.lead_motions animation.build view.measure view.size help.right_click "
           "help.blender_keys panel.task_workspaces structure.visibility", "crane", "view"),
    "S2": ("S", "Email the customer a 3D model he can turn in his browser and on his phone, with the motion.",
           "the crane project of S1", "web.export web.player web.view_names web.page_views web.phone web.film "
           "web.lead_motions web.tools web.light web.surroundings panel.make", "crane", ""),
    "S3": ("S", "A 30-second video for the trade-show screen with our logo and music.",
           "Learn window: the product-video set", "animation.product_video scene.turntable animation.finishing "
           "animation.brand animation.watermark animation.music animation.cards queue.video queue.still "
           "queue.start_later queue.time_test animation.labels animation.lead_motion_step", "productvideo", ""),
    "S4": ("S", "Pictures of the machine in every paint colour, one upright for LinkedIn, with a person next to it "
           "for scale.", "Learn window: the crane hub", "queue.schemes looks.schemes scene.shapes scene.blur animation.people "
           "scene.props scene.props_detail scene.surroundings scene.save scene.start_scene_save queue.still",
           "crane props", ""),
    "S5": ("S", "A picture of our ship working in a wind park for the brochure, in mist and at night.",
           "Help > Make demo project; then the vessel sets", "help.demo help.demo_kits offshore.vessel_motion "
           "offshore.vessel_work offshore.thrusters scene.weather_presets scene.sea_mist scene.night "
           "scene.surroundings scene.heat", "vessel vessel_work", ""),
    "E1": ("E", "Import my Inventor assembly, put it in order, update it to revision B, keep my work.",
           "own STEP: crane A, then B; the mesh crane", "import.step import.update import.two_copies import.again "
           "import.up_axis import.mesh structure.tree structure.move structure.place structure.remove "
           "structure.copy structure.cleanup structure.visibility looks.find looks.rules looks.rule_sets "
           "help.project_names import.drop", "update copies copy place import mesh", ""),
    "E2": ("E", "Make the machine move as built: hinges, slides, cylinders, a scissor, hoses and a drag chain.",
           "Learn window: cylinder, linkage, hoses, chains, drawn hoses", "joints.rotate joints.slide joints.stack "
           "joints.hover joints.cad_position joints.couplings joints.move poses.pose machines.cylinder "
           "machines.mechanism machines.hoses machines.chains flex.draw_hose flex.draw_chain flex.replace_cad "
           "flex.avoid flex.route flex.kinds flex.chain_types flex.id_band flex.chain_fill panel.setup_window",
           "cylinder linkage hoses chains flex_drawn flex_avoid", ""),
    "E3": ("E", "A weldment for a customer review: welds, symbols, the weld list, our logo, the right finishes.",
           "own STEP: the weldments; Learn: welds, faces, decals, finishes", "looks.welds looks.weld_copy "
           "looks.weld_symbols looks.weld_list looks.weld_cad looks.faces looks.decals looks.finishes "
           "looks.carbon looks.rust looks.adjust looks.own_materials looks.picker panel.more_workspaces web.welds "
           "import.export_mesh", "welds faces decals finishes", ""),
    "E4": ("E", "Check the motion for collisions and make assembly instructions with an exploded view.",
           "Learn window: clash, sequence, sequenceframe, cutaway, measure", "animation.clash "
           "animation.clash_model poses.explode animation.sequence looks.xray looks.cutaway view.measure view.size "
           "import.export_mesh animation.back_to_cad animation.fade animation.trails animation.product_video",
           "clash sequence sequenceframe cutaway measure", ""),
    "E5": ("E", "Our gantry and the mill's covers: way covers that slide in and out, a belt and a track.",
           "own STEP: way covers, gantry, tracks", "machines.waycover machines.waycover_two machines.tracks "
           "panel.setup_window joints.couplings animation.motor joints.cad_position",
           "waycover waycover2 tracks gantry", ""),
    "A1": ("A", "Animate the crane my way: my own keys and curves, a camera that flies along, a lead motion.",
           "Learn window: the crane hub", "animation.add animation.joint_step animation.build animation.graph_keys "
           "animation.camera_path animation.fade animation.trails animation.motor animation.lead_motion_step "
           "animation.back_to_cad motion.lead_motions help.blender_all help.blender_editors help.quiet_menus "
           "settings.keys panel.task_workspaces scene.camera scene.start_scene_save", "crane", "show"),
    "A2": ("A", "Finish a video: labels with lines, title and end card, music, people walking for scale.",
           "Learn window: people, props, the product video", "animation.labels animation.finishing animation.cards "
           "animation.music animation.brand animation.watermark animation.people scene.props_detail scene.props "
           "queue.video", "people props productvideo", ""),
    "A3": ("A", "A short film where the weather turns: sun, storm with lightning, hail, then calm and hot.",
           "Learn window: weather, marine", "scene.weather scene.weather_presets animation.weather_change "
           "scene.lightning scene.sea_mist scene.hail scene.heat scene.night animation.weather_step "
           "scene.sea_ground looks.marine", "weather marine", "build"),
    "A4": ("A", "Queue the night's renders: stills, two videos, a time test first, start at 22:00.",
           "her projects of A1–A3", "queue.still queue.video queue.time_test queue.start_later queue.schemes "
           "scene.render_view help.backups panel.make settings.exports scene.turntable", "crane", ""),
    "A5": ("A", "A house from House Planner as the backdrop of a machine film.", "the format's sample package",
           "house.import house.toolbox scene.surroundings scene.weather", "house", ""),
    "C1": ("C", "My Fusion program on our mill: the true cut, chips, air and coolant, for a customer demo.",
           "Learn window: mill, tools, marks, air, coolant, gantry", "cnc.machine cnc.gcode cnc.acceleration "
           "cnc.tools milling.from_cnc milling.cut milling.cut_look milling.marks milling.chips cnc.air cnc.coolant "
           "milling.workpiece panel.setup_window", "mill tools marks air coolant gantry", "build"),
    "C2": ("C", "Show the tool changes: by hand, a person at the machine, the carousel and the double arm.",
           "Learn window: atc, doublearm, operator", "cnc.toolchange_hand cnc.toolchange_person cnc.atc "
           "cnc.doublearm cnc.tools cnc.gcode", "atc doublearm operator", ""),
    "C3": ("C", "A 4th-axis and a 5-axis part, with coolant running over the machine.",
           "Learn window: rotary4, rotary5, liquid sets", "cnc.rotary4 cnc.rotary5 cnc.liquid cnc.coolant "
           "milling.cut_look", "rotary4 rotary5 liquid liquid4 liquid5 liquid_lab", ""),
    "C4": ("C", "I have no program yet: let the app make the toolpath and show it.", "Learn window: toolpath",
           "milling.toolpath milling.fast_map milling.workpiece milling.marks cnc.machine", "toolpath", ""),
    "O1": ("O", "Route the cable over the sheaves from the drum, with the drum paying out layer by layer.",
           "Learn window: cables, spool, swivel, drawn cable", "offshore.cables paths.draw_cable paths.cable_kinds "
           "offshore.spool offshore.swivel joints.couplings offshore.served_cable", "cables spool swivel served",
           ""),
    "O2": ("O", "The cable going into the sea from a moving vessel and settling on the seabed.",
           "Learn window: sea cable, moving cable, vessel", "offshore.sea_cable offshore.moving_cable "
           "offshore.settle offshore.vessel_motion offshore.vessel_work offshore.thrusters scene.surroundings "
           "scene.sea_ground looks.marine animation.vessel_step", "sea_cable moving_cable vessel vessel_work "
           "marine", ""),
    "O3": ("O", "A 3D page of the vessel at sea for the client, with the seabed and the moving cable.",
           "her project of O2", "web.export web.under web.moving web.marine_detail web.surroundings web.film "
           "web.player web.lead_motions web.page_views web.phone web.tools web.view_names", "marine", ""),
    "L1": ("L", "Plan the lift of a pump skid with the yard crane and print the plan sheet.",
           "Learn window: lifting", "lifting.first_use lifting.place lifting.setup lifting.load lifting.cog "
           "lifting.hook lifting.rig lifting.hang lifting.reeve lifting.path lifting.data_box lifting.clearance "
           "lifting.zones lifting.sheet", "lifting", ""),
    "L2": ("L", "Our own crane is not in the list: make it, enter its real load chart, use it in the plan.",
           "Learn window: crane set-up, make a crane", "lifting.crane_setup lifting.make lifting.chart_entry "
           "lifting.place lifting.path help.windows", "crane_setup lifting_make", ""),
    "L3": ("L", "The lift animation for the toolbox talk, with the data box in the video.", "his plan of L1",
           "lifting.path lifting.data_box animation.build queue.video lifting.hang lifting.cog lifting.load "
           "lifting.hook lifting.rig lifting.reeve lifting.setup lifting.clearance lifting.zones lifting.sheet "
           "lifting.first_use lifting.chart_entry lifting.make lifting.crane_setup", "lifting", ""),
    "I1": ("I", "Install it for the team: our folders on the share, our export place, the assets, the graphics "
           "card, then the PC check.", "fresh settings folder", "help.first_setup help.settings settings.locations "
           "settings.exports settings.assets settings.graphics panel.own_workspaces usage.profiles help.pc_check "
           "help.tools help.about help.windows help.fr_mark help.updates", "", ""),
    "I2": ("I", "Open a colleague's project on the share while she has it open; a project from a newer version; "
           "the backups after a crash.", "two settings folders, one project", "panel.colleague_workspace "
           "help.newer_project help.backups help.project_names panel.client_view panel.own_workspaces "
           "help.blender_keys", "crane", ""),
    "I3": ("I", "After an update: what's new, is everything still there, run the test tour of the new things.",
           "an older version's settings folder, then the new tag", "help.whats_new help.updates help.tour "
           "learn.next panel.families panel.workspace panel.more_workspaces panel.task_workspaces "
           "panel.essentials help.pc_check help.demo_kits help.about help.demo settings.assets learn.fresing_projects help.tools "
           "help.blender_all help.blender_editors help.quiet_menus help.settings settings.graphics help.welcome", "", ""),
    "S6": ("S", "A month in: my favourite buttons on top, hide what I never use, see what I use; the app's own help "
           "when I am lost.", "his projects; app restarted between steps", "usage.favourites usage.declutter "
           "usage.my_usage panel.workspace_stars learn.next learn.question panel.sections panel.left panel.next "
           "help.start_here help.show_panel help.quiet_window settings.keys help.right_click help.whats_new "
           "learn.hub", "", ""),
    "A6": ("A", "The look pass for a hero shot: welds, logos, painted faces, finishes, rust, my own material, the "
           "light – and a 3D page with the welds.", "Learn window: looks, welds, faces, decals, finishes",
           "looks.welds looks.weld_copy looks.weld_symbols looks.weld_list looks.weld_cad looks.faces looks.decals "
           "looks.finishes looks.carbon looks.rust looks.adjust looks.own_materials looks.rule_sets looks.rules "
           "looks.find looks.schemes looks.light_look scene.light looks.xray looks.cutaway web.welds web.light "
           "looks.picker", "looks welds faces decals finishes cutaway", ""),
    "A7": ("A", "A film of the hydraulic arm: hoses, chains and cylinders follow the motion, nothing goes through "
           "anything, my own keys on the slow part.", "Learn window: cylinder, linkage, hoses, chains, flex sets",
           "machines.cylinder machines.mechanism machines.hoses machines.chains flex.draw_hose flex.draw_chain "
           "flex.replace_cad flex.avoid flex.route flex.kinds flex.chain_types flex.id_band flex.chain_fill "
           "joints.hover poses.pose animation.clash animation.clash_model animation.graph_keys "
           "animation.camera_path machines.waycover machines.waycover_two machines.tracks animation.sequence",
           "cylinder linkage hoses chains flex_drawn flex_avoid waycover tracks", ""),
    "E6": ("E", "A layout: our machine twice, a supplier's OBJ conveyor next to it, my STEP folder on the share.",
           "own STEP + the mesh files", "import.two_copies import.mesh import.up_axis import.again import.update "
           "import.drop structure.move structure.place structure.copy structure.remove structure.cleanup "
           "looks.find looks.rules looks.rule_sets settings.locations import.export_mesh",
           "copies mesh place copy", ""),
    "C5": ("C", "Teach the apprentices with the Education workspace: tool changes, 4th and 5th axis, coolant, a "
           "toolpath the app makes.", "Learn window + Show me / Build it yourself", "cnc.toolchange_hand "
           "cnc.toolchange_person cnc.atc cnc.doublearm cnc.rotary4 cnc.rotary5 cnc.liquid cnc.air "
           "cnc.acceleration milling.from_cnc milling.toolpath milling.fast_map learn.show_me learn.build "
           "help.tour", "mill atc doublearm rotary4 rotary5 liquid toolpath", "view show build"),
    "O4": ("O", "The method-statement video: the vessel works, the cable pays out from the drum over the sheaves "
           "and settles, the weather turns to hail, the camera follows.", "her projects of O1–O2",
           "offshore.cables offshore.spool offshore.swivel offshore.served_cable offshore.sea_cable "
           "offshore.moving_cable offshore.settle paths.draw_cable paths.cable_kinds animation.vessel_step "
           "animation.weather_step scene.hail animation.camera_path animation.lead_motion_step queue.video "
           "web.under web.moving web.marine_detail", "sea_cable moving_cable spool", ""),
    "N6": ("N", "The architect sent a house from House Planner; a picture of it for the website, morning light.",
           "the format's sample package", "house.import house.toolbox scene.weather scene.still looks.light_look "
           "scene.light", "house", ""),
}

# The test tour, whole: four passes of about 33 stops (every stop's Go + OK / Problem), by the tour's own sets.
TOUR_PASSES = 4


def read(root):
    sys.path.insert(0, os.path.join(root, "fresing_render"))
    from core import functions   # noqa: E402
    sets = sorted(set(re.findall(r'^\s*stop\(\s*"[a-z0-9_]+",\s*[A-Z_]+,\s*"([a-z0-9_]+)"',
                                 open(os.path.join(root, "fresing_render", "blender", "tour.py")).read(), re.M)))
    sets += ["crane"] + sorted(set(re.findall(r'@tour_set\(\s*"([a-z0-9_]+)"',
                                  open(os.path.join(root, "fresing_render", "blender", "tour.py")).read())))
    return functions.FUNCTIONS, sorted(set(sets) - {"id"})


def main():
    root = sys.argv[1]
    fns, sets = read(root)
    reach = collections.defaultdict(list)
    bad = []
    for j, (p, words, start, fs, ss, modes) in JOBS.items():
        for f in fs.split():
            (reach[f].append(j) if f in fns else bad.append(f"{j}: no function '{f}'"))
        for s in ss.split():
            if s not in sets:
                bad.append(f"{j}: no tour set '{s}'")
    few = {f: reach.get(f, []) for f in fns if len(reach.get(f, [])) < MIN}
    used_sets = {s for v in JOBS.values() for s in v[4].split()}
    modes = collections.Counter(m for v in JOBS.values() for m in v[5].split())
    per_persona = collections.Counter(v[0] for v in JOBS.values())
    print(f"{len(fns)} functions, {len(JOBS)} jobs, {len(PERSONAS)} personas {dict(per_persona)}")
    counts = collections.Counter(len(reach.get(f, [])) for f in fns)
    print("jobs per function:", dict(sorted(counts.items())))
    print(f"tour sets used by a job: {len(used_sets & set(sets))} of {len(sets)}; not by a job:",
          sorted(set(sets) - used_sets) or "none", f"(all {len(sets)} in the {TOUR_PASSES} tour passes)")
    print("learning modes:", dict(modes))
    for b in bad:
        print("BAD", b)
    for f, js in sorted(few.items()):
        print(f"FEW {f}: {js}")
    if "--markdown" in sys.argv:
        print("\n| function | family | jobs |\n|---|---|---|")
        for f in sorted(fns):
            print(f"| `{f}` | {fns[f].family} | {' '.join(reach.get(f, []))} |")
    if "--json" in sys.argv:
        json.dump({f: reach.get(f, []) for f in fns}, sys.stdout)
    sys.exit(1 if (bad or few or min(modes.get(m, 0) for m in ("view", "show", "build")) < MIN) else 0)


if __name__ == "__main__":
    main()

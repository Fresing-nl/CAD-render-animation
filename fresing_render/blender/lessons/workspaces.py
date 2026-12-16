"""The Workspaces chapter (task 0304; owner's list 23 Nov: "the different learnhub tutorials teach the user to use the
different workspaces"): one short lesson per built-in workspace – not All functions, not the Client view, not Full
access. Each lesson switches to the workspace, points at what it is for, and switches back to All functions at its
end (the Learn window's new project starts there).

A lesson = three steps: switch to it (done once the project was in it while the lesson looked: ``lesson.seen``), look
at the one thing it is for (a read step: Got it), back to All functions (done once it was in it and is not any more).
"""

from __future__ import annotations

import bpy

from ..lesson import WORKSPACES, Lesson, Step, lesson, marked, read_step, seen

ALL = "All functions"


def _name(scene) -> str:
    from .. import workspaces
    return workspaces.name_of(scene)


def _pick(name: str):
    def do(scene):
        res = bpy.ops.fresing.workspace_pick(name=name)
        if res != {"FINISHED"}:
            raise RuntimeError(f"Workspace returned {res}")
    return do


def _in(key: str, name: str):
    """Done once the project was in the workspace while the lesson looked."""
    return seen(f"ws_{key}.in", lambda scene: _name(scene) == name)


def _back(key: str, name: str):
    """Done once it was in it and is not any more."""
    return lambda scene: marked(scene, f"ws_{key}.in") and _name(scene) != name


lesson(Lesson(
    "ws_essentials", "Essentials",
    'Essentials is where a new user starts: what a first good picture and a simple motion need.',
    [
        Step("panel.essentials", "Switch to Essentials",
             'Click Workspace (left panel) and pick Essentials. Import, sorting into groups and materials, '
             'surroundings and light, cameras, a joint and a pose, Build & play, a picture or a turntable. Pick '
             'another workspace for more.',
             more='Essentials is where a new user starts: what a first good picture and a simple motion need.',
             do=_pick('Essentials'), done=_in("essentials", 'Essentials')),
        Step("looks.picker", 'Materials from pictures',
             '3 Looks: click a group, then pick its material from the pictures – steel, paint, rubber, glass …',
             more='Essentials hides what a first picture does not need, so the side panel stays short.',
             **read_step("ws_essentials.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("essentials", 'Essentials')),
    ], set="crane", chapter=WORKSPACES))


lesson(Lesson(
    "ws_cnc", "CNC & machining",
    'CNC & machining is for machine tools: G-code, toolpaths, axes, tools, milling, way covers and the clash '
    'check.',
    [
        Step("panel.workspace", "Switch to CNC & machining",
             'Click Workspace (left panel) and pick CNC & machining. It hides the sea, cables and drums, weather '
             'and exploded views.',
             more='CNC & machining is for machine tools: G-code, toolpaths, axes, tools, milling, way covers and '
                  'the clash check.',
             do=_pick('CNC & machining'), done=_in("cnc", 'CNC & machining')),
        Step("cnc.machine", 'The CNC machine: axes from the model',
             "4 Motion > CNC machine: once the machine's slides are joints (4 Motion > Joints), Find the axes takes "
             'them as X, Y and Z, with the spindle – then a G-code program can run on it.',
             more='Milling shows the workpiece being cut while the program runs; Make a toolpath writes a program'
                  ' for you.',
             **read_step("ws_cnc.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("cnc", 'CNC & machining')),
    ], set="mill", chapter=WORKSPACES))


lesson(Lesson(
    "ws_offshore", "Offshore & cable laying",
    'Offshore & cable laying is for work at sea: sea and seabed, vessel motion, cables, drums and carousels.',
    [
        Step("panel.workspace", "Switch to Offshore & cable laying",
             'Click Workspace (left panel) and pick Offshore & cable laying. Cylinders and weather stay; G-code, '
             'tools and milling are hidden.',
             more='Offshore & cable laying is for work at sea: sea and seabed, vessel motion, cables, drums and '
                  'carousels.',
             do=_pick('Offshore & cable laying'), done=_in("offshore", 'Offshore & cable laying')),
        Step("offshore.sea_cable", 'A cable into the sea',
             '4 Motion > Cables and paths: a cable runs from the vessel over its sheaves into the sea and lies '
             'down on the seabed.',
             more='5 Scene & Render > Vessel motion lets the vessel heave, pitch and roll with the waves.',
             **read_step("ws_offshore.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("offshore", 'Offshore & cable laying')),
    ], set="sea_cable", chapter=WORKSPACES))


lesson(Lesson(
    "ws_product", "Product design & R&D",
    'Product design & R&D is for showing how a product is made: looks and paint, exploded views, assembly '
    'sequence, slice, turntable and the web 3D model.',
    [
        Step("panel.workspace", "Switch to Product design & R&D",
             'Click Workspace (left panel) and pick Product design & R&D. G-code, milling, cables and the sea are'
             ' hidden.',
             more='Product design & R&D is for showing how a product is made: looks and paint, exploded views, '
                  'assembly sequence, slice, turntable and the web 3D model.',
             do=_pick('Product design & R&D'), done=_in("product", 'Product design & R&D')),
        Step("looks.cutaway", 'Slice: look inside',
             '3 Looks > Slice cuts the model open with a plane, so the inside shows – in the view and in '
             'pictures.',
             more='An assembly sequence step (6 Animation) takes the product apart and puts it together again, '
                  'part by part.',
             **read_step("ws_product.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("product", 'Product design & R&D')),
    ], set="sequence", chapter=WORKSPACES))


lesson(Lesson(
    "ws_education", "Education & training",
    'Education & training is for learning the app on the test models: every kind of motion, the animation steps '
    'and the camera.',
    [
        Step("panel.workspace", "Switch to Education & training",
             'Click Workspace (left panel) and pick Education & training. Only the web 3D model is hidden.',
             more='Education & training is for learning the app on the test models: every kind of motion, the '
                  'animation steps and the camera.',
             do=_pick('Education & training'), done=_in("education", 'Education & training')),
        Step("learn.hub", 'The Learning hub',
             "The left panel's Learning hub: View a finished sample, Show me, or Build it yourself – the same "
             'three ways as the Learn window.',
             more='Fresing > Learn… lists every lesson; Fresing > My learning list keeps the functions you want '
                  'to learn.',
             **read_step("ws_education.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("education", 'Education & training')),
    ], set="crane", chapter=WORKSPACES))


lesson(Lesson(
    "ws_lifting", "Lifting plans",
    'Lifting plans is for planning a lift with a ready-rigged crane from the library: place it, the load and its '
    'CoG, hook to here, crane use.',
    [
        Step("panel.workspace", "Switch to Lifting plans",
             'Click Workspace (left panel) and pick Lifting plans. Import, structure, looks, scene, animation and'
             ' the render queue stay; CNC, milling, cables and the sea are hidden.',
             more='Lifting plans is for planning a lift with a ready-rigged crane from the library: place it, the'
                  ' load and its CoG, hook to here, crane use.',
             do=_pick('Lifting plans'), done=_in("lifting", 'Lifting plans')),
        Step("lifting.place", 'Place a crane',
             '8 Lifting plan > Start the Lifting plan…: then pick a crane from the library and place it beside the '
             'load; the checks follow every move.',
             more='The plan\'s words say what was checked and with which numbers – never "safe".',
             **read_step("ws_lifting.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("lifting", 'Lifting plans')),
    ], set="lifting", chapter=WORKSPACES))


lesson(Lesson(
    "ws_sales", "Sales",
    'Sales is for making outputs from a finished project: saved scenes, looks and paint schemes, logos, '
    'surroundings and weather, pictures, turntable, product video, 3D page.',
    [
        Step("panel.task_workspaces", "Switch to Sales",
             "Click Workspace (left panel) and pick Sales. The model's import, structure and making joints are "
             'hidden; unlike the Client view nothing is locked.',
             more='Sales is for making outputs from a finished project: saved scenes, looks and paint schemes, '
                  'logos, surroundings and weather, pictures, turntable, product video, 3D page.',
             do=_pick('Sales'), done=_in("sales", 'Sales')),
        Step("looks.schemes", 'Paint schemes: the same machine in another colour',
             '3 Looks > Paint schemes: save the colours as a scheme, change them, save another – a customer sees '
             'both.',
             more='Joints and poses still move, to show the machine working.',
             **read_step("ws_sales.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("sales", 'Sales')),
    ], set="crane", chapter=WORKSPACES))


lesson(Lesson(
    "ws_quick", "Quick render",
    'Quick render is for one picture or a turntable from a STEP file, and nothing else.',
    [
        Step("panel.task_workspaces", "Switch to Quick render",
             'Click Workspace (left panel) and pick Quick render. Import, groups and looks, surroundings, light '
             'and camera, then Make.',
             more='Quick render is for one picture or a turntable from a STEP file, and nothing else.',
             do=_pick('Quick render'), done=_in("quick", 'Quick render')),
        Step("scene.light", 'Surroundings and light',
             "5 Scene & Render: pick the surroundings and a light look – the picture's mood in two clicks.",
             more='Then Make > Render this view, or a camera and Render image.',
             **read_step("ws_quick.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("quick", 'Quick render')),
    ], set="crane", chapter=WORKSPACES))


lesson(Lesson(
    "ws_animator", "Animator",
    'Animator is for motion and video: joints, cylinders, mechanisms, poses, animation steps, cameras and camera '
    'paths, labels, video finishing and the render queue.',
    [
        Step("panel.task_workspaces", "Switch to Animator",
             'Click Workspace (left panel) and pick Animator. Looks and outputs other than the video stay out of '
             'the way.',
             more='Animator is for motion and video: joints, cylinders, mechanisms, poses, animation steps, '
                  'cameras and camera paths, labels, video finishing and the render queue.',
             do=_pick('Animator'), done=_in("animator", 'Animator')),
        Step("animation.labels", 'Labels that point at parts',
             '6 Animation > Labels: a label with a line to a part, which follows the part through the video.',
             more='Each label can fade in and out at its own time in the animation.',
             **read_step("ws_animator.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("animator", 'Animator')),
    ], set="crane", chapter=WORKSPACES))


lesson(Lesson(
    "ws_reviewer", "Reviewer",
    'Reviewer is for looking at a finished model: saved scenes, slice, X-ray, poses and exploded views, labels, '
    'visibility sets, playing the animation and the clash check.',
    [
        Step("panel.task_workspaces", "Switch to Reviewer",
             'Click Workspace (left panel) and pick Reviewer. Nothing that builds the model is shown.',
             more='Reviewer is for looking at a finished model: saved scenes, slice, X-ray, poses and exploded '
                  'views, labels, visibility sets, playing the animation and the clash check.',
             do=_pick('Reviewer'), done=_in("reviewer", 'Reviewer')),
        Step("animation.clash", 'The clash check',
             '6 Animation > Clash check: every moment of the animation is checked; parts that run into each other'
             ' are listed and shown red.',
             more='Click a row to go to the moment of the clash.',
             **read_step("ws_reviewer.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("reviewer", 'Reviewer')),
    ], set="clash", chapter=WORKSPACES))


lesson(Lesson(
    "ws_welding", "Welding",
    'Welding is for welds on a model and pictures of them: placement, types, looks, finish and rust.',
    [
        Step("panel.more_workspaces", "Switch to Welding",
             'Click Workspace (left panel) and pick Welding. CNC, cables, animation and video are hidden.',
             more='Welding is for welds on a model and pictures of them: placement, types, looks, finish and '
                  'rust.',
             do=_pick('Welding'), done=_in("welding", 'Welding')),
        Step("looks.welds", 'Welds',
             '3 Looks > Welds: a weld along an edge between two parts – its type, size and look.',
             more='The welds can come from the CAD model too; a weld list goes out with the pictures.',
             **read_step("ws_welding.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("welding", 'Welding')),
    ], set="welds", chapter=WORKSPACES))


lesson(Lesson(
    "ws_builder", "Machine builder",
    'Machine builder is for making a machine move: structure, place, joints, cylinders, mechanisms, way covers, '
    'hoses, drag chains, tracks, a first animation and the clash check.',
    [
        Step("panel.more_workspaces", "Switch to Machine builder",
             'Click Workspace (left panel) and pick Machine builder. Looks, video and outputs are hidden.',
             more='Machine builder is for making a machine move: structure, place, joints, cylinders, mechanisms,'
                  ' way covers, hoses, drag chains, tracks, a first animation and the clash check.',
             do=_pick('Machine builder'), done=_in("builder", 'Machine builder')),
        Step("machines.cylinder", 'A cylinder',
             '4 Motion > Cylinders: the barrel and rod of a hydraulic cylinder follow the arm they push.',
             more='The Set-up window (right panel) builds a CNC mill or a mechanism one step at a time.',
             **read_step("ws_builder.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("builder", 'Machine builder')),
    ], set="cylinder", chapter=WORKSPACES))


lesson(Lesson(
    "ws_video", "Video producer",
    'Video producer is for the video of a model that already moves: animation steps, camera paths, labels, '
    'picture cards, music, brand kit, watermark, title and captions, render queue.',
    [
        Step("panel.more_workspaces", "Switch to Video producer",
             'Click Workspace (left panel) and pick Video producer. Import, structure and making joints are '
             'hidden.',
             more='Video producer is for the video of a model that already moves: animation steps, camera paths, '
                  'labels, picture cards, music, brand kit, watermark, title and captions, render queue.',
             do=_pick('Video producer'), done=_in("video", 'Video producer')),
        Step("animation.music", 'Music',
             '6 Animation > Music (it shows once the project has an animation): a music track under the video, '
             'faded in and out.',
             more='Title and end cards, captions and the brand kit are beside it.',
             **read_step("ws_video.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("video", 'Video producer')),
    ], set="productvideo", chapter=WORKSPACES))


lesson(Lesson(
    "ws_houses", "Houses",
    'Houses is for a house from House Planner in its place: surroundings, weather and time of day, light, camera,'
    ' picture, turntable and the 3D page.',
    [
        Step("panel.more_workspaces", "Switch to Houses",
             'Click Workspace (left panel) and pick Houses. Machine motion, CNC and cables are hidden.',
             more='Houses is for a house from House Planner in its place: surroundings, weather and time of day, '
                  'light, camera, picture, turntable and the 3D page.',
             do=_pick('Houses'), done=_in("houses", 'Houses')),
        Step("house.import", 'A house from House Planner',
             '5 Scene & Render > House from House Planner: the house House Planner made comes in on its plot, '
             'with its rooms and light.',
             more='Weather and time of day show it at sunrise, at noon or in the rain.',
             **read_step("ws_houses.look")),
        Step("panel.workspace", "Back to All functions",
             "Click Workspace and pick All functions: the side panel shows everything again.",
             more="A project keeps its workspace when it is saved. Fresing > Settings sets the one new projects start "
                  "in.",
             do=_pick(ALL), done=_back("houses", 'Houses')),
    ], set="house", chapter=WORKSPACES))

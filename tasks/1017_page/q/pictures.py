"""1017q inspection plates. Run with the project's bpy Python and VTK 9.5+. Optional arguments are cab ids."""
from dataclasses import replace
from pathlib import Path
import sys

import bpy  # noqa: F401
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core.vehicles import cab_move, kit, modular, parts, spec, truck_frame

SIZES = dict(long_round="sleeper", site="day", electric="low_entry")
RING = ("CAB BOX SILL", "A POST", "LATCH POST", "REAR CORNER", "SILL DOUBLER", "CAB CANT",
        "SCREEN HEADER", "REAR HEADER", "ROOF OUTRIGGER", "CAB FLOOR LONG", "CAB FLOOR END", "CAB FLOOR RISER", "ARCH TIE", "CAB SEAT CROSS",
        "CAB SEAT CAPTIVE", "CAB SEAT CLAMP", "BERTH BACKING", "BERTH DETENT", "BERTH CLIP BRIDGE", "BERTH CORNER", "JAMB WEB", "PILLAR BACK", "PILLAR LEAF", "PILLAR EAR",
        "KEEPER PLATE", "LOCK KEEPER", "HINGE PIN", "CHECK ", "ROOF BOW", "ROOF HALF", "ROOF HEADER",
        "ROOF SIDE", "BOW LAP", "VENT SIDE MEMBER", "VENT RETURN", "VENT HINGE", "VENT LOCK",
        "VENT KNUCKLE", "VENT LID", "VENT KEEPER", "VENT RELEASE", "FAIRING FOOT", "HATCH CURB", "HATCH GASKET", "ROOF WIRE",
        "MARKER SOCKET", "HARNESS CLIP", "HINGE EAR", "ROOF HATCH FRAME")
MOUNTS = ("CAB FRONT ", "CAB REAR ", "CAB SPRING ", "CAB HINGE", "CAB PIVOT", "CAB LOCK", "CAB BRACKET",
          "CAB TILT", "CAB ROLL", "TILT ", "STRIKER ", "REAR FLOOR", "REAR BEAM WEB", "LOCK BRIDGE", "DAMPER GUSSET", "DAMPER LUG", "FRONT SPRING")
BASE = ("STEP ", "TREAD ", "HANGER ", "BEARER ", "OUTRIGGER ", "DROPPED ", "EXTENSION ", "RECOVERY ",
        "IMPACT ", "END PLATE", "GUARD ", "UNDERRUN ", "RAIL SHOE", "TOW SOCKET", "BEAM GUSSET", "CHASSIS RAIL", "FRONT CROSS")


def assembly(kind):
    sp = spec.change(spec.new("truck", design="truck_"+kind, seed=3, quality="full"),
                     cab=SIZES[kind], cab_set="work", cab_load="few")
    pieces = modular.pieces_at(truck_frame.FRAME.layout(sp), "full")
    cab = next(p for p in pieces if p.kind == "cab")
    result, doors = [], {}
    for item in pieces:
        if item.kind not in ("cab", "cab_part", "rails") and not item.module.id.startswith(
                ("behind_door", "behind_steps", "behind_bumper", "behind_roof")):
            continue
        model = modular.model_of(item, "full", True, truck_frame.BUDGET)
        placed = modular.spun(model, replace(item, at=tuple(np.subtract(item.at, cab.at))))
        for p, q in zip(model.parts, placed.parts):
            if hasattr(p, "tie"):
                q.tie = p.tie
            result.append(q)
        doors.update(placed.doors)
    return result, doors


def pose(ps, doors, **shares):
    m = np.eye(4)
    a = np.radians(-doors["cab"].far * shares.get("cab", 0.))
    c, s = np.cos(a), np.sin(a)
    m[:3, :3] = ((c, 0, s), (0, 1, 0), (-s, 0, c))
    m[:3, 3] = doors["cab"].pivot - m[:3, :3] @ doors["cab"].pivot
    return [replace(p, V=cab_move.follow(p.V, p.tie, m)) if p.node == cab_move.LINKS else p
            for p in parts.opened(ps, doors, shares)]


def plate(name, rows, pixels=578):
    """Orthographic inspection views. VTK's headless EGL renderer reads the actual triangles."""
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
    from vtkmodules.vtkRenderingCore import vtkRenderer, vtkPolyDataMapper, vtkActor, vtkWindowToImageFilter
    from vtkmodules.vtkRenderingOpenGL2 import vtkEGLRenderWindow
    from vtkmodules.vtkIOImage import vtkJPEGWriter

    window = vtkEGLRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(pixels*len(rows[0]), pixels*len(rows))
    window.SetMultiSamples(4)
    scene = vtkRenderer()
    window.AddRenderer(scene)
    scene.SetBackground(.91, .93, .95)
    scene.SetBackground2(.98, .98, .97)
    scene.GradientBackgroundOn()
    camera = scene.GetActiveCamera()
    camera.ParallelProjectionOn()
    camera.SetPosition(0., 0., 8.)
    camera.SetParallelScale(len(rows)/2)
    for i, row in enumerate(rows):
        for j, (ps, eye, primer) in enumerate(row):
            rotation = np.array(Vector(eye).to_track_quat("Z", "Y").to_matrix())
            V = np.concatenate([p.V for p in ps]) @ rotation
            V = (V-(V.min(0)+V.max(0))/2) * (.90 / np.ptp(V[:, :2], axis=0).max())
            V += (j+.5-len(row)/2, len(rows)/2-i-.5, 0.)
            offsets = np.cumsum([0]+[len(p.V) for p in ps])
            triangles = np.concatenate([p.T+k for p, k in zip(ps, offsets)])
            normals = np.concatenate([p.N for p in ps]) @ rotation

            def paint(p):
                if not primer:
                    return (146, 156, 166)
                if p.mat in ("chrome", "zinc", "brass"):
                    return (198, 169, 108)
                if p.name.startswith(MOUNTS) or p.mat in ("black", "rubber", "seal", "chassis", "hose"):
                    return (83, 95, 106)
                if p.mat in ("alu", "steel", "stainless", "bright"):
                    return (158, 169, 180)
                return (181, 81, 51)

            colours = np.repeat([paint(p) for p in ps], [len(p.T) for p in ps], axis=0)
            mesh = vtkPolyData()
            points = vtkPoints()
            points.SetData(numpy_to_vtk(V, deep=True))
            mesh.SetPoints(points)
            faces = vtkCellArray()
            faces.SetData(3, numpy_to_vtkIdTypeArray(triangles.astype("i8").ravel(), deep=True))
            mesh.SetPolys(faces)
            mesh.GetPointData().SetNormals(numpy_to_vtk(normals.astype("f"), deep=True))
            mesh.GetCellData().SetScalars(numpy_to_vtk(colours.astype("u1"), deep=True))
            mapper = vtkPolyDataMapper()
            mapper.SetInputData(mesh)
            actor = vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetAmbient(.29)
            actor.GetProperty().SetDiffuse(.75)
            actor.GetProperty().SetSpecular(.18)
            actor.GetProperty().SetSpecularPower(24)
            scene.AddActor(actor)
    scene.ResetCameraClippingRange()
    window.Render()
    shot = vtkWindowToImageFilter()
    shot.SetInput(window)
    shot.Update()
    writer = vtkJPEGWriter()
    writer.SetFileName(str(HERE / (name+".jpg")))
    writer.SetQuality(91)
    writer.SetInputConnection(shot.GetOutputPort())
    writer.Write()
    window.Finalize()


def cylinder(ps, doors):
    """Cut along the two eyes at actual rest, half and service positions."""
    ram = [p for p in ps if p.name.startswith("CAB TILT CYLINDER")]
    views = []
    for share in (0., .5, 1.):
        cut = []
        for p in pose(ram, doors, cab=share):
            y = (p.V[:, 1].min()+p.V[:, 1].max())/2
            mesh = kit.manifold(p).trim_by_plane((0., 1., 0.), y)
            part = kit.solid(p.name, p.mat, mesh)
            if p.name.endswith(" STAGE"):
                part = replace(part, mat="zinc")
            cut.append(part)
        views.append((cut, (0., -1., 0.), True))
    plate("stroke", [views], 510)


def drawings(kind, ps, doors):
    frame = [p for p in ps if p.name.startswith(RING + MOUNTS)]
    angles = [(1.,.22,.19), (-.18,1.,.24), (-1.,-.19,.20), (.22,-1.,.27)]
    for colour in (False, True):
        views = [(frame, a, colour) for a in angles]
        plate(kind+("-primer" if colour else "-grey"), [views[:2], views[2:]])
    base = []
    for p in ps:
        if (p.name.startswith(BASE) or p.name == "STEP") and p.name not in ("STEP WELL", "STEP HOUSING"):
            if p.name == "CHASSIS RAIL":
                p = kit.solid(p.name, p.mat, kit.manifold(p).trim_by_plane((1., 0., 0.), -.83))
            base.append(p)
    wet = [p for p in ps if p.node.startswith(("door_fl", "behind_door.")) and not p.name.startswith(
        ("CAB DOOR", "DOOR LINING", "DOOR HANDLE", "HANDLE POCKET", "DOOR GLASS", "DOOR TRIM", "MIRROR", "DOOR RUBBER"))]
    open_door = pose(frame+wet, doors, door_fl=1., **{"behind_door.latch": 1., "behind_door.check": 1.})
    tilted = pose(frame+base, doors, cab=1.)
    plate(kind+"-details", [[(open_door, (-.92,.66,.29), True), (tilted, (.23,-1.,.23), True)],
                            [(base, (.6, .58, -1.), True), (wet, (.06,1.,.11), False)]])
    if kind == "long_round":
        cylinder(ps, doors)
        cuts = []
        for n, low, high, angle in (("CAB BOX SILL", .20, .36, (1,.22,.21)),
                                    ("LATCH POST", 1.80, 1.95, (.17, .24, 1.)),
                                    ("CAB CANT RAIL", .20, .32, (1,.17,.19))):
            axis = (0.,0.,1.) if n.endswith("POST") else (1.,0.,0.)
            for p in ps:
                if p.name == n and p.V[:,1].mean() > 0 and p.V.dot(axis).min() < high and p.V.dot(axis).max() > low:
                    mesh = kit.manifold(p).trim_by_plane(axis, low).trim_by_plane(tuple(-np.array(axis)), -high)
                    cuts.append(([kit.solid(n, "galv", mesh)], angle, True))
                    break
        assert len(cuts) == 3
        plate("sections", [cuts], 500)


if __name__ == "__main__":
    for kind in sys.argv[1:] or SIZES:
        drawings(kind, *assembly(kind))

"""Task 0679 prototype: the USD route – the machine file's joints written as **UsdPhysics** joints in a layer of their
own over Blender's ``model.usdc``, then read back by a reader that knows only UsdPhysics (not the machine file).

  PYTHONPATH=<pylib with pxr> python3 usd_physics.py write <out dir>   → <out dir>/model_physics.usda
  PYTHONPATH=<pylib with pxr> python3 usd_physics.py check <out dir>   → compares with Blender's places (export.json)

``model_physics.usda`` sublayers ``model.usdc`` and adds only "over"s: PhysicsArticulationRootAPI + a kinematic
PhysicsRigidBodyAPI on the model root, a PhysicsRigidBodyAPI on every joint's motion prim (UsdPhysics allows nested
bodies: "a separate rigid body subtree which moves independently of the parent rigid body"), and one
PhysicsPrismaticJoint / PhysicsRevoluteJoint per joint (body0 = the carrier body, body1 = the motion prim, the joint
frame = the app's frame node, axis Z, limits, a position drive). What UsdPhysics has no place for – the functions, the
PLC map, couplings beyond PhysX's own mimic schema – stays in the machine file.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

import numpy as np


def _usd_name(n):
    return re.sub(r"[^A-Za-z0-9_]", "_", n)


def _find(stage, name):
    want = _usd_name(name)
    return next((p for p in stage.Traverse() if p.GetName() == want), None)


def write(folder):
    from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics
    doc = json.load(open(os.path.join(folder, "machine.json")))
    path = os.path.join(folder, "model_physics.usda")
    stage = Usd.Stage.CreateNew(path)
    stage.GetRootLayer().subLayerPaths.append("model.usdc")
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.0)
    cache = UsdGeom.XformCache()
    motions = {j["id"]: _find(stage, j["motion_node"]) for j in doc["joints"]}
    root = motions[doc["joints"][0]["id"]].GetParent()
    while root.GetParent() and root.GetParent().GetPath() != Sdf.Path("/root") and str(root.GetParent().GetPath()) != "/":
        root = root.GetParent()
    UsdPhysics.ArticulationRootAPI.Apply(root)
    rb = UsdPhysics.RigidBodyAPI.Apply(root)
    rb.CreateKinematicEnabledAttr(True)            # the machine's base stands still
    phys = UsdGeom.Scope.Define(stage, root.GetPath().AppendChild("Physics_joints"))
    for j in doc["joints"]:
        body1 = motions[j["id"]]
        UsdPhysics.RigidBodyAPI.Apply(body1)
        body0 = motions[j["rides_on"]] if j.get("rides_on") else root
        frame = _find(stage, j["frame_node"])
        f_w = cache.GetLocalToWorldTransform(frame)
        b0_w = cache.GetLocalToWorldTransform(body0)
        rel = f_w * b0_w.GetInverse()                     # USD matrices are row-vector: frame in body0 = F · B0⁻¹
        rel = Gf.Matrix4d(rel).RemoveScaleShear()
        t = rel.ExtractTranslation()
        q = rel.ExtractRotationQuat()
        jp = phys.GetPath().AppendChild(_usd_name(j["id"]))
        if j["kind"] == "slide":
            jt = UsdPhysics.PrismaticJoint.Define(stage, jp)
            drive = UsdPhysics.DriveAPI.Apply(jt.GetPrim(), "linear")
            lim = j.get("limits")
            conv = 1.0
        else:
            jt = UsdPhysics.RevoluteJoint.Define(stage, jp)
            drive = UsdPhysics.DriveAPI.Apply(jt.GetPrim(), "angular")
            lim = j.get("limits")
            conv = 180.0 / math.pi                       # UsdPhysics: revolute limits and targets in degrees
        jt.CreateAxisAttr("Z")
        jt.CreateBody0Rel().SetTargets([body0.GetPath()])
        jt.CreateBody1Rel().SetTargets([body1.GetPath()])
        jt.CreateLocalPos0Attr(Gf.Vec3f(t))
        jt.CreateLocalRot0Attr(Gf.Quatf(q))
        jt.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))       # the motion prim IS the joint frame at home
        jt.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
        if lim:
            jt.CreateLowerLimitAttr(lim[0] * conv)
            jt.CreateUpperLimitAttr(lim[1] * conv)
        drive.CreateTypeAttr("force")
        drive.CreateTargetPositionAttr(float(j.get("home", 0.0)) * conv)
        drive.CreateStiffnessAttr(1e6)
        drive.CreateDampingAttr(1e4)
        jt.GetPrim().SetCustomDataByKey("fresing:joint", j["id"])
    stage.GetRootLayer().Save()
    return path


def check(folder):
    """A UsdPhysics-only reader: finds the joints, sets each body1 from body0 · joint frame · move(v), compares."""
    from pxr import Usd, UsdGeom, UsdPhysics
    stage = Usd.Stage.Open(os.path.join(folder, "model_physics.usda"))
    cache = UsdGeom.XformCache()
    joints = {}
    for p in stage.Traverse():
        if p.IsA(UsdPhysics.Joint):
            j = UsdPhysics.Joint(p)
            kind = "turn" if p.IsA(UsdPhysics.RevoluteJoint) else "slide"
            joints[p.GetCustomDataByKey("fresing:joint")] = {
                "kind": kind, "b0": stage.GetPrimAtPath(j.GetBody0Rel().GetTargets()[0]),
                "b1": stage.GetPrimAtPath(j.GetBody1Rel().GetTargets()[0]),
                "pos": np.array(j.GetLocalPos0Attr().Get(), float), "rot": j.GetLocalRot0Attr().Get()}
    M = lambda m: np.array(m, float).T            # USD row-vector matrix → column-vector numpy  # noqa: E731
    home = {}
    for p in stage.Traverse():
        if p.IsA(UsdGeom.Xformable):
            home[p.GetPath()] = M(cache.GetLocalToWorldTransform(p))
    ref = json.load(open(os.path.join(folder, "export.json")))["check"]
    worst = 0.0
    for c in ref:
        world = {}

        def body_world(name):
            if name in world:
                return world[name]
            j = joints[name]
            carrier = next((k for k, x in joints.items() if x["b1"].GetPath() == j["b0"].GetPath()), None)
            b0 = body_world(carrier) if carrier else home[j["b0"].GetPath()]
            q = j["rot"]
            r = q.GetReal(); im = q.GetImaginary()
            x, y, z, w = im[0], im[1], im[2], r
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            F = np.eye(4); F[:3, :3] = R; F[:3, 3] = j["pos"]
            v = c["joints"][name]
            D = np.eye(4)
            if j["kind"] == "slide":
                D[2, 3] = v
            else:
                D[:2, :2] = [[math.cos(v), -math.sin(v)], [math.sin(v), math.cos(v)]]
            world[name] = b0 @ F @ D
            return world[name]

        for jn, node in c["nodes"].items():
            part = _find(stage, node).GetPath()
            # the part's own body: the nearest joint body above it
            p = stage.GetPrimAtPath(part)
            owner = None
            while p and not owner:
                owner = next((k for k, x in joints.items() if x["b1"].GetPath() == p.GetPath()), None)
                p = p.GetParent()
            Wb = body_world(owner)
            Wp = Wb @ np.linalg.inv(home[joints[owner]["b1"].GetPath()]) @ home[part]
            worst = max(worst, float(np.linalg.norm(Wp[:3, 3] - np.array(c["places"][jn]))))
    return {"joints found": len(joints), "kinds": {k: v["kind"] for k, v in joints.items()}, "checks": len(ref),
            "worst place error m": worst}


if __name__ == "__main__":
    if sys.argv[1] == "write":
        print(write(sys.argv[2]))
    else:
        print(json.dumps(check(sys.argv[2]), indent=1))

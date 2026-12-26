"""stub"""
import bpy


def _m(name, c):
    m = bpy.data.materials.new(name)
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)
    return m


def gear(k, normal):
    return _m("FR close test", (0.1, 1, 0.1))


def prop(name):
    return _m("FR close test", (0.1, 0.1, 1))


def wear(me, m, rows):
    pass

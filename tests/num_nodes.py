"""``surroundings._NB`` on NumPy arrays: the sea's shader nodes worked out as numbers, so a test compares them with the
formula in ``core/`` at thousands of places in milliseconds (tasks 0403, 0838b). Float64, where Blender has float32."""
from __future__ import annotations

import numpy as np

from fresing_render.core import vessel_work as W


class _Sock:
    default_value = None


class _Inputs(dict):
    def __missing__(self, k):
        self[k] = _Sock()
        return self[k]


class _Node:
    def __init__(self, outputs=None):
        self.outputs = outputs or {}
        self.inputs = _Inputs()


class _Picture(_Node):
    """An Image Texture (Closest, Extend) of ``image`` = an array (H, W, 4), row 0 at the bottom."""
    image = None

    @property
    def outputs(self):
        u, v = (np.asarray(a, float) for a in self.inputs["Vector"].default_value[:2])
        h, w = self.image.shape[:2]
        i, j = (np.clip(np.floor(a * n).astype(int), 0, n - 1) for a, n in ((u, w), (v, h)))
        p = self.image[j, i].astype(float)
        return {"Color": (p[..., 0], p[..., 1], p[..., 2]), "Alpha": p[..., 3]}

    @outputs.setter
    def outputs(self, _v):
        pass


class _Mix(_Node):
    @property
    def outputs(self):
        f, a, b = (self.inputs[i].default_value for i in (0, 4, 5))
        f = np.clip(f, 0.0, 1.0)
        return {1: tuple(np.asarray(p) + (np.asarray(q) - np.asarray(p)) * f for p, q in zip(a, b))}

    @outputs.setter
    def outputs(self, _v):
        pass


class Num:
    """The calls the wake's and the jets' nodes make. ``channels``: name -> value – a plain name is one of Vessel at
    work's (``fr_vw_``), a full one (``fr_wk_way``) counts as it is; one that is missing reads 0, as in Blender."""

    def __init__(self, channels: dict):
        self.ch = {(k if k.startswith("fr_") else W.PREFIX + k): v for k, v in channels.items()}

    def new(self, kind, **props):
        if kind == "ShaderNodeTexImage":
            assert props == {"interpolation": "Closest", "extension": "EXTEND"}
            return _Picture()
        if kind == "ShaderNodeMix":
            assert props == {"data_type": "VECTOR"}
            return _Mix()
        if kind == "ShaderNodeTexNoise":                        # (its middle value: the look's textures, not a formula)
            return _Node({"Fac": np.asarray(0.5)})
        assert kind == "ShaderNodeAttribute" and props["attribute_type"] == "VIEW_LAYER", kind
        v = self.ch.get(props["attribute_name"], 0.0)
        if np.ndim(v):                                          # four numbers in one: Vector and Alpha (task 0838c)
            return _Node({"Vector": tuple(np.asarray(k, float) for k in v[:3]), "Alpha": np.asarray(v[3], float)})
        return _Node({"Fac": np.asarray(v, float)})

    def put(self, sock, v):
        sock.default_value = v

    def math(self, op, a, b=None, c=None):
        a = np.asarray(a, float)
        b = None if b is None else np.asarray(b, float)
        c = None if c is None else np.asarray(c, float)
        with np.errstate(all="ignore"):
            if op == "ADD":
                return a + b
            if op == "SUBTRACT":
                return a - b
            if op == "MULTIPLY":
                return a * b
            if op == "DIVIDE":
                return np.where(b != 0.0, a / np.where(b != 0.0, b, 1.0), 0.0)
            if op == "MULTIPLY_ADD":
                return a * b + c
            if op == "MAXIMUM":
                return np.maximum(a, b)
            if op == "MINIMUM":
                return np.minimum(a, b)
            if op == "ABSOLUTE":
                return np.abs(a)
            if op == "SQRT":
                return np.where(a > 0.0, np.sqrt(np.maximum(a, 0.0)), 0.0)
            if op == "COSINE":
                return np.cos(a)
            if op == "SINE":
                return np.sin(a)
            if op == "EXPONENT":
                return np.exp(a)
            if op == "GREATER_THAN":
                return (a > b).astype(float)
            if op == "SIGN":
                return np.sign(a)
            if op == "LESS_THAN":
                return (a < b).astype(float)
            if op == "POWER":
                return np.power(a, b)
            if op == "TANGENT":
                return np.tan(a)
            if op == "FLOOR":
                return np.floor(a)
            if op == "INVERSE_SQRT":
                return 1.0 / np.sqrt(a)
        raise AssertionError(op)

    def comb(self, x, y, z):
        return tuple(np.asarray(v, float) for v in (x, y, z))

    def sep(self, v):
        return {"X": v[0], "Y": v[1], "Z": v[2]}

    def vec(self, op, a, b=None, c=None, scale=None):
        x, y, z = np.broadcast_arrays(*a)
        n = np.sqrt(x * x + y * y + z * z)
        if op in ("ADD", "SUBTRACT", "MULTIPLY", "DOT_PRODUCT"):
            p = [np.asarray(v, float) for v in b]
            if op == "DOT_PRODUCT":
                return x * p[0] + y * p[1] + z * p[2]
            return tuple({"ADD": u + v, "SUBTRACT": u - v, "MULTIPLY": u * v}[op] for u, v in zip((x, y, z), p))
        if op == "LENGTH":
            return n
        if op == "SCALE":
            return tuple(v * np.asarray(scale, float) for v in (x, y, z))
        if op == "NORMALIZE":
            safe = np.where(n > 0.0, n, 1.0)
            return tuple(np.where(n > 0.0, v / safe, 0.0) for v in (x, y, z))
        raise AssertionError(op)

    def ramp(self, x, a, b, lo=0.0, hi=1.0, smooth=False):
        x, a, b = (np.asarray(v, float) for v in (x, a, b))
        with np.errstate(all="ignore"):
            f = np.where(b != a, (x - a) / np.where(b != a, b - a, 1.0), 0.0)
        f = np.clip(f, 0.0, 1.0)
        if smooth:
            f = f * f * (3.0 - 2.0 * f)
        return np.asarray(lo, float) + f * (np.asarray(hi, float) - np.asarray(lo, float))

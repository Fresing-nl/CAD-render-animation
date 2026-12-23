"""A STEP file made smaller without changing its model (task 0807c, 0848) – plain text work, no OpenCascade. The one
writer of the made cranes and gear (``common.write_step``).

OpenCascade writes every point, direction, axis and curve again for each edge that uses it, with up to 15 digits. Here
equal ones are kept once (any STEP reader allows sharing geometry), coordinates are rounded far below any tolerance,
and the entities are numbered again. Faces, edges, solids, names and colours stay one for one. A placement that puts a
component into its assembly is never shared: some readers tell two components apart by it.
"""

from __future__ import annotations

import re

POINT_DIGITS = 7            # mm: OpenCascade's own closeness; the volumes stay the same to 1e-10 (0807d)
OTHER_DIGITS = 12           # directions, knots, radii: 1e-7 mm at the end of a line 100 m long
SHARED = frozenset((
    "CARTESIAN_POINT", "DIRECTION", "VECTOR", "AXIS2_PLACEMENT_3D", "AXIS1_PLACEMENT", "LINE", "CIRCLE", "ELLIPSE", "PLANE",
    "CYLINDRICAL_SURFACE", "CONICAL_SURFACE", "TOROIDAL_SURFACE", "SPHERICAL_SURFACE", "B_SPLINE_CURVE_WITH_KNOTS",
    "SURFACE_OF_REVOLUTION", "SURFACE_OF_LINEAR_EXTRUSION"))

PLACES = "AXIS2_PLACEMENT_3D"
GEOMETRY = SHARED | {"BOUNDED_CURVE", "BOUNDED_SURFACE", "B_SPLINE_CURVE", "B_SPLINE_SURFACE", "B_SPLINE_SURFACE_WITH_KNOTS",
                     "OFFSET_CURVE_3D", "OFFSET_SURFACE", "TRIMMED_CURVE", "HYPERBOLA", "PARABOLA"}

_ENTITY = re.compile(r"#(\d+)\s*=\s*((?:'(?:[^']|'')*'|[^';])*);")
_WORD = re.compile(r"\(?\s*([A-Z_0-9]+)")
_REF = re.compile(r"#(\d+)")
_NUMBER = re.compile(r"-?\d+\.\d*(?:E[+-]?\d+)?")
_TEXT = re.compile(r"('(?:[^']|'')*')")


def _number(digits: int):
    def short(m) -> str:
        v = round(float(m.group()), digits)
        if v == 0.0:
            return "0."
        s = repr(v)
        if "e" in s:
            a, b = s.split("e")
            return f"{a if '.' in a else a + '.'}E{int(b)}"
        return s[:-1] if s.endswith(".0") else s
    return short


def _outside_text(body: str, change) -> str:
    """``change`` on every piece of an entity that is not a quoted text (a part's name may hold numbers and #)."""
    if "'" not in body:
        return change(body)
    parts = _TEXT.split(body)
    return "".join(p if k % 2 else change(p) for k, p in enumerate(parts))


def smaller(text: str) -> str:
    """The same STEP file, shorter. A text it does not know how to read comes back as it was."""
    a, b = text.find("DATA;"), text.rfind("ENDSEC;")
    if a < 0 or b < a:
        return text
    a += len("DATA;")
    data = text[a:b]
    order, body, kind = [], {}, {}
    for m in _ENTITY.finditer(data):
        i = int(m.group(1))
        e = _outside_text(m.group(2), lambda p: re.sub(r"\s+", "", p))
        w = _WORD.match(e)
        order.append(i)
        kind[i] = w.group(1) if w and not e.startswith("(") else ""
        body[i] = e
    if len(order) != len(body) or _ENTITY.sub("", data).strip():
        return text                                       # something between the entities, or a number used twice
    # a component's or an assembly's own placement (named by a transformation, a shape's list …) stays its own
    alone = {int(r) for i in order if kind[i] not in GEOMETRY for r in _REF.findall(_TEXT.sub("", body[i]))
             if kind.get(int(r)) == PLACES}
    points, others = _number(POINT_DIGITS), _number(OTHER_DIGITS)
    for i in order:
        k = kind[i]
        if k in SHARED:
            f = points if k == "CARTESIAN_POINT" else others
            body[i] = _outside_text(body[i], lambda p: _NUMBER.sub(f, p))
    same: dict = {}
    while True:                                           # points first, then what stands on them, until nothing joins
        seen, found = {}, 0
        for i in order:
            if kind[i] in SHARED and i not in same and i not in alone:
                j = seen.setdefault(body[i], i)
                if j != i:
                    same[i] = j
                    found += 1
        if not found:
            break
        ref = lambda m: "#" + str(same.get(int(m.group(1)), int(m.group(1))))                          # noqa: E731
        for i in order:
            if i not in same:
                body[i] = _outside_text(body[i], lambda p: _REF.sub(ref, p))
    keep = [i for i in order if i not in same]
    new = {i: k + 1 for k, i in enumerate(keep)}
    ref = lambda m: f"#{new[int(m.group(1))]}"                                                          # noqa: E731
    lines = [f"#{new[i]}={_outside_text(body[i], lambda p: _REF.sub(ref, p))};" for i in keep]
    return text[:a] + "\n" + "\n".join(lines) + "\n" + text[b:]


def shrink(path: str) -> None:
    with open(path, encoding="latin-1", newline="") as fh:
        text = fh.read()
    small = smaller(text)
    if len(small) < len(text):
        with open(path, "w", encoding="latin-1", newline="") as fh:
            fh.write(small)

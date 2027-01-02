"""Optional index of self-contained solids in Open CASCADE STEP exports (1055a).

The writer puts the solid, its faces and the local unit context in a contiguous
run of records. A revision can renumber the entire tail of a file. Compare the
text AND every reference relative to the start of the run. Never infer identity
from a product name, number of faces or bounds.

Keep the new assembly, occurrences, colours and transformations in the STEP
reader. For verified hits only, point the solid at a small shell already in
the file. These stand-ins must NEVER be meshed or cached. Any disagreement
between the index, the transferred products and the stored arrays triggers
a normal read of the original file.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

import numpy as np

INDEX = "solids-v1.json"
MIN_BYTES = 1_000_000
_REP = re.compile(rb"ADVANCED_BREP_SHAPE_REPRESENTATION\('',\s*\(#11,\s*#(\d+)\)\s*,\s*#(\d+)\s*\);\n")
_ID = re.compile(rb"#([0-9]+)")
_WRAP = re.compile(rb"\n *")


class Mismatch(Exception):
    """Use the original file."""


def _product(data, edge, first):
    # Check the whole association from product to representation, in both files.
    start = data.rfind(b"\n#%d = SHAPE_DEFINITION_REPRESENTATION" % (first - 8), max(0, edge - 2048), edge)
    if start < 0:
        raise Mismatch
    text = _WRAP.sub(b"", data[start:edge])
    ids = list(map(int, _ID.findall(text)))
    if ids != [first - i for i in (8, 7, 1, 7, 6, 6, 5, 2, 5, 4, 4, 3, 3)] + [2, first - 2, 2, first - 1]:
        raise Mismatch
    name = re.search(rb" = PRODUCT\('([^'\\#;]+)','\1','',", text)
    if not name:
        raise Mismatch
    return name[1].decode("ascii"), data.index(b" = PRODUCT(", start, edge) + len(b" = PRODUCT(")


def _digest(block, first, end):
    # The writer wraps lists at column 72. Its geometry records contain
    # no user strings. Never discard whitespace *inside* numbers or names.
    if len(block) > 16_000_000:
        raise Mismatch
    ids = np.asarray(_ID.findall(block), dtype=np.int64)
    if ids.min() < first or ids.max() >= end or block.count(b";") != end - first:
        raise Mismatch
    text = _ID.sub(b"#", block)
    digest = hashlib.sha256(_WRAP.sub(b"", text))
    digest.update((ids - first).tobytes())
    return digest.hexdigest()


def inspect(data):
    if b"Open CASCADE STEP processor" not in data[:1024] or b"/*" in data or b"\r" in data:
        raise Mismatch
    if b"#11 = AXIS2_PLACEMENT_3D('',#12,#13,#14);\n#12 = CARTESIAN_POINT('',(0.,0.,0.));\n" \
            b"#13 = DIRECTION('',(0.,0.,1.));\n#14 = DIRECTION('',(1.,0.,-0.));" not in data:
        raise Mismatch
    spans, outside, keys = [], [], {}
    last = 0
    for m in _REP.finditer(data):
        first, context = map(int, m.groups())
        start = m.end()
        if start < last or context <= first or (spans and spans[-1][3] > first):
            raise Mismatch
        stop = data.index(b"\n#%d = ( GEOMETRIC_REPRESENTATION_CONTEXT(3)" % context, start) + 1
        finish = data.index(b";\n", data.index(b"\n#%d = UNCERTAINTY_MEASURE_WITH_UNIT" % (context + 4),
                                                stop, stop + 1024)) + 2
        if not data.startswith((b"#%d = MANIFOLD_SOLID_BREP('',#%d);" % (first, first + 1),
                                b"#%d = BREP_WITH_VOIDS(" % first), start):
            raise Mismatch
        name, product = _product(data, m.start(), first)
        if name in keys:
            raise Mismatch
        # The context's literal 'Context #1' is not a reference.
        block = data[start:stop] + data[stop:finish].replace(b"'Context #1'", b"'Context one'")
        keys[name] = _digest(block, first, context + 5)
        spans.append((start, stop, first, context, name, product))
        outside.append(data[last:start])
        last = stop
    if len(spans) < 2 or data.count(b"ADVANCED_BREP_SHAPE_REPRESENTATION") != len(spans):
        raise Mismatch
    outside.append(data[last:])
    # No face style, datum, shared edge or other reference into a removed shell.
    if sum(map(len, outside)) > 64_000_000:
        raise Mismatch
    refs = np.asarray(_ID.findall(b"".join(outside)), dtype=np.int64)
    begins = np.array([s[2] for s in spans])
    ends = np.array([s[3] for s in spans])
    where = np.searchsorted(begins, refs, side="right") - 1
    if np.any((where >= 0) & (refs > begins[where]) & (refs < ends[where])):
        raise Mismatch
    return keys, spans


def prepare(path, folder, reuse, quality, version):
    """Return optional index, hits by name and the path to read."""
    if not os.path.isfile(path) or not MIN_BYTES <= os.path.getsize(path) <= 512_000_000:
        return {}, {}, path
    try:
        with open(path, "rb") as stream:
            if b"Open CASCADE STEP processor" not in stream.read(1024):
                return {}, {}, path
            stream.seek(0)
            data = stream.read().replace(b"\r\n", b"\n")
        keys, spans = inspect(data)
    except (Mismatch, ValueError, OSError, OverflowError, MemoryError):
        return {}, {}, path
    if not reuse:
        return keys, {}, path
    try:
        old = json.loads((Path(reuse) / INDEX).read_bytes())
        tree = json.loads((Path(reuse) / "tree.json").read_bytes())
        if tree["version"] != version or tree["quality"] != quality or tree.get("leave"):
            return keys, {}, path
        stored = {m["name"]: m["key"] for m in tree["meshes"] if m.get("key") and not m.get("palette")}
        donor = min((s for s in spans if data.startswith(b"#%d = MANIFOLD_SOLID_BREP" % s[2], s[0])),
                    key=lambda s: s[1] - s[0])
        hits = {}
        last = 0
        chunks = []
        if b"FR_STORED_" in data:
            return keys, {}, path
        for start, stop, first, context, name, product in spans:
            if name == donor[4] or name not in stored or old.get(name) != [keys[name], stored[name]]:
                continue
            # A label on the temporary PRODUCT lets the tree walk verify
            # that every stand-in really reached its intended part.
            marker = "FR_STORED_%d" % first
            hits[marker] = (name, stored[name])
            after = data.index(b";", product, start)
            chunks.extend((data[last:product], b"'%s','%s','',(#%d))" %
                           (marker.encode(), marker.encode(), first - 3), data[after:start],
                           b"#%d = MANIFOLD_SOLID_BREP('',#%d);\n" % (first, donor[2] + 1)))
            last = stop
        if len(hits) >= len(keys) / 2:
            with tempfile.NamedTemporaryFile(dir=folder, suffix=".step", delete=False) as stream:
                slim = stream.name
                stream.writelines(chunks)
                stream.write(data[last:])
            return keys, hits, str(slim)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, MemoryError):
        pass
    return keys, {}, path


def save(folder, keys, meshes):
    if keys and len(keys) == len(meshes) and keys.keys() == {m["name"] for m in meshes}:
        index = {m["name"]: [keys[m["name"]], m["key"]] for m in meshes
                 if m.get("key") and not m.get("palette") and not m.get("bodies")}
        try:
            (Path(folder) / INDEX).write_text(json.dumps(index), encoding="utf-8")
        except OSError:
            pass

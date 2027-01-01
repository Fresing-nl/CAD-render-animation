"""Unused maker resources (1006i).

Only the constructor can claim a new ID. Never infer ownership from a name, a copied
custom property or a zero user count. Keep no Blender references across undo. An
unknown resource (including one read from a file) is deliberately left alone.
"""

from __future__ import annotations

import hashlib
from collections import OrderedDict, deque

import bpy
import numpy as np

# Keep fingerprints through undo/redo, bounded even in a long editing session.
_MADE = OrderedDict()


def _value(value):
    if isinstance(value, bpy.types.ID):
        return value.session_uid
    if isinstance(value, (str, int, float, bool, type(None))):
        return value
    return tuple(value)


def _settings(item):
    """Editable numbers, choices and references, including settings specific to each node type."""
    for p in item.bl_rna.properties:
        key = p.identifier
        if p.is_readonly or p.type == "COLLECTION" or key in {"select", "use_nodes"}:
            continue
        value = getattr(item, key)
        if p.type != "POINTER" or isinstance(value, bpy.types.ID):
            yield key, _value(value)


def _tree(nt):
    yield nt.animation_data is not None
    for node in nt.nodes:
        yield node.bl_idname, tuple(_settings(node)), tuple(node.items())
        for socket in (*node.inputs, *node.outputs):
            yield socket.identifier, _value(getattr(socket, "default_value", None))
        if hasattr(node, "color_ramp"):
            ramp = node.color_ramp
            yield tuple(_settings(ramp)), [(e.position, tuple(e.color)) for e in ramp.elements]
    for link in nt.links:
        yield link.from_node.name, link.from_socket.identifier, link.to_node.name, link.to_socket.identifier, link.is_muted
    for item in nt.interface.items_tree:
        yield item.identifier, tuple(_settings(item))


def _signature(block):
    props = dict(block.items())
    original = {}
    if isinstance(block, bpy.types.Object):
        from . import lock
        original = lock.before_client_lock(block)
        if original:
            del props[lock.MARK]
    state = [block.name, tuple(props.items())]
    if isinstance(block, bpy.types.Image):
        state.extend((block.filepath, block.source, block.colorspace_settings.name, block.alpha_mode,
                      block.packed_file is not None, block.is_dirty))
        if block.source == "GENERATED":
            pixels = np.empty(len(block.pixels), np.float32)
            block.pixels.foreach_get(pixels)
            state.append(hashlib.sha256(pixels).digest())
    elif isinstance(block, bpy.types.Collection):
        state.extend((block.hide_render, block.hide_viewport, block.hide_select, tuple(block.instance_offset)))
    else:
        state.extend((key, original.get(key, value)) for key, value in _settings(block))
        if isinstance(block, bpy.types.NodeTree):
            state.extend(_tree(block))
        elif getattr(block, "node_tree", None) is not None:
            state.extend(_tree(block.node_tree))
    return hashlib.sha256(repr(state).encode()).digest()


def made(block, family):
    """At the end of construction, never on a cache hit."""
    key = block.session_uid, family
    states = _MADE.setdefault(key, deque(maxlen=32))
    sig = _signature(block)
    if sig not in states:
        states.append(sig)
    _MADE.move_to_end(key)
    if len(_MADE) > 4096:
        _MADE.popitem(last=False)
    return block


def unchanged(block, family):
    if block is None or block.library or block.use_fake_user or block.asset_data or getattr(block, "animation_data", None):
        return False
    saved = _MADE.get((block.session_uid, family))
    try:
        return saved is not None and _signature(block) in saved
    except (AttributeError, TypeError, ValueError, RuntimeError, ReferenceError):
        # A custom node, missing plug-in or unreadable image: keep it.
        return False


def rewritten(block, family):
    """The maker wrote fresh data into its own resource."""
    if (block.session_uid, family) in _MADE:
        made(block, family)


def release(family):
    """Parents first so a reference from anything kept also keeps its dependencies."""
    for kind in ("materials", "node_groups", "images"):
        ids = getattr(bpy.data, kind)
        while True:
            gone = [x for x in ids if not x.users and unchanged(x, family)]
            if not gone:
                break
            bpy.data.batch_remove(gone)
            if kind != "node_groups":
                break

"""Triangles drawn over the parts in one colour, pulled a hair towards the camera (task 0477a).

The joint display (``joint_show``) tints the parts a joint moves by drawing their own triangles again over the view.
Drawn at the parts' own depth (``LESS_EQUAL``) the tint and the part fight over every pixel – patches and stripes,
worst where the batch is merged in the joint's frame and rounded differently from Blender's own drawing (the owner's
screenshot of 4 Dec 2026). The cure (study 0476): move the tint's depth a little towards the camera, so it always wins
against the part it lies on and still loses against a part in front of it.

**The bias** is applied in the fragment shader to the window depth (0 … 1) as ``SLOPE`` x the depth's change across
the pixel (``fwidth``: a face seen at a low angle needs more, as a polygon offset does) + ``UNITS`` x the smallest step
of a 24-bit depth buffer. ``BIAS_NOTE`` says how they were chosen (measured in task 0477a's report). Drawing writes
no depth; the caller sets blend, depth test and depth mask.

0476's build (``part_show``) reuses ``draw`` – keep it small and general.
"""

from __future__ import annotations

SLOPE = 1.0                 # x the depth's change across one pixel (fwidth)
UNITS = 2.0                 # x the smallest step of a 24-bit depth buffer (2^-24)
BIAS_NOTE = ("slope 1 + 2 depth steps (task 0477a, test crane at 2560 px: the boom's visible pixels 99.97-100 % tinted "
             "from 1 m to 15 m, 99.1 % at 77 m (edge pixels); old drawing 70-90 %. A constant of 64 steps showed the "
             "boom's tint through the trolley at 77 m; with 2 nothing more shows through than with the old drawing)")

_LIN = "vec3 lin(vec3 c){return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(vec3(0.04045), c));}\n"
_SH: dict = {}


def shader():
    """The shader (made once): ``pos`` in, uniforms ``mvp``, ``colour`` (screen values, alpha), ``slope``, ``units``."""
    if "flat" in _SH:
        return _SH["flat"]
    import gpu
    info = gpu.types.GPUShaderCreateInfo()
    info.push_constant("MAT4", "mvp")
    info.push_constant("VEC4", "colour")
    info.push_constant("FLOAT", "slope")
    info.push_constant("FLOAT", "units")
    info.vertex_in(0, "VEC3", "pos")
    info.fragment_out(0, "VEC4", "frag")
    info.depth_write("LESS")
    info.vertex_source("void main(){gl_Position = mvp * vec4(pos, 1.0);}")
    info.fragment_source(
        _LIN + "void main(){"
        "gl_FragDepth = max(0.0, gl_FragCoord.z - slope * fwidth(gl_FragCoord.z) - units * 5.9604645e-8);"
        "frag = vec4(lin(colour.rgb), colour.a);}")
    _SH["flat"] = gpu.shader.create_from_info(info)
    return _SH["flat"]


def draw(batch, matrix, rgba, slope: float | None = None, units: float | None = None) -> None:
    """Draw ``batch`` (made with ``batch(points)``) with the object matrix ``matrix`` (None: as it is) in ``rgba``
    (r, g, b screen values 0 … 1, alpha)."""
    import gpu
    sh = shader()
    mvp = gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix()
    if matrix is not None:
        mvp = mvp @ matrix
    sh.bind()
    sh.uniform_float("mvp", mvp)
    sh.uniform_float("colour", tuple(rgba))
    sh.uniform_float("slope", SLOPE if slope is None else slope)
    sh.uniform_float("units", UNITS if units is None else units)
    batch.draw(sh)


def batch(points):
    """A TRIS batch of ``points`` ((n, 3), n a multiple of 3) for ``draw``."""
    from gpu_extras.batch import batch_for_shader
    return batch_for_shader(shader(), "TRIS", {"pos": points})


def batch_indexed(points, indices):
    """A TRIS batch of shared ``points`` and triangle ``indices`` ((m, 3)) for ``draw``."""
    from gpu_extras.batch import batch_for_shader
    return batch_for_shader(shader(), "TRIS", {"pos": points}, indices=indices)

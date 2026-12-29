# 0997e – Queue and exports · second AI · 29 Dec 2026

**First measurements.** At 2,000 parts the compressed 3D page took
0.474 s and model STL 0.273 s. Five-run medians on Linux AMD EPYC 9V74,
four CPU quota, 16 GiB, bpy 5.2.3 LTS, 84f01585c.

Repeat with the hierarchy in `tests/test_panel_cache.py::_model`, 100 parts
per assembly, a shared cube spread on a grid, one camera. Use
`web3d.export` with LIVE light, 1024, page and compression enabled,
and `fresing.export_mesh` with MODEL, STL, MM. Each STL had the expected
24,000 triangles, each GLB passed `core.web3d.problems` and wrote an HTML page.

Queue, PDF, scaling and profiles in progress.

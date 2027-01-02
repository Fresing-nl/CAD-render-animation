# 1054f – Pictures and films render quicker

## Design

The builder owns the PNG background step in render.py, the timing check, tests, measurements and report.
An independent tester checks pairs of pictures and looks for stale results after a change of scene, camera, mesh or window, including undo and Client view. Scratch tests only.

## First result

A queue test moves the camera and then changes the mesh. Cycles reported a mesh copy on all three frames. Applying the background outside the scene removes the middle copy. A real geometry edit still reaches Cycles.

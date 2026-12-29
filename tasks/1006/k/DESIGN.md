# 1006k · Fixed parts during a film

**Interim decision — keep the shipping path unchanged.** The 0997e queue
trial replaced 25,000 placements with 250 objects before launch. A real job
must still load the full project, Build it and pay to make the blocks.
0997f also saw different RGB hashes. Either cost or a wrong picture can
rule this out.

## Boundary under test

Use only the background worker's disposable copy after
`blender/queue.py::_setup_animation` and before `_render_frame`.
Never write it back. Treat all existing tour objects as protected. For
the experiment inject a known fixed assembly after setup, in both arms.
Measure the cost of replacing these objects, including the first graph
update. This tests what is possible with a known safe list. It cannot
establish which parts of an arbitrary import are safe.

The experiment lives on `prep/1006k-one-piece`, based on 368b3aeb7.
No saved fields or changes to the project format. Measurements and
the rejection rules will follow here.

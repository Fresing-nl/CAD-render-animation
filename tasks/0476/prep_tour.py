"""Study 0476: build a few test-tour projects (invented models) to show parts on.

    BLENDER_USER_RESOURCES=~/fr_user blender -b --factory-startup --python tasks/0476/prep_tour.py -- <folder> crane,mill,...
"""
import importlib
import sys

import addon_utils

argv = sys.argv[sys.argv.index("--") + 1:]
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
tour = importlib.import_module(mod.__name__ + ".blender.tour")
res = tour.build_all(argv[0], only=tuple(argv[1].split(",")))
print("PREP", res, flush=True)

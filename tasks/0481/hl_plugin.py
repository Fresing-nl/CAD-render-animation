"""pytest plugin (task 0481): runs the app's own lesson-highlight tests with the 0481 look switched on.

    PYTHONPATH=tasks/0481 ~/venv/bin/python -m pytest -p hl_plugin tests/test_highlight.py -q

``fresing_render.register`` is wrapped: after it, ``look481.install()`` and ``look481.set(look="new")``; before
``unregister``, ``look481.uninstall()``.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("FRESING_NO_USAGE", "1")

import bpy  # noqa: E402,F401
import fresing_render  # noqa: E402

_reg, _unreg = fresing_render.register, fresing_render.unregister


def register():
    _reg()
    import look481
    look481.install()
    look481.set(look=os.environ.get("P481_LOOK", "new"))


def unregister():
    import look481
    try:
        look481.uninstall()
    finally:
        _unreg()


fresing_render.register, fresing_render.unregister = register, unregister

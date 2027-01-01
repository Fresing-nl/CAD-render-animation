"""The kinds of great bridge (task 1035e), one file each, found by itself. A file has

- ``KIND`` = its row (``row.Kind``): name, words, the spans it is built for, how much length it needs with its sides
- ``NUMBERS`` = [``bridge_plan.Number``]: every size that can be typed, with its usual value, its limits and where the rule comes from
- ``depth(p)`` m from the road down to its lowest edge over the ships' way · ``lay(p)`` puts ``p.supports`` / ``p.piers``; a sentence when it cannot · ``build(w)`` draws it
- if it likes: ``span(p, need, wet)`` the usual span · ``deck(p)`` changes what lies across · ``WATER`` = True: it can carry a canal · ``ways`` it finds the ships' way itself

A new kind = a new file here. Files whose name starts with ``_`` and ``row.py`` are no kinds."""

from __future__ import annotations

import importlib
import pkgutil

from .row import Kind  # noqa: F401

_FILES = sorted(m.name for m in pkgutil.iter_modules(__path__) if m.name != "row" and not m.name.startswith("_"))
_MODULES: dict = {}


def module(kind: str):
    if kind not in _MODULES:
        _MODULES[kind] = importlib.import_module(f"{__name__}.{kind}")
    return _MODULES[kind]


class _Kinds(dict):
    """id -> ``Kind``, read when first asked (the files import ``bridge_plan``, which imports this)."""

    def _all(self):
        if len(self) != len(_FILES):
            rows = sorted((module(k).KIND for k in _FILES), key=lambda q: q.order)
            super().update({q.id: q for q in rows})

    def __getitem__(self, k):
        self._all()
        return super().__getitem__(k)

    def __contains__(self, k):
        self._all()
        return super().__contains__(k)

    def __iter__(self):
        if len(self) != len(_FILES):
            self._all()
        return super().__iter__()

    def items(self):
        self._all()
        return super().items()

    def values(self):
        self._all()
        return super().values()


KINDS = _Kinds()

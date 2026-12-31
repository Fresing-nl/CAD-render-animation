"""One module per family of additions. No list of modules to maintain."""
from dataclasses import dataclass
from functools import lru_cache
from importlib import import_module
from pkgutil import iter_modules


@dataclass(frozen=True)
class Rule:
    mount: str
    chance: float
    w: float
    d: float
    h: float = 0
    since: int = 1000
    uses: str = ""
    countries: str = ""
    original: bool = False


@lru_cache(None)
def families():
    out = {}
    for _, name, _ in sorted(iter_modules(__path__), key=lambda entry: (entry.name != "volumes", entry.name)):
        if name.startswith("_"):
            continue
        module = import_module("." + name, __name__)
        for key, rule in module.RULES.items():
            if key in out:
                raise ValueError(f"Two building families define {key}.")
            out[key] = (name, rule, module.place)
    return out

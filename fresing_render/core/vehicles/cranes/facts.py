"""Where the crane stands (task 0883j; in a file of its own since 0915)."""
from __future__ import annotations

from ..modular import Fact

FACTS = {"crane_at": Fact("behind_cab, middle, rear or rails", lambda lay: lay.one("crane_at"), "behind_cab")}

"""A PIN on the Client view (task 0733) – the rules, without Blender.

An optional 4-digit PIN that keeps a visitor in the Client view: Fresing > Unlock… asks for it. **It keeps a visitor in
the Client view; it protects no data** – never call it secure. It is kept in memory for the running app only (nothing
in the project, nothing in the settings folder); the stored value is a salted hash, never the digits.
"""

from __future__ import annotations

import hashlib
import hmac
import os

LENGTH = 4
ROUNDS = 20_000              # PBKDF2 rounds: a 4-digit PIN has 10,000 values; this is a speed bump, not a vault
MAX_TRIES = 5                # wrong tries in a row before the wait
WAIT_S = 30.0                # how long the wait lasts

WRONG = "That is not the PIN."
DIFFERENT = "The two PINs are not the same. Type them again."
NEED_FOUR = f"A PIN is exactly {LENGTH} digits (0-9)."


def valid(pin) -> bool:
    """Exactly four ASCII digits."""
    return isinstance(pin, str) and len(pin) == LENGTH and pin.isascii() and pin.isdigit()


def make(pin: str, salt: bytes | None = None) -> tuple[str, str]:
    """(salt, hash) as hex text of a valid PIN."""
    if not valid(pin):
        raise ValueError(NEED_FOUR)
    salt = os.urandom(16) if salt is None else salt
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode("ascii"), salt, ROUNDS)
    return salt.hex(), digest.hex()


def check(pin, salt: str, digest: str) -> bool:
    if not valid(pin) or not salt or not digest:
        return False
    try:
        now = hashlib.pbkdf2_hmac("sha256", pin.encode("ascii"), bytes.fromhex(salt), ROUNDS)
    except ValueError:
        return False
    return hmac.compare_digest(now.hex(), digest)


def entered(pin1: str, pin2: str) -> str:
    """"" when the two entries make a PIN, else the sentence that says why not."""
    if not valid(pin1) or not valid(pin2):
        return NEED_FOUR
    if pin1 != pin2:
        return DIFFERENT
    return ""


class Tries:
    """Wrong tries in a row; after ``MAX_TRIES`` a wait of ``WAIT_S`` seconds (a clock is handed in: tests)."""

    def __init__(self) -> None:
        self.wrong = 0
        self.until = 0.0

    def left(self, now: float) -> float:
        """Seconds of the wait that are left (0 = ask away)."""
        return max(0.0, self.until - now)

    def failed(self, now: float) -> None:
        self.wrong += 1
        if self.wrong >= MAX_TRIES:
            self.wrong = 0
            self.until = now + WAIT_S

    def passed(self) -> None:
        self.wrong = 0
        self.until = 0.0


def wait_text(seconds: float) -> str:
    n = max(1, int(seconds + 0.999))
    return f"Too many wrong tries. Try again in {n} second{'s' if n != 1 else ''}."

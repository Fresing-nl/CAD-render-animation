"""Prep 0579d: how many typed step times land on another frame in Build (1 + round(s*fps), Python's banker's
rounding – animation.frame_of) than in core.screens' own rule (floor(x + 0.5)). Plain Python."""
import math

n = diff = 0
for fps in (24, 25, 30, 50, 60):
    for c in range(0, 6001):                    # 0.00 … 60.00 s in steps of 0.01 s
        s = c / 100
        n += 1
        diff += (1 + int(round(s * fps))) != (1 + math.floor(s * fps + 0.5))
print(f"{diff} of {n} typed times one frame apart")

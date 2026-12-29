# 0970c – Goods locomotive and container wagon · 29 Dec 2026
Second reviewer · Codex (GPT-6) · assigned GPT-6.3 Astra, Medium per 0970 · main 55b7c1fea, including 0905b at af1cb0731.
**Verdict – follow-up needed.** The same saved locomotive can display another company. Repeating wagons can give invalid numbers.
## Findings so far
1. Save an electric locomotive with standard paint and Own logo when Zulu is the only brand kit. Keep Zulu, add Alpha, load the saved vehicle in an empty Blender project. The choices were identical, but both sides now read Alpha. With no kit in the paint, `blender/vehicle_marks.py:37–51` takes the first kit each time. This happens with the original kit still available.
2. Repeat a 60 ft wagon numbered with 20 A’s three times. `consist.new` accepts it, then `Row.faults()` rejects cars 2 and 3. Their “ 2” and “ 3” exceed the field limit, so all three material inputs match and Save as mine rejects the copies. See `core/vehicles/consist.py:109–112` and `words.py:24–28,89–101`.

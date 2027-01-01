# 0919 – The badge on vehicles comes from the brand folder

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – after 0915 (same files) · **Branch:** the session's
**Started by:** the owner, 26 Dec 2026 · **Area:** `core/vehicles/parts.py` (`fr_badge`, `FR_SWOOSH`, `FR_LETTERS`), a new file in `fresing_render/brand/`, `THIRD-PARTY-NOTICES.md`, `README.md`, tests

The Fresing name and logos are no part of the software licence (`README.md`, `THIRD-PARTY-NOTICES.md`). The mark on the vehicles is that logo, but its outline stands as numbers in the program code, and the notices do not name it.

1. **The outline moves into a file in `fresing_render/brand/`**; the code reads it and holds no part of the mark. Look for any other copy of a Fresing logo in code or data (cranes, signs, plates, workshop boards, trailers, boats) and treat it the same; list what was found.
2. **Without that file** the vehicles carry a plain badge plate, nothing fails: a test.
3. **The notices** name the mark on the vehicles and every place found under 1, in the section "The Fresing name and logo". The words go to the owner before the push to `main` ("WAITING FOR YOU:").
4. The vehicles look exactly as before: pictures of one truck and one van, before and after, to the pixel.

**Done when:** the four points · a test that finds the mark's numbers in no `.py` file · one green `[full run]`, `changes/0919.md`, report, queued.

---

## Report (filled in by the chat that did the task)

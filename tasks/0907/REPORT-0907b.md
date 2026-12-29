# Report 0907b – Machines that look after the track (state 29 Dec 2026: waits for the owner's OK on the pictures)

**Page:** https://claude.ai/artifact/QFSXpXdtzT3kwFGhz8pdoj (its source: `tasks/0907/make_page_b.py`, `tasks/0907_page/b/`; the six films only stand on the page).

- **Made:** tamper, ballast regulator, rail crane, ballast wagon that empties itself, rail grinder, overhead-line car: shapes, choices, moving parts, and each one's move (`core/track_work.py`, `WORK-API.md`). They are not offered in the app yet.
- **Not made:** ballast cleaner, stabiliser, measuring train.
- **Sizes:** `REF-looks.md`; the overhead-line car has no published size.
- **Triangles close by:** tamper 194,000 · regulator 132,000 · crane 157,000 · wagon 87,000 (158,000 with falling stones) · grinder 195,000 · overhead-line car 147,000 (limit 300,000).
- **Tests:** `tests/test_track_work.py` (27). First lane run: two pieces ran past their 15 minutes on a slow runner; `test_train_frame.py`'s recorded time (53 s) was too low and is 165 s now.
- **Open:** the owner's OK, then merge `main`, one `[full run]`, queue.

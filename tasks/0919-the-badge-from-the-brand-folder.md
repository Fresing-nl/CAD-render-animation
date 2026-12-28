# 0919 – The badge on vehicles comes from the brand folder

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** built, waiting for the owner's OK on the notice words · **Branch:** the session's
**Started by:** the owner, 26 Dec 2026 · **Area:** `core/vehicles/parts.py` (`fr_badge`, `FR_SWOOSH`, `FR_LETTERS`), a new file in `fresing_render/brand/`, `THIRD-PARTY-NOTICES.md`, `README.md`, tests

The Fresing name and logos are no part of the software licence (`README.md`, `THIRD-PARTY-NOTICES.md`). The mark on the vehicles is that logo, but its outline stands as numbers in the program code, and the notices do not name it.

1. **The outline moves into a file in `fresing_render/brand/`**; the code reads it and holds no part of the mark. Look for any other copy of a Fresing logo in code or data (cranes, signs, plates, workshop boards, trailers, boats) and treat it the same; list what was found.
2. **Without that file** the vehicles carry a plain badge plate, nothing fails: a test.
3. **The notices** name the mark on the vehicles and every place found under 1, in the section "The Fresing name and logo". The words go to the owner before the push to `main` ("WAITING FOR YOU:").
4. The vehicles look exactly as before: pictures of one truck and one van, before and after, to the pixel.

**Done when:** the four points · a test that finds the mark's numbers in no `.py` file · one green `[full run]`, `changes/0919.md`, report, queued.

---

## Report (filled in by the chat that did the task)

Built 27 Dec by Sonnet · Medium (right size for the work).

- **Outline:** in `fresing_render/brand/fr-mark.json`. Read by the vehicle badges (`parts.mark_loops`), the crane booms, the update window and the icon maker.
- **Other copies found** (all treated the same): the update window drew the mark from its own numbers (`update_window.py`); the icon maker held boxes taken from it (`tools/make_app_icon.py`). Picture files of the logos were already in brand folders (`fresing_render/brand/`, `tools/brand/`, `site/brand/`, `app_template/…/splash.png`). No other drawing of a Fresing logo found on signs, plates, workshop boards, trailers or boats.
- **Without the file:** vehicles keep the tile and rim (a plain badge plate), the update window has no mark (`tests/test_brand_mark.py`).
- **Test:** the mark's coordinate pairs stand in no `.py` file.
- **Looks:** truck `truck_long_round` and van `van_large`, 12 pictures at 960 px (12 samples), before and after: 0 pixels differ (on the chat machine, processor). The badge shapes and the window's mark are bit for bit the same.
- **Notices:** the words are on the branch (`THIRD-PARTY-NOTICES.md`), **waiting for the owner's OK**; not queued.
- **Also changed:** `tools/ci_server_windows.py` passed the scene to `queue.log_tail`, which hid why its film check failed; it passes the queue's folder now.
- **Runs:** two full runs. The first was red: my new test matched its own sample text, the app's copy of the notices was not copied again, and the Windows server film check failed (reason hidden, see above). The second (run 52184570641, commit 0ead3de) is green after one re-run of one Windows job, which hung for 27 minutes in the download of the repository; the film check passed in this run.
- **Next:** after his OK on the words: `python3 tools/merge_train.py --queue --task 0919`.


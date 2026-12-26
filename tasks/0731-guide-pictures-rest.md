# 0731 – Guide pictures that show today's app, last part

**Who:** worker · **Model:** Sonnet · effort Low · **Status:** done · **Branch:** `task/0731-guide-pictures-rest`
**Started by:** lead, 22 Dec 2026 (guide audit 0677, retakes D; 0730 did the part before)
**Area:** `docs/img/`, the lines round these pictures in `docs/guide/` (chapters 6 Animation, 7 Render queue, 8 Lifting), `tools/guide_screens.py` where a picture has no maker yet.
**Not:** any change in the app · text beyond what a new picture makes wrong · pictures of panels that a task in the queue or running changes (step 1).

## Goal

Every picture in the last chapters of the guide shows the app as it is now.

## Do

1. **Make the list:** the pictures 0677 marks for retakes D, plus `panel_5_screens` and `panel_7_queue` (left over from 0730), less the ones 0730 already made. Leave out what 0532e, 0655e, 0657d, 0772, 0777 and 0778 change; name those in the report.
2. Retake each with `tools/guide_screens.py` or the real-app test that makes it, as 0730 did (its report says how, per picture). Look at each one, cropped small.
3. Correct the words beside a picture where a button or a name changed.
4. A contact sheet old beside new in `tasks/0731/`.

## Done when

- [x] every picture on the list: new, or "kept" with the reason
- [x] `docs/img/` at most 10 % bigger
- [x] guide builds; `tests/test_user_guide.py` and `test_guide_source.py` pass
- [x] report, queue for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:** web session, 22 Dec 2026, Sonnet · Low configured (web machine: 4 cores, Linux, xvfb, real Blender
5.2.3, app 0.2.616). Low was on the low side: the crane set-up pictures needed a long search.

**What changed:** 11 pictures retaken, 2 alt texts corrected (lead motion step, clearance & zones). No app change.
Contact sheets old | new: `tasks/0731/sheet-*.jpg`.

| picture | result | how / why |
| --- | --- | --- |
| panel_5_screens, panel_7_queue | **new** | `guide_screens.py` panels |
| panel_8_lifting_equipment, _rigging, _zones | **new** | `lifting_panel` (new buttons; lengths as "(m)") |
| panel_6_lead_step | **new** | `ui_test_lead_motions.py` |
| step_bars | **new** | `ui_test_anim_bars.py` on 1800 x 1400 (on 1920 x 1200 it drew no bars) |
| dialog_8_make_crane | **new** | `ui_test_lifting_make.py` |
| setup_crane_luff, _chart, _masses | **new** | `ui_test_setup_crane.py` in a fresh settings folder |
| setup_crane_other | **kept (old look)** | the "Set up another crane" window came out blank, see below |
| view_clash | kept | pixel-same |
| panel_6 animation, back_to_cad, brand, camera_path, camera_ride, cards, clash, fade, finishing, gcode, gcode_air, labels, motor, music, people, product_video, sequence, trails, watermark | kept | retaken, 0 – 1 % different |
| panel_8_lifting, _hook, _load, _path, _plan | kept | retaken, 0 – 0.4 % different |
| lifting_plan_sheet, _gear | kept | printed pages, no app window in them (not retaken) |
| lifting_plan_dxf | kept | a drawing opened in LibreCAD, which this machine does not have |
| gear_window | left out | 0655e / 0657d change the gear window |

Nothing on the list is changed by 0532e, 0772, 0777 or 0778. Learn / usage windows were done by 0730.
`panel_6_gcode_coolant` is also the same (kept).

**Tested and measured:** `docs/img/` 11,065,027 → 10,912,280 bytes. Guide builds; `test_user_guide.py` +
`test_guide_source.py` 31 passed. One `[full run]` (50940757435): red once – `test_tour.py`'s build time limit on a
slow runner (105.5 s / 112.9 s against about 101 – 103 s) and real-app piece r9 cancelled at its time limit; "Re-run
failed jobs" turned it green. No app code changed.

**Open points / follow-up tasks:**
- **"Set up another crane" window blank in the test** (side panel 27 px wide, only the tab): also with fresh settings.
  `ui_test_setup_crane.py` still passes, because it counts the steps and does not look at the pictures. Not checked on
  Windows. Worth a small task: find the cause, make the test check the picture.
- `test_tour.py`'s build time limit can go red on a slow runner.
- `guide_screens.py` seems to leave its 150 % interface size in the settings folder, which spoiled later real-app
  pictures (cause inferred).

"""Turn pytest's JUnit XML into a short, readable verdict for the GitHub run page.

    python tools/ci_pytest_summary.py test-results/pytest.xml [--title "group 2"]

Writes the totals and every failing test (with the first lines of its error) to the job summary
($GITHUB_STEP_SUMMARY) and as error annotations. pytest's own exit code decides about failures;
an unexpected skip also fails the job. A listed test that ran is reported in the summary.

It also prints one line `PYTEST_FILE_SECS {"tests/test_x.py": seconds, ...}`: the time of each test file,
which `tools/ci_status.py --record` copies into tools/ci_times.json to balance the parallel groups (task 0036).
"""

from __future__ import annotations

import json
import os
import sys
import xml.etree.ElementTree as ET


# Keep test names for reporting when a previously skipped check runs.
# The same missing facility can affect other tests, so only the exact reason decides a skip.
EXPECTED_SKIPS = {
    "tests.test_compat_projects::test_a_kept_project_opens_in_this_version":
        "got empty parameter set for (folder)",
    "tests.test_place_0863f_independent::test_a_photo_that_is_not_whole_is_not_taken[the first quarter]":
        "could not import 'OpenImageIO': No module named 'OpenImageIO'",
    "tests.test_print_files::test_random_prints_with_independent_reader":
        "could not import 'trimesh': No module named 'trimesh'",
    "tests.test_deck_cranes_independent::test_undo_and_redo_at_every_step":
        "no real Blender here",
    "tests.test_fade::test_render_fades_in_eevee":
        "EEVEE cannot start here (no GL context)",
    "tests.test_follow_model::test_the_page_works_two_joints_out_itself":
        "no browser (GitHub's Linux runners)",
    "tests.test_keys_tab::test_the_keymap_gets_the_changed_key":
        "no add-on key settings in this Blender",
    "tests.test_lifting_multi_sea_undo::test_undo_and_redo_of_a_lift_at_sea":
        "no real Blender here",
    "tests.test_lifting_sea_undo::test_undo_and_redo_with_a_winch_at_sea":
        "no real Blender here",
    "tests.test_lifting_with_rest::test_hook_past_the_charts_radius_warns":
        "the AT-40 does not reach past its chart",
    "tests.test_local_run::test_screens_start_side_by_side":
        "no Xvfb on this machine",
    "tests.test_loops_app::test_undo_and_redo_in_an_app_of_its_own":
        "no real Blender here",
    "tests.test_loops_independent::test_undo_at_random_in_a_real_blender":
        "no real Blender here",
    "tests.test_maker_doors_motion::test_a_saved_file_plays_the_doors_with_scripts_off":
        "no real Blender here",
    "tests.test_maker_falls::test_undo_redo_in_a_real_blender":
        "no real Blender here",
    "tests.test_maker_roads::test_real_undo_and_redo_in_a_real_blender":
        "no real Blender here",
    "tests.test_maker_water::test_real_undo_redo_and_open_in_a_real_blender":
        "no real Blender here",
    "tests.test_moving_water_app::test_real_undo_redo_save_and_open_in_a_real_blender":
        "no real Blender here",
    "tests.test_parts::test_a_real_ctrl_z_in_a_real_blender":
        "no real Blender here",
    "tests.test_paths_ground::test_undo_brings_a_cable_back":
        "no undo in this Blender",
    "tests.test_paths_sea::test_scripts_off_in_real_blender":
        "no real Blender here",
    "tests.test_places_height_break_0834c::test_random_rows_with_real_undo":
        "no real Blender here",
    "tests.test_section::test_plane_cut_in_eevee":
        "EEVEE cannot start here (no GL context)",
    "tests.test_side_look::test_the_setting_is_on_by_default":
        "no preferences in Blender as a module",
    "tests.test_spool_independent::test_real_blender_with_scripts_off_turns_the_drum":
        "no real Blender here",
    "tests.test_surroundings_first::test_ctrl_z_takes_the_model_and_the_pad_away_in_a_real_blender":
        "no real Blender here",
    "tests.test_terrain_save_breakers::test_real_undo_and_redo_in_a_real_blender":
        "no real Blender here",
    "tests.test_update_window::test_the_windows_window_shows_follows_and_closes":
        "the Windows window",
    "tests.test_user_guide::test_the_box_and_the_contents_in_a_browser":
        "no Chromium-family browser on this machine",
    "tests.test_vehicle_combos_keep::test_a_hundred_trailers_by_chance_with_a_real_ctrl_z":
        "no real Blender here",
    "tests.test_vessel_sail_breakers::test_undo_after_a_crane_with_a_still_part_was_dragged_onto_a_vessel":
        "no real Blender here",
    "tests.test_vessel_sail_undo::test_undo_and_redo_with_vessels_that_sail":
        "no real Blender here",
    "tests.test_web3d_film_blender::test_the_page_shows_blenders_camera":
        "no browser (GitHub's Linux runners): the data is checked above",
    "tests.test_web3d_keys::test_filters_match_blenders_meshopt":
        "Blender's meshopt bridge not found",
    "tests.test_web3d_lead_blender::test_the_page_plays_the_sliders":
        "no browser (GitHub's Linux runners): the page's sum is checked above in Python",
    "tests.test_web3d_lead_composite::test_the_pages_javascript_gives_the_twins_numbers":
        "no browser (GitHub's Linux runners): the twin is checked above in Python",
    "tests.test_web3d_lead_composite::test_the_panel_has_rows_for_the_menu_stop_chips_and_children_that_follow":
        "no browser (GitHub's Linux runners): the twin is checked above in Python",
    "tests.test_web3d_lead_followers::test_the_twin_and_the_page_give_the_same_values":
        "no browser (GitHub's Linux runners)",
    "tests.test_web3d_multi_lift::test_the_page_in_a_browser":
        "no browser (GitHub's Linux runners)",
    "tests.test_web3d_rope::test_the_beams_ropes_in_a_browser":
        "no browser (GitHub's Linux runners)",
    "tests.test_web3d_rope::test_a_film_frame_where_blender_has_the_rope":
        "no browser (GitHub's Linux runners)",
    "tests.test_web3d_sail_blender::test_the_page_in_a_browser":
        "no browser (GitHub's Linux runners): the numbers are checked above",
    "tests.test_web3d_sail_blender::test_the_tools_work_on_a_ship_that_sails":
        "no browser (GitHub's Linux runners): the numbers are checked above",
    "tests.test_web3d_sea::test_auto_draws_fewer_waves_when_the_page_stays_slow":
        "this machine draws the page fast enough",
    "tests.test_web3d_xview_blender::test_the_page_plays_a_views_slider":
        "no browser (GitHub's Linux runners): the page's sum is checked above in Python",
    "tests.test_weld_symbols_independent::test_failing_late_paste_leaves_no_extra_welds":
        "bounds is not called late",
    "tests.test_workspaces::test_keep_sections_as_i_left_them":
        "no add-on preferences in this run",
}
# Optional readers and platform checks. Keep pinned requirements, the app's own
# modules and the real pack out of this list: missing those breaks a full run.
KNOWN_REASONS = frozenset(EXPECTED_SKIPS.values()) | {
    "could not import 'lxml': No module named 'lxml'",
    "could not import 'networkx': No module named 'networkx'",
    "could not import 'resource': No module named 'resource'",
    "node is not installed", "no node", "no node on this machine",
    "no PowerShell (pwsh) on this machine",
    "pwsh is not installed here (GitHub's Linux runners have it)",
    "a read-only folder is only read-only to a user who is not root",
    "rights that hold for this user",
    "links need a right of their own on Windows", "links need rights there",
    "a controller may be plugged in",
    "the stand-in is a script", "the fake browser is a script with a #! line",
    "the workflow's shell is bash", "needs Linux with bash",
    "the verdict runs on Linux", "the pieces that load ci_shard run on Linux",
    "the signal that makes Python write its threads is Linux",
    "os.fork", "needs SIGSTOP", "kill -9", "kills with a signal", "process groups",
    "memory read with ru_maxrss (kB on Linux)",
    "/proc", "/proc: Linux", "reads /proc (Linux, WSL2)",
    "read from /proc/meminfo here; Windows: CI",
    "the family is read from /proc here; Windows: CI",
    "process groups and /proc: Linux",
    "process groups and /proc: Linux (Windows: the job object, on GitHub's Windows)",
}
# tests.yml installs the STEP reader only in the full test environment.
DOCS_ONLY = "could not import 'OCP': No module named 'OCP'"


def file_seconds(path: str) -> dict[str, float]:
    """Seconds per test file ('tests/test_x.py'), from the test cases' class names and times."""
    out: dict[str, float] = {}
    for case in ET.parse(path).getroot().iter("testcase"):
        mod = (case.get("classname") or "").split("::")[0]
        parts = mod.split(".")
        while parts and not parts[-1].startswith("test_"):     # tests.test_x.TestClass -> tests.test_x
            parts.pop()
        if not parts:
            continue
        key = "/".join(parts) + ".py"
        out[key] = round(out.get(key, 0.0) + float(case.get("time") or 0), 1)
    return out


def summarize(path: str, title: str = "") -> tuple[str, list[tuple[str, str]], int]:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    total = sum(int(s.get("tests", 0)) for s in suites)
    failed: list[tuple[str, str]] = []
    unexpected, ran = [], []
    expected = 0
    reasons = KNOWN_REASONS | {DOCS_ONLY} if title == "documentation checks" else KNOWN_REASONS
    seconds = sum(float(s.get("time", 0)) for s in suites)
    for case in root.iter("testcase"):
        name = f"{case.get('classname', '')}::{case.get('name', '')}"
        for tag in ("failure", "error"):
            el = case.find(tag)
            if el is not None:
                msg = (el.get("message") or el.text or "").strip().splitlines()
                failed.append((name, " ".join(msg[:3])[:300]))
                break
        sk = case.find("skipped")
        if sk is None:
            if name in EXPECTED_SKIPS or name.partition("[")[0] in EXPECTED_SKIPS:
                ran.append(name)
        elif sk.get("type") == "pytest.xfail" or sk.get("message") in reasons:
            expected += 1
        else:
            unexpected.append(f"{name} – {sk.get('message') or 'no reason'}")
    skipped = len(unexpected)
    passed = total - len(failed) - skipped - expected
    head = (f"### Test suite (pytest){' - ' + title if title else ''}: {'passed' if not failed and not skipped else 'FAILED'}\n\n"
            f"{passed} passed, {len(failed)} failed, {skipped} skipped"
            f"{f' (+ {expected} expected skips or xfails)' if expected else ''}, {total} in all, "
            f"{seconds / 60:.1f} min\n")
    if failed:
        head += "\n| Failing test | Error |\n| --- | --- |\n"
        head += "".join(f"| `{n}` | {m.replace('|', '/')} |\n" for n, m in failed)
    for title, items in (("Unexpected skip", unexpected), ("Listed skip ran", ran)):
        head += "".join(f"\n- {title} – {item}\n" for item in items)
    return head, failed, skipped


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("junit")
    ap.add_argument("--max-skipped", type=int, choices=[0], help=argparse.SUPPRESS)  # local_run.py
    ap.add_argument("--title", default="")
    args = ap.parse_args(argv)
    skipped = 0
    if not os.path.isfile(args.junit):
        text, failed = ("### Test suite (pytest): no results file - pytest did not start "
                        "(see the step log)\n"), []
    else:
        text, failed, skipped = summarize(args.junit, args.title)
        print("PYTEST_FILE_SECS " + json.dumps(file_seconds(args.junit), sort_keys=True))
        for prop in ET.parse(args.junit).iter("property"):
            if prop.get("name") == "tour_estimates":
                text += f"\n- {prop.get('value')}\n"
            elif prop.get("name") == "tour_set_cpu":
                import ci_slow
                samples = json.loads(prop.get("value"))
                print("TOUR_SET_CPU " + json.dumps(samples, sort_keys=True))
                notes, _ = ci_slow.compare(samples)
                if notes:
                    text += "\n" + "".join(f"- {note}\n" for note in notes)
    print(text)
    for name, msg in failed:
        print(f"::error title=Failing test {name}::{msg}")
    if skipped:
        print(f"::error title=Skipped tests::{skipped} unexpected skips")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return int(bool(skipped))


if __name__ == "__main__":
    sys.exit(main())

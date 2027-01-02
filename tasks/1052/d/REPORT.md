# 1052d – The Fresing and Help menus sorted

Built on task/1052d-menus from 3272e3df3 (1041f world 3). Brought main through b64fb6d89 into the branch after 1041f landed. No queue or merge into main.

Fresing starts with Search. Show groups the three display commands. Help holds learning, news and checks. Blender stays at the bottom of Help even in Full access. The hub, demo and PC check keep Cancel on the running row. Completed demos open inside Make demo project so they no longer add menu rows. No Client view permissions changed.

The house between Measure and AI opens Surroundings. Below 1,600 logical pixels the four buttons use icons. Search opens Units, Look and Keys on the matching Settings page. The old-path test found 336 matches in 121 files at the starting commit and zero after the changes. This counts explicit paths, including wrapped strings and Markdown emphasis. Historical task notes and changelogs are outside the scan. Installer edits change only displayed directions and shortcut descriptions.

## Evidence

- [Old menus](before.jpg) and [new menus](after.jpg) are diagrams from the registered draw callbacks with the app template in Blender 5.2.3 as a Python module. [Search](search.jpg) uses the function index. The guide uses diagrams too.
- Linux Cloud, four CPU cores available. The order test failed first on the old branch. The final focused run passed 49 tests including the menu hooks, duplicate check, hub progress, support line, Client view checks, search and old paths. Width cases used 1280, 1920 and 2560 at 100%, 150% and 200%. These verify icon and label choices. Actual desktop fit still needs a look. Only Blender 4.3.2 was installed as a desktop app, and the 5.2.3 download returned 403.
- Guide built. A search regression for installing Fresing Render was fixed by naming the app in the Install heading. The app’s top-three questions passed on rerun. Updated the function, PC check and tour snapshots. Local precheck passed. Tooltip report found no missing entries, 14 weak.
- The task table specifies GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex and does not expose a more specific picker name or effort. Medium seems appropriate for the menu work.

## Ten jobs

[Trial for two people](TRIAL.html) runs locally. Each person tries both layouts, in opposite order. The results stay on screen. Search is off. A wrong try is a click on a command or branch that cannot reach the target.

The table gives **shortest routes in the model**, counting a click to expand a submenu. For yesterday's backup the goal is to find Restore, without changing a project. No people took the trial here. Human click counts and wrong tries are unmeasured. An automated browser pass completed all 40 routes, using the first valid option, which need not be the shortest.

| Goal | Old clicks | New clicks |
| --- | ---: | ---: |
| Find PC check | 2 | 3 |
| Set sizes to inches | 3 | 4 |
| Find yesterday's backup | 2 | 2 |
| Open Surroundings | 2 | 1 |
| Find the keyboard shortcuts | 2 | 3 |
| Find Look | 2 | 3 |
| Open the Learning hub | 2 | 2 |
| Find the self-test | 3 | 3 |
| Find the last picture for support | 2 | 3 |
| Bring back the Fresing panel | 2 | 3 |

## Final checks

The guide comparison tests passed with a writable temporary home. Chromium blocked file URLs. The same guide browser test passed with a local HTTP copy of the generated page and Playwright returning Chromium’s DOM to the original assertions. The first full run stopped in precheck for missing test times. The timing command passed all 14 new cases and wrote 4 s and 12 s as planning estimates. A second full run follows.

# 1040f · A colleague’s notes

[Progress and pictures](PROGRESS.md) · [Guide](../../../docs/guide/090-motion/118-colleague-notes.md) · [Implementation](../../layout/1040f.md)

Branch `task/1040f-colleagues-notes` from `origin/lead/join-c` at `a77a7f9c6`. Main was 0.2.758. I brought main through `8dceda32f` into this branch and used the repository’s row-by-row settlement for the task list. Automatic approval review refused the separate “running” update to main. No queue or merge into main.

**Open for the lead** · The second run is red. Both corrections passed. [Linux test suite rest 2](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53336562342/job/165186680298) needs a log check and a retry.

## What to try

1. Save a project with an animation and make the full MP4, without title or end frames. Choose **Review > Film > For a colleague or client…**. Check the summary, choose a width and click **Choose MP4…**. Share only the HTML page beside the film.
2. On the page press **Note here**, drag to the spot and write a note. **Keep note** and **Save notes** give a small file. Drop it on the 3D view twice. The second time it should say the note is already there.
3. Open the note and check its suggested links. Answer and click **Save answers…**. On the same page use **Open answers**. Only notes from this writer’s session go back, including reasons. Read those before sending.

The page includes a silent H.264 copy, a film stamp and optionally a list of unique part names. Anything visible in the pictures remains visible. The app checks duration against the selected animation. It cannot identify a wrong MP4 of the same length. The stamp checks timing, step and motion identities and values. It cannot see every change in a render. A stale page keeps its seconds and a warning.

The page needs no account and uploads nothing. It contains no model. No new project field was added. A writer’s name and time are supplied by the page. A changed copy with an existing stamp leaves the first words in place. A fresh stamp is a new note. There is no authentication against a person rewriting the file. The 0776 review folder is for trusted users.

## Shared folder on Windows

1. With the app closed, search Windows for **Edit environment variables for your account**. Under **User variables**, click **New…**. Enter `FRESING_REVIEW_SHARE` and the path of a writable test folder on the share. Click **OK** in both windows.
2. Start the app. Pick **Fresing > Tools and checks > PC check… > Full > OK**. Find **Film notes in a shared folder**. Expect two writers, 24 notes, two broken lines left out and **chosen share folder**. The test makes its own temporary directory. If the variable is absent the result says **local disk only**.
3. Remove the test variable after the check. For the two-PC check keep the first note and save on the first PC. Open the same project read-only on the second. Both people press **N** at the lift. Both notes should appear after refresh.

## Evidence

Linux, Intel Xeon Platinum 8573C, four CPU equivalents shared with other tests. Blender 5.2.3 LTS through bpy. The app exported a five-second public wind farm example at 640 × 360. The page was 470,246 bytes, two notes 571 bytes, two answers 378 bytes. Chromium played the film offline at phone and desktop sizes. The first note and arrow kept their stamp across downloads. After reopening the project I took in the first download and then the second twice, unchanged. Blender reported one new note, then one new and one already there, then both already there. On the page the answers “Kept for later” and “Not done” with its reason reopened at 1.80 s.

The managed browser blocked file navigation, so I loaded the generated HTML bytes directly. Phone checks used a 390 × 844 touch viewport. Physical phones, opening from a mail app, live Blender drag and drop, a physical Windows desk and SMB are unverified. The automated Windows jobs passed. The available desktop Blender is 4.3.2 and downloading 5.2.3 returned HTTP 403.

The independent tester (`tester`) used scratch scripts only. Five people with Unicode names wrote 60 notes each at one UTC timestamp, two per moment. Each writer sent 17, then 60, then the same 60 again. Tests included duplicate stamps, edited words, torn and oversize files, commands in text, older films, name collisions, wrong fields, folder links, Client view and answer privacy. The first reopen lost the animation ID. Assigning the existing review IDs at project save fixed that. Changing only the starting angle now changes the stamp. The next test pointed directly at the practice boom and exposed a late material group link. The page now suggests the local part and motion without creating a material group link.

The brief assigned GPT-6.3 Astra · High. The runtime identifies itself as Codex based on GPT-6 and does not expose a more precise model or effort setting. High fits the risk of losing notes or linking to the wrong part. I built the feature and repaired the findings. The independent tester made no repository edits.

The final independent run reopened 300 distinct notes with zero placement warnings. All 300 had step links. Five arrows aimed at the boom found it at frame 2. All 15 imports restored frame 53 plus 0.375 subframe. The project file stayed byte-for-byte unchanged. The five lists totalled 67,466 bytes. Intake and reading took 119.52 s under shared load, 251.13 s including setup and reopening. The temporary receipt is now written through its original file handle.

## Local checks

- The app test encoded the public 12-second example as 300 silent frames at 640 × 360, imported twice, returned a reason, reopened at frame 11 and checked a second writer on a read-only project.
- Both selected full PC checks passed. The two writers on Linux local storage took 0.153 s and the 20-step crane lesson took 38.292 s. The crane tour stop passed. The colour inventory needed an entry for the HTML page. All three colour checks then passed. Client view, Undo and saved-field checks passed.
- Built the 38.7 MB guide and inspected the new section. 52 guide and search tests passed. Four browser or comparative search tests were deselected. The tooltip report flagged none of the new controls.
- Ran the reference writers for the function list, tour and PC check, and measured both new tests with the repository timing tool. On taking the latest task documents from main, the tour writer hit the merge helper’s five-minute limit. I restored the reference generated earlier on the branch.
- The local precheck passed. GitHub’s release list was unavailable, so it compared versions against main. The lead’s landing step owns the tour version stamps.
- After the merge the tour reference matched the code. All five selected tour and lesson checks passed, including the three ways to run the crane lesson. The final film notes and review page tests passed, 16 of 16.

## GitHub Actions

[First full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328303846) on `ec09acc2b`. Linux suite 56 found a different PC check order at index 162. I used 928.5 for the new line. The three source readers take only whole numbers. Using 928 after the other film checks keeps the same position in the app. A local comparison now matches all 492 lines. I regenerated the PC check reference. Both PC check reference tests, all three function list tests and both selected in-app checks passed again.

Linux suite 84 caught the Undo rule. The export adds and removes a temporary Blender scene to encode the smaller copy. I reproduced both missing Undo steps and added them to the sharing dialog and its file operator. All 13 selected Undo, Client view and review page tests then passed locally.

Those two suites were the only failures in the first run (67.6 minutes). I pushed both corrections together.

[Second full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53336562342) on `dba87d255` took 35.1 minutes. 181 jobs passed, including the corrected suites 56 and 84, the review page suites 48 and 87, and the Windows checks. One Linux test job failed and the overall verdict followed it.

[Linux test suite rest 2](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53336562342/job/165186680298) stopped after 15.2 minutes. Its only annotation is exit code 1. Its test summary step passed. The jobs handing work to the remaining test suites were 13, 30 and 53. The local plan puts neither new test file in those jobs. A time limit is possible. I could not confirm the cause or the affected test. The runner log download was blocked. GitHub denied the artifact download and the individual retry with HTTP 403. The failed-jobs command also did not start a retry.

For the lead, open the linked job, expand **Test suite** and check the last file. If it ran out of time, select **Re-run failed jobs** on the run. No third full run, queue or merge into main.

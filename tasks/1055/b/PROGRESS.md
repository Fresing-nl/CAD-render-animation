# 1055b – A whole working day without a fault

**2 Jan, 22:47 Amsterdam** · All 123 local tests passed. Git still shows only the previous trial. Waiting for the lead to check the latest start before the twenty runs. See the [report](REPORT.md).

**2 Jan, 22:46 Amsterdam** · On its own the shared step took 4.2 and 5.2 s, against 7.6 and 6.7 s in separate passes. All four saved the same joint and cylinder data.
![Alternating the two methods on the same saved project](alternating.jpg)

**2 Jan, 22:45 Amsterdam** · The joint and cylinder now share one pass. The crane kept its tip position and cylinder length. The whole update was slower in this test, so I’m checking the two versions side by side.
![Crane revision beside Stress](pose.jpg)

**2 Jan, 22:44 Amsterdam** · If downloads fail, each shift now sends a separate summary. All twenty records survived three local tests with invented data. The real trial is still unconfirmed.
![Testing missing result files](collector.jpg)

**2 Jan, 22:39 Amsterdam** · Six switches alone left 564 MiB extra. Linux could release 552 MiB of that. The [report](REPORT.md) has the details. New runs keep a compact action log.
![Six switches without edits](switches.jpg)

**2 Jan, 22:37 Amsterdam** · Starting the ten-minute window trial after the import fix.

**2 Jan, 22:37 Amsterdam** · The app reads STEP in the background. The robot now waits for it. Three local visits to the place left 925, 1,070 and 1,078 MiB extra.
![After three visits to the place](place-returns.jpg)

**2 Jan, 22:31 Amsterdam** · Retrying the ten-minute trial with the corrected collection of results.

**2 Jan, 22:31 Amsterdam** · The first trial returned an empty report. I tested the collector with twenty sample records, one missing its file. On the local crane test, the third return used 250 MiB extra.
![Memory at each return on the small test](returns.jpg)

**2 Jan, 22:28 Amsterdam** · Requesting one ten-minute window trial on GitHub, seed 1055, before the twenty long runs. The [text results](https://github.com/Fresing-nl/CAD-render-animation/tree/task/1055b-long-day-results) appear after the last job.

**2 Jan, 22:28 Amsterdam** · The crane revision took 43 s beside Stress. Back at the small project the process still used 969 MiB extra. The window test and its GitHub job are ready for a ten-minute trial.
![Selected actions beside the full public Stress model](stress.jpg)

**2 Jan, 22:26 Amsterdam** · The 19-action PC check passed. A longer test with 48 halls ended 1,026 MiB above the start and four objects differed on reopening. Next I’ll repeat it and test the window.
![Selected actions on the large place, including the return to the crane](mixed.jpg)

**2 Jan, 22:21 Amsterdam** · The test crane opened again with both cameras. Undo took them out one by one and Redo put both back. Next I’ll mix the actions and compare the parts and their settings at each step.
![The first eleven actions with the public test crane in Blender’s Python module](pilot.jpg)

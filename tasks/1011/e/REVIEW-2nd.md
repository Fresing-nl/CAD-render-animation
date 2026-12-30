# 1011e – Vehicles together · interim review
Hold the combined merge. The machine cab conflict needs both sides.
Already in main 979f138ee are 1000d and 0894e. Read 0979 → 1000e → 0958 first.
0891d and 0893b still need picture approval. Keep 1006a last for the shape list.
Combined checks in progress.

## Merge decisions
- Merge 9aed175554 (0891d) after ca6dacc7ca (0979). In fresing_render/core/vehicles/machine_parts/places.py at MODULES (line 264), taking the incoming block whole rolls the forklift's closed cab back to 2. Taking ours drops the new cab inputs and budgets. Keep **cab 3** from 0979 and **cabin 2, canopy 2** with T17 budgets and n from 0891d. Standing and walking stay as written. These are separate keys.
- 1000e b7f301c124 conflicts in TASKS.md and tasks/1000-what-the-evening-of-29-dec-found.md. Keep main's other rows and reports, add only the 1000e row and report. Queue pins 57405cd78 and 3efe7920a differ from the first two tips only in task documents. 0958 0a99d7d69e merges cleanly.

# Review of task 0977h – The lessons (second AI, GPT-6, 29 Dec 2026)

**Verdict — faults, follow-up needed.** Save lesson work under a new name before repeating a lesson or changing hub projects. Stop can take your own picture out of the queue. The practice tick can appear for a film without its camera flight.

## Faults

Under `fresing_render/blender/` on `bbc915a5e`, Linux, Blender 5.2.3. All files used for the checks were disposable.

1. **Repeating the first lesson replaces saved work.** Finish Basics → How the app works with Show me. Add a group My test paint and save. Repeat the lesson in a fresh project. The saved group was gone from `How the app works.blend`, still in `.blend1`. Repeat once more and it was gone from both. `lessons/basics.py:63–66,101–105` saves to one fixed name without checking what is there. I ran the lesson actions including Save. No claim about separate automatic backups.
2. **Go discards edits in a sample.** Open the hub crane, add a group, go to Find joints (257), return to the crane. Both Go calls finished, group gone. `ops_tour.py:327–349` opens the other file directly. `ops_learning.py:301–306` deliberately exempts hub projects from the View warning on the assumption that only selection changes. The group button worked. Ask before dropping real edits.
3. **Stop removes a job the lesson did not ask for.** Build it yourself → A short film with three cameras → step 12. Add **Current view** instead of Animation. After the PC queue made its copy, the STILL was WAITING and the lesson correctly still waited for video. **Stop the lesson** left zero jobs and said “your own stay”. `lesson.py:494–495,1357–1369,1379–1393` takes every new job of this project during that step. See the promise in `docs/guide/030-learn.md:29–31`.
4. **A two-second film earns the practice tick.** In that lesson set the path to 1 s and disable it. Make the boom-up and cut steps as asked. Set the return to 15 s and disable it. Both disabled rows passed. Build ended at frame 51. Queue Final instead of Draft. The card finished and the practice file recorded BUILD. `lessons/film.py:182–184,273–299,320–323` checks points, order and job name but misses the enabled switches, durations and quality. The tour's own check expects a cut at 6 s (`tour_sets/film.py:54`).
5. **The crane can go the wrong way.** Basics → Move and turn a model. After unlocking, X −101 mm passed “Move it 1 m”. Turn Z −6° passed “Turn it a quarter turn” and advanced to Lock it again. `lessons/basics.py:303–312` tests only absolute values over 100 mm and 5°.

Tour and lesson runs in progress. Coverage and fix rows to follow.

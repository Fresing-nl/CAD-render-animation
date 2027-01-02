# 1040f · A colleague’s notes

## Design

The worker owns the page, film export, intake, app integration, tests and guide. An independent tester works in scratch only, against the brief and this interface. No saved project fields.

* `core.review_intake` checks UTF-8 bytes, including 1040a lists. The page writes `{"version":1,"film":"<64 hex>","notes":[...]}`. Each row has text, by, stamp (32 random hex per sitting followed by 32 per note), t0, t1, when (UTC ISO ending Z), optional arrow (four fractions from top left) and optional part (display name). A page stamps each note once.
* `blender.review_page.take(scene, data)` takes bytes and returns a sentence. Only the app makes links and creates events in 0776’s review folder. The first accepted words stand. `blender.review_notes.read(scene)` shows the result. A reply is for the selected note’s sitting alone.
* Test with five people and 300 notes, odd names, simultaneous and repeated saves, broken files, changed films and text that looks like orders. Check that the local project and other writers’ notes stay private.

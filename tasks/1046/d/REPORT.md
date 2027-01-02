# 1046d · How much of the real front can we know?

## Advice

**Try one street with the film maker in control.** Open data can often give the footprint, year and roof. Windows and entrances usually need a street view. For a sold film, start with Dutch records, cleared views and a credit list. A free photograph alone cannot settle service access, the rights in a modern building or permission to send pixels to another company.

The clearest gain was the colour sequence and window rhythm at Nyhavn. A simple count of dark bands found only 2 of 29 readable bay counts. An AI can propose useful rows, but it read four levels on two buildings described as three and five. Let the user confirm the level, wall and openings. Keep the existing guess when the view is blocked. Spend the effort on houses near the camera.

**Decision for the lead.** Approve a ten-house trial with an independent second view. Defer automatic street collection. If no approved reader can process transient images privately, offer typed counts and colours offline.

[Three picture sheets](../../1046_page/d/README.md) · [Ten-country rights review](SOURCES.md) · [Method and score key](METHOD.md) · [Thirty houses](data.csv) · [Brief draft](BRIEF-DRAFT.md)

## Result and limits

Of 300 possible labels, 20 were uncertain or obscured. On the other 280 the row generator matched 143. The edited models expressed 279 of the supplied labels. **This is a fit to the input, not a recognition rate.** The comparison used assumed blocks, selected historic streets and a fixed style for each street. The current map material rule matched 19 of 89 comparable fields at one assumed origin. That result doubled at another origin. None of the scores predicts performance on an unseen street. No plot survey, live linked photo reader, commercial imagery, add-on material or app changes.

## Cost for ten fronts

Linux Cloud worker, AMD EPYC 9V74, four CPUs of quota, Python 3.12. One timed pass each at 1920 pixels wide. These are elapsed samples, including network variability. No search, rights review, AI wait, model rendering or human review time in the timings.

| Street | JPEG bytes received | Transfer and open | Decode and strip sums | Build, compare and check | Ten edited buildings, compact JSON bytes |
|---|---:|---:|---:|---:|---:|
| Telč | 647,384 | 0.702 s | 0.105 s | 0.038 s | 9,335 |
| Bath | 361,546 | 0.181 s | 0.026 s | 0.037 s | 11,084 |
| Nyhavn, three views | 1,996,629 | 0.801 s | 0.340 s | 0.036 s | 10,449 |

Nyhavn includes two extra strips discarded because they could show the same corner building twice. Building time includes the two variants, round trip and material control. JSON excludes image and provenance. One 1920 × 1440 RGB buffer is 8.3 MB before decoder and analysis copies. Process sequentially. Store accepted values, source references and credits only.

**Planning estimate.** At 15 seconds per card for ten houses, allow 2½ minutes for confirmation plus discovery and clearance. Three sequential picture requests taking 5–20 seconds each add 15–60 seconds. With one picture per request that is three image charges plus text at the user's provider rate, or no incremental API charge if included in their plan. No paid call was made. Do not promise free inference. Ten separate 0.7 MB views would cost about 7 MB inbound before any linked transfer.

## Permission and network

Proposed rows for [COMPANY-USE](../../../docs/COMPANY-USE.md), to add with real file and line numbers only when implemented. No new connection in this study's app tree.

| # | What | When | Where to | In the code |
|---|---|---|---|---|
| A | Public building, parcel and roof requests reveal the selected area or building ID and IP. No project file. | Explicit online lookup, reuse existing row 12 where covered | Dutch pilot only, api.pdok.nl and a verified 3DBAG download endpoint. Pin hosts and disallow off-list redirects. | Proposed source adapter, confirm endpoints before release |
| B | Source metadata and one permitted image in memory. The host sees file choice and IP. | Only on explicit public reference request, off initially. Local files need no network. | commons.wikimedia.org and upload.wikimedia.org, subject to service policy. No Mapillary or KartaView connector. | Proposed reader, limited size, no disk cache |
| C | A cleaned front crop and anonymous slot numbers. The user's AI program may forward them to its provider. | Separate consent per run and only while picture permission holds | Existing row 14, 127.0.0.1 with one-use connection code. Disclose the external provider and retention terms first or block. | Existing helper_link and helper_tools gate plus a proposed restricted front tool |

**No AI** blocks helper access. **Text only** allows permitted facts, never pixels. **Text and pictures** is necessary but insufficient. Keep the customer's model hidden, require the dated customer approval where applicable and verify the rights to external processing. Exclude people, plates, signs, names, metadata and private surroundings locally. If reliable masking or no-retention processing is unavailable, skip sending. Never display the reference inside the app or put it on a wall. Limit pictures, changes and retries up front. Recheck permissions before sending and applying, including Client view restrictions. Only accepted cards change the project. Reject arbitrary commands and paths from the reader.

**Offline** reopen accepted facts and local generated geometry, leave the current guess elsewhere. Allow manual corrections. No background retries or stored image queue. On a timeout discard the buffer, leave pending edits unapplied and explain which fronts were skipped.

## Verification and handover

* The chat stood in for the reader under 1021's study workflow. The existing picture gate returned denied, denied, allowed for the three levels. No external AI app was connected. The current view tool would expose the project, so a separate restricted input is needed.
* 60 buildings checked, including upper opening counts. 19 selected building tests passed (round trip, opening placement and gable height). 137 helper tool and link tests passed after allowing local sockets. No full CI runs, queue, merge, version, guide or app changes. All 30 score rows, local links and three JPEGs checked. No subagents.
* Base c80ccb751, branch task/1046d-the-real-front. The running row was posted with the task-list helper. Owner and lead review pending. Brief requested GPT-6.3 Astra · Medium. The session identifies Codex based on GPT-6 without a verifiable picker variant or effort. The study was feasible in one session. Independent scoring remains the most important next check.

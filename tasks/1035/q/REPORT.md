# 1035q – The map is asked for more

[Field names, units and limits](../q-API.md) · [Task on main](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1035-the-whole-world.md#1035q--the-map-is-asked-for-more)

Built on 1031b at 7fcb2ac4c, before the shared brief existed on that branch.
The API note is on main at cea195837. The running row is there at c614983f7.

The same map request now includes building parts and groups, water features,
terrain, structures, landmarks and passages. New relation requests are limited
to building parts in multipolygons and building groups. We keep all attributes
on the selected features, including tree and path details and Wikidata ids.
No second lookup. The server, four corners, question before fetching and
OpenStreetMap credit stay the same.

An Overpass count at the start marks a new answer. Older Overpass JSON
identified by its generator or base timestamp opens offline and gives the
**Get it again** reminder. A file without that identifying information can
still be read, but its age is unknown. A separate .osm import needs no refresh.
The guide and What's new cover this visible change. Drawing the new kinds
belongs to the other parts and z. There is no new shape or screen to compare
with a photo in q.

## One square kilometre, invented answers

Linux Cloud, Xeon Platinum 8573C, Python 3.13. Median of 45 reads per case,
rotating order, gzip level 6. These are local reading times. Server time
was not measured. MB means one million bytes. Peak allocation measured
separately with tracemalloc.

| Square | Download MB before → after | Read seconds before → after | Peak MB before → after | Same expanded bytes, old → new reader in seconds |
| --- | --- | --- | --- | --- |
| Town | 0.08240 → 0.08630 | 0.08443 → 0.09038 | 4.389 → 4.458 | 0.08753 → 0.09038 |
| Mountain | 0.02379 → 0.02417 | 0.01926 → 0.02127 | 2.173 → 2.173 | 0.02018 → 0.02127 |

Used make_test_places.big with side 1000, seed 9. Town gained 64 building parts
and 24 monuments. The mountain used the country streams plus 18 cliff and
ridge lines and five trails, then gained 24 peaks. Thing counts went from
1,428 to 1,516 and 19 to 61. The estimate before fetching allows about 15%
extra per square kilometre for the map. A place with many more parts can vary.

## Checks and handover

Three new checks failed on the original reader and query. The focused set
passed after the changes, including XML, JSON, gzip, damaged input, tags,
building member roles, old and new downloads. Built the guide and checked
the refresh wording in the HTML.

On 20 invented squares with random heights, terrain points and a building
part, 1020a found no new problems. Both readers gave the same two warnings
about an empty street edge and few street items on each sparse square.
The map, nasty map, store, fetch and world suites covered 425 distinct
passing cases, including the two extra reader tests run separately.
The sandbox blocked sockets in the first attempts. With loopback enabled
all 191 download and store tests passed. The local CI precheck passed
in full mode, without the remote release list. No live map request.
The lead should check the GitHub verdict before queueing because the
Cloud environment restricts GitHub API access.

Codex (GPT-6). The task table specifies GPT-6.3 Astra · Medium. Medium
fits this reader change. The precise picker label and effort are unavailable
to the session. No subagents. One full run requested on the branch.
Queue and merge left to the lead.

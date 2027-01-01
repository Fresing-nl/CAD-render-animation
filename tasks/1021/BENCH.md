# 1021c · The workbench and the proof

[Five places and the failures](../1021_page/README.md) · [Progress](c/PROGRESS.md) · [Brief on main](https://github.com/Fresing-nl/CAD-render-animation/blob/8dfd5e12f/tasks/1040-his-priorities-of-1-january.md#1021c--an-ai-improves-five-places-the-workbench-and-the-proof)

## Repeat a round

In the repository's Python environment with Blender 5.2.3 as bpy, run this from the root in a fresh process. Use a new output directory each time.

```sh
~/venv/bin/python tools/world_bench.py village /tmp/village-free tasks/1021_page/village-free.frworld
```

- Choose **village**, **town**, **harbour**, **canal** or **farm** in both names. Omit the list to stop after the first pictures. Supply up to three files to continue in the same scene, at most 40 changes each. Only run this on the invented places. The workbench accepts every offered card without asking.
- Folder 0 holds the first ten PNGs, the compact list with positions and visible wall IDs, full piece and view details, the world check and the saved layer with waiting and aside rows. Subsequent folders repeat these after each list. Times are seconds. An invalid or set-aside input stops the run. A waiting change can still have an accepted card.
- For the matching test, run **reference** and **answer** in place of **free** in two separate runs. Use only folder 0 and the reference PNGs to make a new answer. Never feed an answer the reference inventory. For a fresh improvement start again with just folder 0. Keep the centre in the example file and give a piece, field, value, reason, source and confidence for each row. See [the file format](WORLD-API.md) and [the app calls](APP-API.md).
- Each 160 m square uses invented map features, level ground and a different country. The coordinates select defaults. Nothing depicts an actual address. Gardens, detailed land and usual street things are on. These are the buildings that Real place makes on main at the start, including its plain fronts. No later generator or separate asset library was substituted.
- Every run makes a new empty scene, sets picture permission there, hides the model, uses Make, the helper's world pictures and check, Open .frworld and Review acceptance. No key, map download or AI link. The worker model read the pictures and wrote the lists. No generated image entered the scene.

## What the pictures tell us

The 1021p note asks for visible wall IDs but gives no winning count. I fixed two overhead views, four eyes at 1.7 m and four parallel views of fronts at 512 square before looking at outcomes. Views 0–1 show the roofs and streets, 2–5 the approach and junction, 6–9 the north-west, north-east, south-west and south-east rows. The last two look south, reversing east and west. A pale rectangle may be a hole through to the opposite wall. These are solid previews with simplified ground, plants and glass.

## Matching a reference

I drew random changes without replacement within each kind on the two rows along the road. I knew the candidate palette, counts and street-facing walls. The saved files freeze those draws. All 150 rows went through Review with none waiting or set aside. I looked at paired pictures and the original lists, wrote all five answers before opening the keys, and replayed those answers through Review. Baselines matched pixel for pixel. This measures a constrained matching task with synthetic targets. It cannot predict accuracy on a real photograph.

One right answer needs the same name, field, wall and value. A wrong value counts once. An extra is a claim for a field that was never changed. Missed means no proposal for a planted field. A correct card can be invisible in these views. The ten map tree removals in particular had no reliable visible markers. Loose props wait in this app version, so I used a street surface instead of counting an invisible prop as a successful placement.

| Kind | Planted | Right | Wrong value | Missed | Extra |
|---|---:|---:|---:|---:|---:|
| Storeys |30|26|0|4|8|
| Roof shape |30|28|2|0|0|
| Roof covering and colour |30|30|0|0|2|
| Walls and colour |30|26|0|4|8|
| Openings |10|9|1|0|0|
| Tree removed |10|0|0|10|0|
| Fence removed |5|5|0|0|0|
| Street surface |5|5|0|0|0|
| **All** |150|129|3|18|18|

| Place | Right | Wrong value | Missed | Extra | Mean colour error before → answer |
|---|---:|---:|---:|---:|---:|
| British village |26|1|3|4|5.96 → 1.02|
| Italian old town |27|0|3|5|5.17 → 1.43|
| Danish harbour |26|1|3|4|10.05 → 1.46|
| Dutch canal |23|1|6|3|14.62 → 4.17|
| French farm |27|0|3|2|7.75 → 0.49|

Mean absolute difference from the target across RGB channels (0–255), all pixels and ten equally weighted original PNGs. **46 of 50** pictures came closer. This separate check catches four regressions in the [gallery](../1021_page/README.md). It says nothing about realism.

<details><summary>Every planted row and every extra, with the pictures</summary>

The matching pictures show the target on the left and my attempted reconstruction on the right. Numbers after a building name are wall directions in degrees when an opening was requested.

**Village** · [reference](../1021_page/village-reference.frworld) · [answer](../1021_page/village-answer.frworld) · views [0](../1021_page/village-test-0.jpg) [1](../1021_page/village-test-1.jpg) [2](../1021_page/village-test-2.jpg) [3](../1021_page/village-test-3.jpg) [4](../1021_page/village-test-4.jpg) [5](../1021_page/village-test-5.jpg) [6](../1021_page/village-test-6.jpg) [7](../1021_page/village-test-7.jpg) [8](../1021_page/village-test-8.jpg) [9](../1021_page/village-test-9.jpg)

| Piece | Kind | Target | Answer | Result |
|---|---|---|---|---|
|building/w5 |walls|boards_upright green|boards_upright green|right|
|building/w15 |walls|brick red|brick red|right|
|building/w11 |walls|sheet blue|sheet blue|right|
|building/w4 |walls|sheet blue|sheet blue|right|
|building/w9 |walls|render_smooth white|render_smooth white|right|
|building/w14 |walls|render_smooth white|—|missed|
|building/w15 |roof|hip|hip|right|
|building/w10 |roof|hip|hip|right|
|building/w4 |roof|hip|hip|right|
|building/w8 |roof|mono|mono|right|
|building/w9 |roof|hip|hip|right|
|building/w14 |roof|mono|mono|right|
|building/w12 |roof_look|sheet white|sheet white|right|
|building/w5 |roof_look|sheet white|sheet white|right|
|building/w8 |roof_look|sheet blue|sheet blue|right|
|building/w7 |roof_look|sheet green|sheet green|right|
|building/w10 |roof_look|sheet white|sheet white|right|
|building/w4 |roof_look|sheet blue|sheet blue|right|
|building/w13 |storeys|3|3|right|
|building/w7 |storeys|1|1|right|
|building/w9 |storeys|3|3|right|
|building/w11 |storeys|1|1|right|
|building/w6 |storeys|3|3|right|
|building/w15 |storeys|3|3|right|
|building/w9 180|windows|WDW|WWWW|wrong|
|building/w11 0|windows|WWWW|WWWW|right|
|tree/n58 |tree|True|—|missed|
|tree/n61 |tree|True|—|missed|
|fence/w17 |fence|True|True|right|
|street/w1 |surface|gravel|gravel|right|
|building/w8 |walls|—|render_smooth white|extra|
|building/w10 |walls|—|render_smooth white|extra|
|building/w5 |storeys|—|1|extra|
|building/w8 |storeys|—|2|extra|

**Town** · [reference](../1021_page/town-reference.frworld) · [answer](../1021_page/town-answer.frworld) · views [0](../1021_page/town-test-0.jpg) [1](../1021_page/town-test-1.jpg) [2](../1021_page/town-test-2.jpg) [3](../1021_page/town-test-3.jpg) [4](../1021_page/town-test-4.jpg) [5](../1021_page/town-test-5.jpg) [6](../1021_page/town-test-6.jpg) [7](../1021_page/town-test-7.jpg) [8](../1021_page/town-test-8.jpg) [9](../1021_page/town-test-9.jpg)

| Piece | Kind | Target | Answer | Result |
|---|---|---|---|---|
|building/w11 |walls|brick red|brick red|right|
|building/w14 |walls|sheet blue|sheet blue|right|
|building/w8 |walls|boards_upright green|boards_upright green|right|
|building/w13 |walls|sheet blue|sheet blue|right|
|building/w10 |walls|brick red|brick red|right|
|building/w18 |walls|boards_upright green|boards_upright green|right|
|building/w12 |roof|gable|gable|right|
|building/w15 |roof|hip|hip|right|
|building/w19 |roof|hip|hip|right|
|building/w13 |roof|hip|hip|right|
|building/w10 |roof|mono|mono|right|
|building/w8 |roof|gable|gable|right|
|building/w14 |roof_look|sheet red|sheet red|right|
|building/w15 |roof_look|sheet green|sheet green|right|
|building/w19 |roof_look|sheet blue|sheet blue|right|
|building/w16 |roof_look|sheet white|sheet white|right|
|building/w18 |roof_look|sheet white|sheet white|right|
|building/w9 |roof_look|sheet green|sheet green|right|
|building/w18 |storeys|1|1|right|
|building/w15 |storeys|1|1|right|
|building/w14 |storeys|3|3|right|
|building/w9 |storeys|2|—|missed|
|building/w13 |storeys|1|1|right|
|building/w19 |storeys|3|3|right|
|building/w17 0|windows|WDW|WDW|right|
|building/w15 0|windows|WDW|WDW|right|
|tree/n74 |tree|True|—|missed|
|tree/n77 |tree|True|—|missed|
|fence/w21 |fence|True|True|right|
|street/w1 |surface|asphalt|asphalt|right|
|building/w15 |walls|—|render_smooth white|extra|
|building/w10 |roof_look|—|sheet blue|extra|
|building/w13 |roof_look|—|sheet blue|extra|
|building/w10 |storeys|—|2|extra|
|building/w11 |storeys|—|2|extra|

**Harbour** · [reference](../1021_page/harbour-reference.frworld) · [answer](../1021_page/harbour-answer.frworld) · views [0](../1021_page/harbour-test-0.jpg) [1](../1021_page/harbour-test-1.jpg) [2](../1021_page/harbour-test-2.jpg) [3](../1021_page/harbour-test-3.jpg) [4](../1021_page/harbour-test-4.jpg) [5](../1021_page/harbour-test-5.jpg) [6](../1021_page/harbour-test-6.jpg) [7](../1021_page/harbour-test-7.jpg) [8](../1021_page/harbour-test-8.jpg) [9](../1021_page/harbour-test-9.jpg)

| Piece | Kind | Target | Answer | Result |
|---|---|---|---|---|
|building/w12 |walls|boards_upright green|boards_upright green|right|
|building/w7 |walls|render_smooth white|render_smooth white|right|
|building/w14 |walls|sheet blue|sheet blue|right|
|building/w16 |walls|boards_upright green|—|missed|
|building/w11 |walls|boards_upright green|boards_upright green|right|
|building/w8 |walls|boards_upright green|boards_upright green|right|
|building/w17 |roof|mono|mono|right|
|building/w14 |roof|gable|gable|right|
|building/w15 |roof|mono|mono|right|
|building/w12 |roof|gable|hip|wrong|
|building/w6 |roof|mono|mono|right|
|building/w7 |roof|gable|gable|right|
|building/w14 |roof_look|sheet blue|sheet blue|right|
|building/w16 |roof_look|sheet blue|sheet blue|right|
|building/w11 |roof_look|sheet blue|sheet blue|right|
|building/w8 |roof_look|sheet blue|sheet blue|right|
|building/w17 |roof_look|sheet white|sheet white|right|
|building/w12 |roof_look|sheet green|sheet green|right|
|building/w11 |storeys|3|3|right|
|building/w14 |storeys|3|3|right|
|building/w13 |storeys|1|1|right|
|building/w17 |storeys|3|3|right|
|building/w9 |storeys|1|1|right|
|building/w6 |storeys|3|3|right|
|building/w15 0|windows|WDW|WDW|right|
|building/w6 180|windows|WDW|WDW|right|
|tree/n66 |tree|True|—|missed|
|tree/n65 |tree|True|—|missed|
|fence/w19 |fence|True|True|right|
|street/w4 |surface|gravel|gravel|right|
|building/w6 |walls|—|render_smooth white|extra|
|building/w9 |walls|—|render_smooth white|extra|
|building/w7 |storeys|—|2|extra|
|building/w12 |storeys|—|3|extra|

**Canal** · [reference](../1021_page/canal-reference.frworld) · [answer](../1021_page/canal-answer.frworld) · views [0](../1021_page/canal-test-0.jpg) [1](../1021_page/canal-test-1.jpg) [2](../1021_page/canal-test-2.jpg) [3](../1021_page/canal-test-3.jpg) [4](../1021_page/canal-test-4.jpg) [5](../1021_page/canal-test-5.jpg) [6](../1021_page/canal-test-6.jpg) [7](../1021_page/canal-test-7.jpg) [8](../1021_page/canal-test-8.jpg) [9](../1021_page/canal-test-9.jpg)

| Piece | Kind | Target | Answer | Result |
|---|---|---|---|---|
|building/w10 |walls|brick red|brick red|right|
|building/w8 |walls|brick red|brick red|right|
|building/w15 |walls|sheet blue|sheet blue|right|
|building/w14 |walls|boards_upright green|boards_upright green|right|
|building/w12 |walls|sheet blue|sheet blue|right|
|building/w7 |walls|render_smooth white|—|missed|
|building/w5 |roof|gable|hip|wrong|
|building/w7 |roof|gable|gable|right|
|building/w14 |roof|gable|gable|right|
|building/w11 |roof|hip|hip|right|
|building/w6 |roof|mono|mono|right|
|building/w8 |roof|gable|gable|right|
|building/w7 |roof_look|sheet red|sheet red|right|
|building/w10 |roof_look|sheet green|sheet green|right|
|building/w16 |roof_look|sheet red|sheet red|right|
|building/w6 |roof_look|sheet red|sheet red|right|
|building/w9 |roof_look|sheet white|sheet white|right|
|building/w5 |roof_look|sheet green|sheet green|right|
|building/w13 |storeys|3|—|missed|
|building/w11 |storeys|3|—|missed|
|building/w9 |storeys|1|1|right|
|building/w10 |storeys|3|3|right|
|building/w5 |storeys|1|—|missed|
|building/w15 |storeys|3|3|right|
|building/w8 180|windows|WDW|WDW|right|
|building/w16 0|windows|WWWW|WWWW|right|
|tree/n62 |tree|True|—|missed|
|tree/n61 |tree|True|—|missed|
|fence/w18 |fence|True|True|right|
|street/w4 |surface|concrete|concrete|right|
|building/w5 |walls|—|brick red|extra|
|building/w7 |storeys|—|1|extra|
|building/w12 |storeys|—|3|extra|

**Farm** · [reference](../1021_page/farm-reference.frworld) · [answer](../1021_page/farm-answer.frworld) · views [0](../1021_page/farm-test-0.jpg) [1](../1021_page/farm-test-1.jpg) [2](../1021_page/farm-test-2.jpg) [3](../1021_page/farm-test-3.jpg) [4](../1021_page/farm-test-4.jpg) [5](../1021_page/farm-test-5.jpg) [6](../1021_page/farm-test-6.jpg) [7](../1021_page/farm-test-7.jpg) [8](../1021_page/farm-test-8.jpg) [9](../1021_page/farm-test-9.jpg)

| Piece | Kind | Target | Answer | Result |
|---|---|---|---|---|
|building/w16 |walls|brick red|—|missed|
|building/w13 |walls|render_smooth white|render_smooth white|right|
|building/w8 |walls|sheet blue|sheet blue|right|
|building/w10 |walls|sheet blue|sheet blue|right|
|building/w11 |walls|sheet blue|sheet blue|right|
|building/w15 |walls|sheet blue|sheet blue|right|
|building/w15 |roof|hip|hip|right|
|building/w16 |roof|mono|mono|right|
|building/w18 |roof|hip|hip|right|
|building/w10 |roof|gable|gable|right|
|building/w9 |roof|hip|hip|right|
|building/w17 |roof|hip|hip|right|
|building/w19 |roof_look|sheet green|sheet green|right|
|building/w8 |roof_look|sheet red|sheet red|right|
|building/w16 |roof_look|sheet white|sheet white|right|
|building/w18 |roof_look|sheet green|sheet green|right|
|building/w13 |roof_look|sheet red|sheet red|right|
|building/w14 |roof_look|sheet white|sheet white|right|
|building/w15 |storeys|2|2|right|
|building/w18 |storeys|2|2|right|
|building/w16 |storeys|1|1|right|
|building/w17 |storeys|2|2|right|
|building/w10 |storeys|3|3|right|
|building/w12 |storeys|2|2|right|
|building/w14 0|windows|WWWW|WWWW|right|
|building/w10 180|windows|WWWW|WWWW|right|
|tree/n75 |tree|True|—|missed|
|tree/n74 |tree|True|—|missed|
|fence/w20 |fence|True|True|right|
|street/w7 |surface|gravel|gravel|right|
|building/w14 |walls|—|render_smooth white|extra|
|building/w18 |walls|—|brick red|extra|

</details>

## Make this place look real

I started each scene again, without the reference edits or any target to match. I already knew the invented layouts from the first trial. I chose one round per place and stopped after inspecting the result. The streets now had recognisable doors, windows and loading bays. Moving the buildings, subdividing the yards or changing the quay would need other tools. This does not measure the value of a second round.

All 129 proposals have reasons in the five **free** lists. They are guesses. **127** had no wait or aside flag. Two farm field requests for mud (17 and 18) stayed unconfirmed. Keep the existing field where the finished paint cannot be verified. No change in the number of world check findings (7, 1, 4, 3, 1 in the order below). Those checks still flag the grid in all five places.

### Blind choices

Amber and Cobalt were fresh AI sessions without the conversation. Each saw the same 50 pairs in a different shuffled order and with independently randomised sides, 400 pixels per image, identified only by number and L/R. They picked the more believable place, ties allowed. **Both picked the edited picture in all 50 pairs.** 10/10 per place for each judge. No losses or ties in this part. Both cited doors, windows and the scale of the buildings. Cobalt called some overhead choices slight.

This is an easy comparison against blank walls. The same model family judged both times, and ten cameras on one street are related observations. This cannot tell us how often it would help a customer, a detailed generator or a finished film. Keep the cards. The matching test shows the danger of guessing extra changes.

<details><summary>Unblinded record of both ballots and the independent colour check</summary>

Each number is the pair on that judge’s sheets. The first letter is the choice, the second is the side with the edit. The last column belongs to the separate matching trial. Click a view for the free pair, original left.

| Place | View | Amber | Cobalt | Error before → answer |
|---|---:|---|---|---:|
|village|[0](../1021_page/village-0.jpg)|32 L/L|35 R/R|5.286 → 0.163|
|village|[1](../1021_page/village-1.jpg)|14 R/R|13 L/L|8.870 → 0.695|
|village|[2](../1021_page/village-2.jpg)|4 R/R|6 L/L|9.189 → 4.818|
|village|[3](../1021_page/village-3.jpg)|47 R/R|7 R/R|5.468 → 1.114|
|village|[4](../1021_page/village-4.jpg)|44 R/R|26 R/R|4.829 → 0.844|
|village|[5](../1021_page/village-5.jpg)|21 R/R|2 L/L|2.618 → 0.011|
|village|[6](../1021_page/village-6.jpg)|37 R/R|37 R/R|5.565 → 0.949|
|village|[7](../1021_page/village-7.jpg)|3 R/R|8 R/R|6.835 → 1.295|
|village|[8](../1021_page/village-8.jpg)|42 R/R|46 L/L|5.448 → 0.139|
|village|[9](../1021_page/village-9.jpg)|22 R/R|32 L/L|5.530 → 0.195|
|town|[0](../1021_page/town-0.jpg)|23 L/L|19 L/L|4.195 → 0.500|
|town|[1](../1021_page/town-1.jpg)|26 L/L|29 R/R|8.512 → 1.154|
|town|[2](../1021_page/town-2.jpg)|31 L/L|5 L/L|3.755 → 5.160|
|town|[3](../1021_page/town-3.jpg)|34 L/L|43 R/R|9.372 → 1.778|
|town|[4](../1021_page/town-4.jpg)|30 R/R|31 L/L|7.898 → 3.622|
|town|[5](../1021_page/town-5.jpg)|13 L/L|38 L/L|4.856 → 0.041|
|town|[6](../1021_page/town-6.jpg)|5 R/R|50 L/L|2.740 → 0.850|
|town|[7](../1021_page/town-7.jpg)|49 L/L|4 R/R|4.963 → 1.081|
|town|[8](../1021_page/town-8.jpg)|11 R/R|34 L/L|2.946 → 0.073|
|town|[9](../1021_page/town-9.jpg)|33 L/L|20 L/L|2.427 → 0.000|
|harbour|[0](../1021_page/harbour-0.jpg)|48 L/L|27 L/L|7.213 → 0.393|
|harbour|[1](../1021_page/harbour-1.jpg)|41 L/L|40 L/L|7.755 → 0.624|
|harbour|[2](../1021_page/harbour-2.jpg)|50 L/L|24 L/L|10.224 → 2.768|
|harbour|[3](../1021_page/harbour-3.jpg)|1 L/L|18 L/L|6.028 → 2.448|
|harbour|[4](../1021_page/harbour-4.jpg)|2 R/R|44 L/L|20.434 → 1.374|
|harbour|[5](../1021_page/harbour-5.jpg)|39 L/L|17 R/R|17.919 → 1.650|
|harbour|[6](../1021_page/harbour-6.jpg)|24 R/R|22 R/R|6.809 → 1.811|
|harbour|[7](../1021_page/harbour-7.jpg)|7 L/L|47 L/L|7.715 → 0.085|
|harbour|[8](../1021_page/harbour-8.jpg)|9 R/R|42 L/L|9.172 → 2.283|
|harbour|[9](../1021_page/harbour-9.jpg)|40 R/R|9 R/R|7.242 → 1.179|
|canal|[0](../1021_page/canal-0.jpg)|35 R/R|39 R/R|7.846 → 1.512|
|canal|[1](../1021_page/canal-1.jpg)|17 L/L|45 L/L|12.307 → 3.132|
|canal|[2](../1021_page/canal-2.jpg)|46 L/L|14 R/R|24.426 → 1.079|
|canal|[3](../1021_page/canal-3.jpg)|28 L/L|12 L/L|29.498 → 2.820|
|canal|[4](../1021_page/canal-4.jpg)|10 L/L|15 L/L|17.105 → 0.000|
|canal|[5](../1021_page/canal-5.jpg)|20 R/R|16 L/L|18.610 → 19.402|
|canal|[6](../1021_page/canal-6.jpg)|43 R/R|23 R/R|5.616 → 5.683|
|canal|[7](../1021_page/canal-7.jpg)|16 R/R|33 L/L|15.143 → 0.000|
|canal|[8](../1021_page/canal-8.jpg)|27 R/R|41 L/L|6.386 → 8.090|
|canal|[9](../1021_page/canal-9.jpg)|19 L/L|48 R/R|9.303 → 0.000|
|farm|[0](../1021_page/farm-0.jpg)|12 L/L|10 L/L|4.927 → 0.079|
|farm|[1](../1021_page/farm-1.jpg)|8 R/R|1 R/R|8.574 → 0.157|
|farm|[2](../1021_page/farm-2.jpg)|36 L/L|30 R/R|18.201 → 1.068|
|farm|[3](../1021_page/farm-3.jpg)|6 L/L|28 R/R|17.359 → 0.989|
|farm|[4](../1021_page/farm-4.jpg)|38 L/L|25 L/L|8.753 → 0.000|
|farm|[5](../1021_page/farm-5.jpg)|18 L/L|49 L/L|4.057 → 0.213|
|farm|[6](../1021_page/farm-6.jpg)|25 L/L|21 L/L|5.762 → 0.000|
|farm|[7](../1021_page/farm-7.jpg)|29 R/R|3 L/L|1.330 → 0.000|
|farm|[8](../1021_page/farm-8.jpg)|15 L/L|11 L/L|2.611 → 0.133|
|farm|[9](../1021_page/farm-9.jpg)|45 R/R|36 L/L|5.934 → 2.225|

</details>

## Needs a tool

A third fresh session saw only the five sets of finished views. Frequency below counts places, once each, even if a defect is visible from every camera. First fix the things a material change cannot solve.

| Places | Evidence from the third reader | Missing control or evidence |
|---|---|---|
| 5/5 | Straight rows and an abrupt edge to the developed land in every plan | Follow irregular parcels, vary building setbacks and orient footprints to the street. Preserve surveyed footprints. These five deliberately simple maps share this bias. |
| 5/5 | Repeated massing and roof outlines, especially in the front views | Vary the footprint or add an adjoining volume. Roof shapes and opening patterns already have tools. |
| 3/5 | The harbour, canal and farm have large uninterrupted aprons in views 0–5 | Divide a yard into surfaces, paths, turning space and loading positions. Today a change covers a whole area. |
| 3/5 | No obvious traffic or people in the town, canal and farm street views | Show and verify placed vehicles or people in the finished view. A prop request can wait in the layer. Check visibility first. |
| 2/5 | Both watersides have little evidence of work at the water's edge | Connect doors and loading space to a working quay, with a way to vary bank and quay geometry. |
| 1/5 | The farm plan has disconnected strips and empty fields | Show which field paint survived fitting. Both attempts to change soil here stayed unconfirmed. |

The large diamond at the village pub may be a simplified tree. Blank window holes, blue space below a projected front and flat light are preview limits. Do not spend a user's edits correcting those. The matching test adds a need in **5/5** places for a way to identify individual trees in a view and distinguish an absent tree from a hidden one.

## Cost of one round

Measured seconds on the shared Linux web machine, four CPU cores, Blender 5.2.3, no GPU. Jobs overlapped. These are elapsed times inside the workbench, including setup, pictures, writing lists and checks but excluding Python imports, AI time and judging. Each round makes **20 pictures at 512 × 512**, ten each way. Text is a reproducible estimate for the owner, counting whitespace-separated words including IDs and JSON in the first compact list and the returned free file. It excludes prompts, tool descriptions, internal reasoning and the audit files.

| Place | Cards | List + reply words | Make | Before | Open and accept | After | Free minutes | Reference / answer minutes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Village |20|305 + 504|42.5|74.2|82.9|55.1|4.25|2.45 / 3.34|
| Old town |30|350 + 657|39.4|10.1|54.9|16.6|2.02|1.03 / 0.81|
| Harbour |23|284 + 533|44.5|29.4|58.8|25.0|2.63|1.16 / 1.41|
| Canal |26|282 + 573|46.9|9.8|41.3|8.5|1.78|0.82 / 1.07|
| Farm |30|291 + 635|37.7|13.3|43.5|14.6|1.82|0.95 / 0.94|

The village missed the two-minute goal. Pictures and checks alone took 129 seconds. For a Claude or ChatGPT plan, budget one request with ten images and the list, then a second look with ten images. **Guess** of 6–10 minutes for the village includes about 2–6 minutes for those two turns. No plan meter or quota percentage was available. The separate reference and answer runs used another 40 pictures per place, including the repeated baseline. The judges reused the results.

## Report · 1 January 2027

- Built on `task/1021c-workbench` from `0e46c9b73` (1021b). Main at `8dfd5e12f` added only documents over the common base. The 1040 brief lives on main, so this is the branch report. The running row was posted by the task list tool.
- **Result** — 129/150 exact matches, 46/50 views closer, four regressions pictured with prevention rules. Without a target both judges preferred 50/50 edited views. Recommend a review step for uncertain heights, walls and vegetation before letting a user accept a batch.
- **Verification** — 15 complete runs in bpy. Checked 429 accepted rows against the submitted lists including reasons and defaults, 300 pictures, fixed cameras and identical starting PNGs. Two waits, zero aside. The initial text-only session refused pictures. Setting picture permission for the empty test project and the session fixed the workbench. A repeat aimed at an existing folder stopped without overwriting it.
- **Local checks** — `tests/test_world_ai.py` and `tests/test_world_finish.py` passed (20). `python3 tools/ci_precheck.py` passed. It could not query GitHub releases and compared with main. The inherited Real place tour and timing notices belong to the starting branch. No new test file. No app, guide, version or release changes. Zero full runs per brief. No queue or merge.
- **People and model** — Codex, GPT-6 family. The brief requested GPT-6.3 Astra · High. The exact picker label and effort were unavailable to verify. High was appropriate for the blind experiment and checking ambiguous results. Amber and Cobalt voted independently, and a third reader identified remaining defects. No agent wrote code and no work was merged from them.

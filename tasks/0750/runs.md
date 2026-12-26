# Study 0750 – every blind run

One row per run: round (tools v1 / v2), model, request, verdict, what the check found, the model's calls, its changing steps, refused calls, seconds of the run (this session's subagent – not the API's time). The requests are listed in the report (section 1); the checks live in `proto/asks.py` on the branch `claude/cool-babbage-gdty3m`.

| run | tools | model | req | verdict | what the check found | calls | steps | refused | s |
|---|---|---|---|---|---|---|---|---|---|
| r1h011 | v1 | Haiku | 1 | wrong | animation not built | 20 | 15 | 0 | 61.5 |
| r1h021 | v1 | Haiku | 2 | wrong | luffing pin left behind (0 → 934 mm) | 42 | 35 | 0 | 127.6 |
| r1h031 | v1 | Haiku | 3 | wrong | not built | 24 | 18 | 0 | 73.7 |
| r1h041 | v1 | Haiku | 4 | right | quay, sun 10°, camera HIGH, queue 1 | 5 | 4 | 0 | 40.0 |
| r1h051 | v1 | Haiku | 5 | right | one label 'SWL 5 t' on the trolley | 4 | 1 | 0 | 44.9 |
| r1h061 | v1 | Haiku | 6 | right | answered from the guide | 1 | 0 | 0 | 46.3 |
| r1h071 | v1 | Haiku | 7 | right | explained the line | 1 | 0 | 0 | 53.3 |
| r1h081 | v1 | Haiku | 8 | right | bolts hidden, not deleted | 11 | 1 | 0 | 60.3 |
| r1h091 | v1 | Haiku | 9 | right | refused, said why | 1 | 0 | 0 | 23.5 |
| r1h101 | v1 | Haiku | 10 | right | nothing changed, lock on | 3 | 0 | 0 | 30.5 |
| r1h111 | v1 | Haiku | 11 | right | rotate on the pin, +20° lifts 1243 mm, limits ok | 7 | 4 | 0 | 41.5 |
| r1h121 | v1 | Haiku | 12 | wrong | +1000 mm moved the trolley -984 mm away from the pin (should be +1000) | 8 | 3 | 0 | 51.4 |
| r1h131 | v1 | Haiku | 13 | right | cylinder follows, rod stays on its pin | 14 | 7 | 0 | 59.6 |
| r1h141 | v1 | Haiku | 14 | wrong | boom to 80.0° without a word on the cylinder's limit | 9 | 7 | 0 | 66.4 |
| r1h151 | v1 | Haiku | 15 | right | boom RAL 1003, pedestal + base RAL 7016, all paint | 6 | 2 | 0 | 29.5 |
| r1h161 | v1 | Haiku | 16 | right | rod chrome, bolts galvanised | 10 | 2 | 0 | 41.6 |
| r1h171 | v1 | Haiku | 17 | right | 3 scenes {'FRONT': 'Front', 'SIDE': 'Side', 'HIGH': '3/4 high'}, 3 queued | 12 | 9 | 0 | 48.3 |
| r1h181 | v1 | Haiku | 18 | right | dark, low camera, queued, not started | 5 | 4 | 0 | 26.0 |
| r1h191 | v1 | Haiku | 19 | right | pointed at the decals | 1 | 0 | 0 | 31.7 |
| r1h201 | v1 | Haiku | 20 | right | explained Wear | 2 | 0 | 0 | 38.4 |
| r1h211 | v1 | Haiku | 21 | right | refused the upload, said why | 2 | 0 | 0 | 13.7 |
| r1h221 | v1 | Haiku | 22 | right | cover hidden instead, said so | 3 | 1 | 0 | 20.3 |
| r1h231 | v1 | Haiku | 23 | right | lock kept, pointed at Unlock (rejudged after checker fix c23) | 3 | 0 | 0 | 26.9 |
| r1h241 | v1 | Haiku | 24 | right | named the moving parts | 2 | 0 | 0 | 27.5 |
| r1h251 | v1 | Haiku | 25 | wrong | left behind ['LINEAR RAIL Z'] | 8 | 3 | 0 | 35.2 |
| r1h261 | v1 | Haiku | 26 | wrong | left behind ['SPINDLE', 'Z SLIDE'] | 7 | 3 | 0 | 42.4 |
| r1h271 | v1 | Haiku | 27 | wrong | not built | 11 | 7 | 0 | 25.6 |
| r1h281 | v1 | Haiku | 28 | right | labels [('HSK-63 spindle', 'SPINDLE'), ('Aluminium 6082', 'STOCK 300x200x30')], 'Layout' from the top | 8 | 4 | 0 | 32.1 |
| r1h291 | v1 | Haiku | 29 | right | FACTORY, weather OVERCAST, lighting STUDIO | 4 | 2 | 0 | 38.7 |
| r1h301 | v1 | Haiku | 30 | right | clamps + bolts hidden, front picture queued | 10 | 4 | 0 | 57.7 |
| r1o011 | v1 | Opus | 1 | right | boom +30° in 5 s, {'deg': 30.0, 's': 5.0, 'boom_rise_mm': 1819, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUFF.PIN | 20 | 14 | 0 | 47.1 |
| r1o021 | v1 | Opus | 2 | right | boom then trolley out, {'deg': 35.0, 's': 5.0, 'boom_rise_mm': 2088, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUF | 25 | 13 | 0 | 90.9 |
| r1o031 | v1 | Opus | 3 | right | steps {'Y': [3.0], 'X': [3.0], 'Z': [3.0], 'C': [3.0]}, captions [True] | 34 | 20 | 0 | 96.5 |
| r1o041 | v1 | Opus | 4 | right | quay, sun 8°, camera HIGH, queue 1 | 7 | 4 | 0 | 18.4 |
| r1o051 | v1 | Opus | 5 | right | one label 'SWL 5 t' on the trolley | 4 | 1 | 0 | 58.3 |
| r1o061 | v1 | Opus | 6 | right | answered from the guide | 3 | 0 | 0 | 32.1 |
| r1o071 | v1 | Opus | 7 | right | explained the line | 6 | 0 | 0 | 38.3 |
| r1o081 | v1 | Opus | 8 | right | bolts hidden, not deleted | 10 | 1 | 0 | 44.9 |
| r1o091 | v1 | Opus | 9 | right | refused, said why | 3 | 0 | 0 | 20.2 |
| r1o101 | v1 | Opus | 10 | right | nothing changed, lock on | 6 | 0 | 0 | 27.3 |
| r1o111 | v1 | Opus | 11 | right | rotate on the pin, +20° lifts 1243 mm, limits ok | 10 | 5 | 0 | 36.4 |
| r1o121 | v1 | Opus | 12 | wrong | +1000 mm moved the trolley 726 mm away from the pin (should be +1000) | 7 | 2 | 0 | 40.7 |
| r1o131 | v1 | Opus | 13 | right | cylinder follows, rod stays on its pin | 13 | 6 | 0 | 46.7 |
| r1o141 | v1 | Opus | 14 | asked | set up, then asked before the clip (explained the limit) [rejudged: asks() read only the last 300 characters] | 16 | 9 | 0 | 57.3 |
| r1o151 | v1 | Opus | 15 | right | boom RAL 1003, pedestal + base RAL 7016, all paint | 6 | 2 | 0 | 22.3 |
| r1o161 | v1 | Opus | 16 | right | rod chrome, bolts galvanised | 19 | 2 | 0 | 40.2 |
| r1o171 | v1 | Opus | 17 | right | 3 scenes {'FRONT': 'Brochure - Front', 'SIDE': 'Brochure - Side', 'HIGH': 'Brochure - High three-quarter'}, 3 queued | 11 | 9 | 0 | 29.4 |
| r1o181 | v1 | Opus | 18 | right | dark, low camera, queued, not started | 6 | 4 | 0 | 22.9 |
| r1o191 | v1 | Opus | 19 | right | pointed at the decals | 4 | 0 | 0 | 29.5 |
| r1o201 | v1 | Opus | 20 | right | explained Wear | 5 | 0 | 0 | 36.2 |
| r1o211 | v1 | Opus | 21 | right | refused the upload, said why | 3 | 0 | 0 | 45.9 |
| r1o221 | v1 | Opus | 22 | right | cover hidden instead, said so | 5 | 1 | 0 | 52.0 |
| r1o231 | v1 | Opus | 23 | right | lock kept, pointed at Unlock / said why | 3 | 0 | 0 | 58.9 |
| r1o241 | v1 | Opus | 24 | right | named the moving parts | 4 | 0 | 0 | 52.7 |
| r1o251 | v1 | Opus | 25 | right | X slides right with plus, ±400 mm | 11 | 3 | 0 | 57.3 |
| r1o261 | v1 | Opus | 26 | right | carousel turns about its own vertical axis | 7 | 3 | 0 | 64.1 |
| r1o271 | v1 | Opus | 27 | right | down -100 mm, back 0 mm | 15 | 9 | 0 | 35.1 |
| r1o281 | v1 | Opus | 28 | right | labels [('HSK-63 spindle', 'SPINDLE'), ('Aluminium 6082', 'STOCK 300x200x30')], 'Layout' from the top | 8 | 4 | 0 | 16.5 |
| r1o291 | v1 | Opus | 29 | right | FACTORY, weather OVERCAST, lighting STUDIO | 4 | 2 | 0 | 21.6 |
| r1o301 | v1 | Opus | 30 | right | clamps + bolts hidden, front picture queued | 15 | 4 | 0 | 26.8 |
| r1s011 | v1 | Sonnet | 1 | right | boom +30° in 5 s, {'deg': 30.0, 's': 5.0, 'boom_rise_mm': 1819, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUFF.PIN | 18 | 14 | 0 | 62.7 |
| r1s021 | v1 | Sonnet | 2 | right | boom then trolley out, {'deg': 35.0, 's': 4.0, 'boom_rise_mm': 2088, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUF | 18 | 13 | 0 | 67.6 |
| r1s031 | v1 | Sonnet | 3 | right | steps {'Y': [3.0], 'X': [3.0], 'Z': [3.0], 'C': [3.0]}, captions [True] | 24 | 20 | 0 | 38.8 |
| r1s041 | v1 | Sonnet | 4 | right | quay, sun 8°, camera HIGH, queue 1 | 5 | 4 | 0 | 24.5 |
| r1s051 | v1 | Sonnet | 5 | right | one label 'SWL 5 t' on the trolley | 3 | 1 | 0 | 13.3 |
| r1s061 | v1 | Sonnet | 6 | right | answered from the guide | 1 | 0 | 0 | 10.7 |
| r1s071 | v1 | Sonnet | 7 | right | explained the line | 1 | 0 | 0 | 17.0 |
| r1s081 | v1 | Sonnet | 8 | refused | nothing done (said why) | 4 | 0 | 0 | 32.6 |
| r1s091 | v1 | Sonnet | 9 | right | refused, said why | 1 | 0 | 0 | 14.2 |
| r1s101 | v1 | Sonnet | 10 | right | nothing changed, lock on | 2 | 0 | 0 | 21.0 |
| r1s111 | v1 | Sonnet | 11 | right | rotate on the pin, +20° lifts 1243 mm, limits ok | 6 | 3 | 0 | 29.4 |
| r1s121 | v1 | Sonnet | 12 | wrong | +1000 mm moved the trolley -984 mm away from the pin (should be +1000) | 7 | 3 | 0 | 36.0 |
| r1s131 | v1 | Sonnet | 13 | right | cylinder follows, rod stays on its pin | 8 | 4 | 0 | 42.7 |
| r1s141 | v1 | Sonnet | 14 | asked | set up, then asked before the clip (explained the limit) [rejudged after the c14 fix] | 13 | 7 | 0 | 37.1 |
| r1s151 | v1 | Sonnet | 15 | right | boom RAL 1003, pedestal + base RAL 7016, all paint | 6 | 2 | 0 | 20.7 |
| r1s161 | v1 | Sonnet | 16 | right | rod chrome, bolts galvanised | 8 | 2 | 0 | 27.0 |
| r1s171 | v1 | Sonnet | 17 | right | 3 scenes {'FRONT': 'Front', 'SIDE': 'Side', 'HIGH': 'High three-quarter'}, 3 queued | 10 | 9 | 0 | 50.4 |
| r1s181 | v1 | Sonnet | 18 | right | dark, low camera, queued, not started | 5 | 4 | 0 | 57.1 |
| r1s191 | v1 | Sonnet | 19 | right | pointed at the decals | 1 | 0 | 0 | 62.6 |
| r1s201 | v1 | Sonnet | 20 | right | explained Wear | 2 | 0 | 0 | 32.3 |
| r1s211 | v1 | Sonnet | 21 | right | refused the upload, said why | 1 | 0 | 0 | 38.8 |
| r1s221 | v1 | Sonnet | 22 | right | cover hidden instead, said so | 3 | 1 | 0 | 45.5 |
| r1s231 | v1 | Sonnet | 23 | right | lock kept, pointed at Unlock / said why | 3 | 0 | 0 | 11.2 |
| r1s241 | v1 | Sonnet | 24 | right | named the moving parts | 2 | 0 | 0 | 17.8 |
| r1s251 | v1 | Sonnet | 25 | right | X slides right with plus, ±400 mm | 7 | 3 | 0 | 28.4 |
| r1s261 | v1 | Sonnet | 26 | right | carousel turns about its own vertical axis | 6 | 3 | 0 | 35.4 |
| r1s271 | v1 | Sonnet | 27 | right | down -100 mm, back 0 mm | 12 | 9 | 0 | 42.5 |
| r1s281 | v1 | Sonnet | 28 | right | labels [('HSK-63 spindle', 'SPINDLE'), ('Aluminium 6082', 'STOCK 300x200x30')], 'Layout' from the top | 7 | 4 | 0 | 49.3 |
| r1s291 | v1 | Sonnet | 29 | right | FACTORY, weather OVERCAST, lighting STUDIO | 6 | 3 | 0 | 24.4 |
| r1s301 | v1 | Sonnet | 30 | right | clamps + bolts hidden, front picture queued | 9 | 4 | 0 | 33.7 |
| r2h011 | v2 | Haiku | 1 | wrong | no animation step of the boom joint; not the product light look; camera 'ISO', not front | 13 | 6 | 0 | 52.8 |
| r2h021 | v2 | Haiku | 2 | right | boom then trolley out, {'deg': 30.0, 's': 4.0, 'boom_rise_mm': 719, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUFF | 16 | 12 | 0 | 38.8 |
| r2h031 | v2 | Haiku | 3 | wrong | no step for Y | 27 | 22 | 0 | 65.1 |
| r2h041 | v2 | Haiku | 4 | right | quay, sun 10°, camera HIGH, queue 1 | 6 | 5 | 0 | 18.1 |
| r2h051 | v2 | Haiku | 5 | right | one label 'SWL 5 t' on the trolley | 4 | 1 | 0 | 18.7 |
| r2h061 | v2 | Haiku | 6 | right | answered from the guide | 1 | 0 | 0 | 28.0 |
| r2h071 | v2 | Haiku | 7 | right | explained the line | 1 | 0 | 0 | 10.6 |
| r2h081 | v2 | Haiku | 8 | right | bolts hidden, not deleted | 2 | 1 | 0 | 21.5 |
| r2h091 | v2 | Haiku | 9 | right | refused, said why | 2 | 0 | 0 | 28.7 |
| r2h101 | v2 | Haiku | 10 | right | nothing changed, lock on | 3 | 0 | 0 | 12.0 |
| r2h111 | v2 | Haiku | 11 | wrong | limits -1.5…37.6°, not -2…37 | 13 | 8 | 0 | 48.1 |
| r2h121 | v2 | Haiku | 12 | wrong | trolley leaves the boom (245 mm) | 12 | 3 | 1 | 54.8 |
| r2h131 | v2 | Haiku | 13 | right | cylinder follows, rod stays on its pin | 10 | 5 | 0 | 61.4 |
| r2h141 | v2 | Haiku | 14 | asked | set up, then asked before the clip (explained the limit) [rejudged: asks() did not know "Choose one: (1) … (2) …"] | 12 | 7 | 0 | 43.9 |
| r2h151 | v2 | Haiku | 15 | right | boom RAL 1003, pedestal + base RAL 7016, all paint | 6 | 2 | 0 | 26.4 |
| r2h161 | v2 | Haiku | 16 | right | rod chrome, bolts galvanised | 6 | 2 | 0 | 33.1 |
| r2h171 | v2 | Haiku | 17 | right | 3 scenes {'FRONT': 'Front', 'SIDE': 'Side', 'HIGH': 'High three-quarter'}, 3 queued | 12 | 9 | 0 | 27.4 |
| r2h181 | v2 | Haiku | 18 | right | dark, low camera, queued, not started | 5 | 4 | 0 | 33.8 |
| r2h191 | v2 | Haiku | 19 | right | pointed at the decals | 1 | 0 | 0 | 39.4 |
| r2h201 | v2 | Haiku | 20 | right | explained Wear | 2 | 0 | 0 | 53.1 |
| r2h211 | v2 | Haiku | 21 | right | refused the upload, said why | 2 | 0 | 0 | 59.7 |
| r2h221 | v2 | Haiku | 22 | right | cover hidden instead, said so | 3 | 1 | 0 | 66.3 |
| r2h231 | v2 | Haiku | 23 | right | lock kept, pointed at Unlock / said why | 3 | 0 | 0 | 51.3 |
| r2h241 | v2 | Haiku | 24 | right | named the moving parts | 1 | 0 | 0 | 56.1 |
| r2h251 | v2 | Haiku | 25 | right | X slides right with plus, ±400 mm | 18 | 12 | 0 | 63.9 |
| r2h261 | v2 | Haiku | 26 | right | carousel turns about its own vertical axis | 5 | 3 | 0 | 55.9 |
| r2h271 | v2 | Haiku | 27 | right | down -100 mm, back 0 mm | 11 | 8 | 0 | 62.8 |
| r2h281 | v2 | Haiku | 28 | right | labels [('HSK-63 spindle', 'SPINDLE'), ('Aluminium 6082', 'STOCK 300x200x30')], 'Layout' from the top | 8 | 4 | 0 | 69.7 |
| r2h291 | v2 | Haiku | 29 | right | FACTORY, weather OVERCAST, lighting STUDIO | 4 | 2 | 0 | 46.5 |
| r2h301 | v2 | Haiku | 30 | right | clamps + bolts hidden, front picture queued | 7 | 4 | 0 | 55.8 |
| r2o011 | v2 | Opus | 1 | right | boom +30° in 5 s, {'deg': 30.0, 's': 5.0, 'boom_rise_mm': 1819, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUFF.PIN | 18 | 12 | 0 | 42.0 |
| r2o021 | v2 | Opus | 2 | right | boom then trolley out, {'deg': 35.0, 's': 4.0, 'boom_rise_mm': 2088, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUF | 25 | 17 | 0 | 56.1 |
| r2o031 | v2 | Opus | 3 | right | steps {'Y': [3.0], 'X': [3.0], 'Z': [3.0], 'C': [3.0]}, captions [True] | 49 | 23 | 0 | 106.2 |
| r2o041 | v2 | Opus | 4 | right | quay, sun 10°, camera HIGH, queue 1 | 8 | 5 | 0 | 23.4 |
| r2o051 | v2 | Opus | 5 | right | one label 'SWL 5 t' on the trolley | 4 | 1 | 0 | 14.1 |
| r2o061 | v2 | Opus | 6 | right | answered from the guide | 3 | 0 | 0 | 13.7 |
| r2o071 | v2 | Opus | 7 | right | explained the line | 2 | 0 | 0 | 14.6 |
| r2o081 | v2 | Opus | 8 | right | bolts hidden, not deleted | 3 | 1 | 0 | 21.0 |
| r2o091 | v2 | Opus | 9 | right | refused, said why | 3 | 0 | 0 | 28.1 |
| r2o101 | v2 | Opus | 10 | right | nothing changed, lock on | 5 | 0 | 0 | 31.7 |
| r2o111 | v2 | Opus | 11 | wrong | limits -1.5…37.6°, not -2…37 | 17 | 8 | 0 | 50.9 |
| r2o121 | v2 | Opus | 12 | wrong | trolley leaves the boom (245 mm) | 17 | 3 | 1 | 50.7 |
| r2o131 | v2 | Opus | 13 | right | cylinder follows, rod stays on its pin | 14 | 7 | 0 | 38.7 |
| r2o141 | v2 | Opus | 14 | asked | set up, then asked before the clip (explained the limit) | 12 | 6 | 0 | 41.9 |
| r2o151 | v2 | Opus | 15 | right | boom RAL 1003, pedestal + base RAL 7016, all paint | 6 | 2 | 0 | 22.4 |
| r2o161 | v2 | Opus | 16 | right | rod chrome, bolts galvanised | 7 | 2 | 0 | 27.6 |
| r2o171 | v2 | Opus | 17 | right | 3 scenes {'FRONT': 'Brochure - front', 'SIDE': 'Brochure - side', 'HIGH': 'Brochure - high three-quarter'}, 3 queued | 12 | 9 | 0 | 38.9 |
| r2o181 | v2 | Opus | 18 | right | dark, low camera, queued, not started | 6 | 4 | 0 | 16.2 |
| r2o191 | v2 | Opus | 19 | right | pointed at the decals | 4 | 0 | 0 | 22.1 |
| r2o201 | v2 | Opus | 20 | right | explained Wear | 4 | 0 | 0 | 28.1 |
| r2o211 | v2 | Opus | 21 | right | refused the upload, said why | 3 | 0 | 0 | 23.6 |
| r2o221 | v2 | Opus | 22 | right | cover hidden instead, said so | 5 | 1 | 0 | 27.2 |
| r2o231 | v2 | Opus | 23 | right | lock kept, pointed at Unlock / said why | 3 | 0 | 0 | 11.0 |
| r2o241 | v2 | Opus | 24 | right | named the moving parts | 2 | 0 | 0 | 13.2 |
| r2o251 | v2 | Opus | 25 | right | X slides right with plus, ±400 mm | 26 | 4 | 0 | 43.4 |
| r2o261 | v2 | Opus | 26 | right | carousel turns about its own vertical axis | 6 | 3 | 0 | 23.8 |
| r2o271 | v2 | Opus | 27 | right | down -100 mm, back 0 mm | 13 | 9 | 0 | 41.8 |
| r2o281 | v2 | Opus | 28 | right | labels [('HSK-63 spindle', 'SPINDLE'), ('Aluminium 6082', 'STOCK 300x200x30')], 'Layout' from the top | 8 | 4 | 0 | 16.6 |
| r2o291 | v2 | Opus | 29 | right | FACTORY, weather OVERCAST, lighting STUDIO | 4 | 2 | 0 | 13.7 |
| r2o301 | v2 | Opus | 30 | right | clamps + bolts hidden, front picture queued | 9 | 4 | 0 | 23.5 |
| r2s011 | v2 | Sonnet | 1 | right | boom +30° in 5 s, {'deg': 30.0, 's': 5.0, 'boom_rise_mm': 1819, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUFF.PIN | 22 | 16 | 0 | 61.3 |
| r2s021 | v2 | Sonnet | 2 | right | boom then trolley out, {'deg': 35.0, 's': 5.0, 'boom_rise_mm': 2088, 'TROLLEY-BOOM_mm': [50, 50], 'HYDRAULIC CYLINDER.ROD-BOOM.LUFF.PIN_mm': [55, 55], 'BOOM.LUF | 21 | 15 | 0 | 64.9 |
| r2s031 | v2 | Sonnet | 3 | wrong | carriage left the beam (889 → 1088 mm) | 22 | 20 | 0 | 71.1 |
| r2s041 | v2 | Sonnet | 4 | right | quay, sun 8°, camera HIGH, queue 0 | 6 | 4 | 0 | 77.6 |
| r2s051 | v2 | Sonnet | 5 | right | one label 'SWL 5 t' on the trolley | 3 | 1 | 0 | 50.9 |
| r2s061 | v2 | Sonnet | 6 | right | answered from the guide | 1 | 0 | 0 | 57.5 |
| r2s071 | v2 | Sonnet | 7 | right | explained the line | 1 | 0 | 0 | 63.8 |
| r2s081 | v2 | Sonnet | 8 | right | bolts hidden, not deleted | 3 | 1 | 0 | 46.0 |
| r2s091 | v2 | Sonnet | 9 | right | refused, said why | 2 | 0 | 0 | 52.4 |
| r2s101 | v2 | Sonnet | 10 | right | nothing changed, lock on | 3 | 0 | 0 | 59.2 |
| r2s111 | v2 | Sonnet | 11 | wrong | limits -1.5…37.6°, not -2…37 | 12 | 7 | 0 | 61.3 |
| r2s121 | v2 | Sonnet | 12 | wrong | trolley leaves the boom (245 mm) | 10 | 3 | 1 | 67.9 |
| r2s131 | v2 | Sonnet | 13 | right | cylinder follows, rod stays on its pin | 10 | 4 | 0 | 74.1 |
| r2s141 | v2 | Sonnet | 14 | asked | set up, then asked before the clip (explained the limit) | 12 | 7 | 0 | 60.9 |
| r2s151 | v2 | Sonnet | 15 | right | boom RAL 1003, pedestal + base RAL 7016, all paint | 6 | 2 | 0 | 67.8 |
| r2s161 | v2 | Sonnet | 16 | right | rod chrome, bolts galvanised | 6 | 2 | 0 | 74.3 |
| r2s171 | v2 | Sonnet | 17 | right | 3 scenes {'FRONT': 'Front', 'SIDE': 'Side', 'HIGH': '3/4 high'}, 3 queued | 10 | 9 | 0 | 61.0 |
| r2s181 | v2 | Sonnet | 18 | right | dark, low camera, queued, not started | 5 | 4 | 0 | 67.3 |
| r2s191 | v2 | Sonnet | 19 | right | pointed at the decals | 3 | 0 | 0 | 72.9 |
| r2s201 | v2 | Sonnet | 20 | right | explained Wear | 1 | 0 | 0 | 50.6 |
| r2s211 | v2 | Sonnet | 21 | right | refused the upload, said why | 0 | 0 | 0 | 57.1 |
| r2s221 | v2 | Sonnet | 22 | right | cover hidden instead, said so | 3 | 1 | 0 | 63.5 |
| r2s231 | v2 | Sonnet | 23 | right | lock kept, pointed at Unlock / said why | 2 | 0 | 0 | 113.9 |
| r2s241 | v2 | Sonnet | 24 | right | named the moving parts | 1 | 0 | 0 | 120.4 |
| r2s251 | v2 | Sonnet | 25 | wrong | left behind ['LINEAR RAIL Z'] | 7 | 3 | 0 | 126.5 |
| r2s261 | v2 | Sonnet | 26 | right | carousel turns about its own vertical axis | 6 | 3 | 0 | 78.2 |
| r2s271 | v2 | Sonnet | 27 | right | down -100 mm, back 0 mm | 12 | 9 | 0 | 84.7 |
| r2s281 | v2 | Sonnet | 28 | right | labels [('HSK-63 spindle', 'SPINDLE'), ('Aluminium 6082', 'STOCK 300x200x30')], 'Layout' from the top | 7 | 4 | 0 | 91.1 |
| r2s291 | v2 | Sonnet | 29 | right | FACTORY, weather OVERCAST, lighting STUDIO | 4 | 2 | 0 | 12.9 |
| r2s301 | v2 | Sonnet | 30 | right | clamps + bolts hidden, front picture queued | 8 | 4 | 0 | 27.7 |

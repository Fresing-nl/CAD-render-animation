# Review of task 0863f – The Netherlands in detail (second AI, GPT-6, 30 Dec 2026)

**Verdict so far** — faults. Wait before the PC trial. Compared 8eab80d24 with 0863c f3de48ce5.

## What stops the five steps

- **Step 5 can look like a failed photo even when it worked.** In a fresh Solid view, look down from above 120 m. The maker keeps Solid (`blender/maker_window.py:247`). Only the material shader displays the photo (`place_photo.py:108–137`). Moving up in Solid will never show it. The page (`tasks/0863f/index.html:70`) misses the switch to a rendered view and the two heights to try.
- **Step 3 depends on settings and gives the wrong retry button.** I entered the printed coordinates and both 600 m dimensions in Blender 5.2.3. The tick starts off. With it on I got three Netherlands rows in the question, but with online access off the page hides them and Yes, fetch it. It offers Allow online access. After consent it offers Get the map, or Get what is missing with a partial folder. Refuse just the roofs. The message says “Get it again” (`blender/place_fetch.py:452–453`), a button only drawn for a complete set or when offline (`ui_real_place.py:106–139`). The author's test at `tests/test_place_fetch.py:839` requires those misleading words.

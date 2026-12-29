<a id="fade"></a>
### Fade a housing away (or to X-ray)

<img class="panel" src="img/panel_6_fade.png" alt="A Fade out step on the cover with Fade to X-ray ticked">

The most common shot in a machine video: the housing fades away to show the mechanism working inside, then comes
back.

1. Select the housing (a subassembly or a part) in the view or in 2 Structure.
2. Add a step **Fade out subassembly** (**+** next to the steps). It takes the selected subassembly and lasts
   1 second. Set the times beside **Starts** and **Lasts**, then choose the **Motion**.
3. **Stop at**: how much stays visible at the end. 0 % = gone: the parts are hidden from the end of the step
   on, so they cost no render time and cast no shadow any more. 20 % = a faint ghost stays.
4. Or tick **Fade to X-ray**: the parts turn see-through with glowing edges in the **X-ray colour** (light blue
   by default) instead of vanishing; **Strength** sets how strongly.
5. To bring it back later, add **Fade in subassembly**. Use **Start at** 0% for a hidden part, or tick
   **Fade in from X-ray** to bring it back from X-ray.
6. **Build & play**. The fade shows in the rendered view (Z > Rendered), in pictures and in videos, in both
   Cycles and EEVEE. The grey solid view does not show see-through parts.

Each part fades on its own: other parts with the same material stay as they are. Logos and stickers on a part
fade with it. A fading frame renders about as fast as the same frame without the fade.


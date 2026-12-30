<a id="light"></a>
### Light

<img class="panel" src="img/light_panel.png" alt="The Light section of 5 Scene & Render: Light, Turn light, Brightness, Exposure, Floor, Gap">

Open **5 Scene & Render** and find **Light** below **Background & surroundings**.

- The **Light** list appears with a solid colour, a transparent background, a standard hall or an exhibition stand: **Product
  studio**, **White studio**, **Dark studio**, **Soft studio** (the soft studio light of earlier versions; old
  projects keep it), **360° photo** or **Sky**. A 360° photo background gives its own light; Sky, offshore and the
  workshop with overhead crane are lit by the sky.
- When the sky gives the light, choose **Sun** or **Overcast** under **Weather**. With **Sun**, a low **Sun height**
  gives long shadows and warm light. When **Weather & time** sets the sky, change the sun there.
- **Turn light** (or **Turn sun**, **Turn photo**) turns the light around the machine. **Brightness**
  and **Exposure** make the picture lighter or darker.
- A new project starts with the **Product studio**: its main light comes from the camera's side. Under a sunny
  **Sky**, on the sea, the deck and the quay its **Exposure** starts at −1, so the sun does not wash the paint out. An
  Exposure you set yourself stays.
- The line under them says it in words, for example "Main light from the front left, high · normal
  brightness". Front is where the **Front** camera looks from.
- **Floor** (studio backgrounds only): **None** (the model floats), **Shadow only** (an invisible
  floor that only shows shadows: the usual choice) or **Visible floor**. Tick **Own colour** to show the **Floor colour** picker. **Gap** moves the floor a little
  away from the model.
  The floor is placed once under the model's lowest point. A picture sits under the model as it is shown; a **video**
  keeps the floor of its first frame, so a part that swings below it is cut by the floor in every frame. A picture
  of one frame of a built animation (**Current view** in the render queue) uses the video's floor too, so it looks
  exactly like that frame of the video.

<a id="true-colours"></a>
#### Use the new colours

The tick **Use the new colours**, under Exposure, makes paint come out in its own colour: the yellow of your CAD file is
that yellow in the picture. A new project has it on. Without it strong colours come out paler, as in earlier versions.

A project you made before keeps its colours, its light and its Exposure: it looks exactly as it did. Tick **Use the new
colours** to change it; untick it and the old ones are back. For the new light too, pick **Product studio** at Light.

It holds for everything the project shows: Render image, the Live preview, the render queue, videos, Quick look in
Material preview and the 3D page. The small pictures of the ready-made materials always show the new colours. Lamps
much brighter than the rest of the picture still go towards white, as on a photo.

Render time, measured on a slow 2-core test machine without a graphics card: the 360° photo and
the offshore surroundings take about as long as the studio; the halls 1.4 to 2.8 times as long.


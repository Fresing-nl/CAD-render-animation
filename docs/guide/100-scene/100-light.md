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
- The line under them says it in words, for example "Main light from the front left, high · normal
  brightness". Front is where the **Front** camera looks from.
- **Floor** (studio backgrounds only): **None** (the model floats), **Shadow only** (an invisible
  floor that only shows shadows: the usual choice) or **Visible floor**. Tick **Own colour** to show the **Floor colour** picker. **Gap** moves the floor a little
  away from the model.
  The floor is placed once under the model's lowest point. A picture sits under the model as it is shown; a **video**
  keeps the floor of its first frame, so a part that swings below it is cut by the floor in every frame. A picture
  of one frame of a built animation (**Current view** in the render queue) uses the video's floor too, so it looks
  exactly like that frame of the video.

Render time, measured on a slow 2-core test machine without a graphics card: the 360° photo and
the offshore surroundings take about as long as the studio; the halls 1.4 to 2.8 times as long.


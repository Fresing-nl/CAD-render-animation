<a id="render-server"></a>
### Render on a server of your own

A **render server** is a second computer of your own with one or more graphics cards. It renders for this PC: your PC stays
free, and a film is shared over all the cards of the server. Without one nothing changes: everything renders on this PC.

<img class="panel" src="img/settings_render_server.png" alt="Fresing Settings, tab General: Render server with Address, Key, Test the connection, Remove and what the server answered">
<img class="panel" src="img/panel_7_queue_server.png" alt="7 Render queue with a render server set up: Render on This PC or The server, and how much goes there">

**Set it up once on each PC.** You need the server's **address** and **your own key**; whoever set up the server gives you both.

1. Open Fresing > **Settings** > **General** and go down to **Render server**.
2. Type the **Address**. Paste your **Key**.
3. Click **Save and test the connection**. After a few seconds it says how many graphics cards the server has, how much
   space is free and whether it has **your version of the app**. If not, it says in words what is wrong.

The key is saved on this PC and **never shown again**. A new key: paste it and test again. **Remove** deletes the address and
the key on this PC; everything renders here again.

**Render there.** With a server set up, **7 Render queue** has the row **Render on: This PC · The server**. Pick
**The server** and press **Start queue** as always. **Render animation**, **Time test** and **Render again** go there too.

- **What goes there:** the projects of the waiting jobs and the files they use (textures, 360° photos, logo, music). A
  line above **Start queue** says how much at most; what the server already has is not sent again.
- **What is deleted there:** a render as soon as everything is back on this PC, the project's files 7 days after their last
  use. Tick **Delete it there at once when it is done** to delete those at once too; the next render then sends everything again.
- **While it renders** the list, the bar and the buttons are the same as for a render on this PC. The job's box also says how much
  is sent and which card has made how many frames. Every finished frame comes to this PC at once, into the usual folder.
- **Stop after this frame**: every card finishes its frame, and those frames still come back. **Stop now**: the frames being
  made are lost. In both cases the frames that are here stay, and **Render again** goes on from there.
- **You may close the app or switch this PC off:** the server goes on. The frames come when the app is open again.
- **The server is away** (switched off, no network): the job says since when it does not answer and keeps trying. It goes on by itself.
- **When done > Sleep** or **Shut down** does not count here: this PC does not sleep or shut down by itself after a render on
  the server. The [graphics card's limits](#render-pace) of this PC do not count on the server either.

**When the server does not take a job**, the job's box says why, with the button **Render it on this PC**: it renders that one
job here and leaves **Render on** as it is. The server refuses a project with parts linked from another Blender file, with water
or smoke baked by Blender's own tools, or one that runs its own Python scripts.

**A job you added before the server was set up** cannot go there yet, because the app does not know which files it uses. Its box says
so: **Open its project** opens it. Then add the job again.

**Is it safe?** The app sends only to an address in your own network or VPN; a public address is refused. The app does not
encrypt the connection itself: use a VPN between the two when others can listen in on the network.

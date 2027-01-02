<a id="how-do-i"></a>
## How do I …? – quick answers for Sales, Engineers and Animators

You know what you want to make, not which section to open. Find your question, follow the few steps, and use the link
at the end to read the whole section. If a button is missing, choose **All functions** in **Workspace** on the
left of the view. Start from a project that has a model in it
([Your first render](#first-render) if you have not imported one yet). Press **Ctrl+K** (or **/**) to search the whole
guide with your own words.

The three groups: [Sales](#how-sales) (pictures, videos and pages for a customer), [Engineers](#how-engineers)
(joints, cylinders, exploded views, checks and lifting) and [Animators](#how-animators) (videos, cameras, labels and
the render queue). **Learning by doing?** The lessons on the sample projects are in [Learn](#learn): **Fresing >
Learn…**, then **Show me** or **Build it yourself**.

<a id="how-sales"></a>
### Sales – pictures, videos and pages for a customer

<a id="how-picture-for-quote"></a>
#### How do I make a good picture for a quote?

1. In **5 Scene & Render**, click a **Light look** – **Product studio** or **White, endless** suit a quote.
2. Under **Camera**, click a view: **3/4 hero, low** makes the machine look big. Turn the view and click **Where I look
   now** if none fits.
3. Under **Image size & render**: **Format** **Presentation 16:9**, **Size** **HD (1080p)**, **Quality** **Final**.
4. Click **Render image**. It is saved by itself; **Open** and **Show in folder** appear under the button.

Next: the lesson **Render a picture** in [Learn](#learn). More: [Light look](#light-look), [Camera](#camera),
[Image size & render](#image-size).

<a id="how-customer-colour"></a>
#### How do I paint the machine in the customer's colour?

1. In **3 Looks**, click the material group in the list (the colour of a painted frame, say).
2. Choose a paint as **Material** and type the **Colour**: a RAL code (RAL 5010) or a hex code (#13447C).
3. The view shows it at once; switch **Live preview** on (top left) to see the real material.
4. To keep the colours for later, click **+** under **Paint schemes & templates** and type a name ("Customer blue").
   **Use** brings a scheme back.

More: [3 Looks](#looks), [Paint schemes & templates](#schemes), [The Assets window](#material-picker).

<a id="how-customer-logo"></a>
#### How do I put the customer's logo on the machine?

1. In **3 Looks > Logos & stickers**, pick **Picture** and choose the logo file (a PNG with a see-through
   background looks best).
2. Click **Add decal…**, then click the spot on the machine where its centre goes. It lies flat on the face and
   wraps round a round one.
3. Drag it with **Move with the mouse**, or use **Fit to face** and **Upright**.
4. For the logo in the corner of every picture and video, use the [Brand kit & logo](#brand-kit) in 6 Animation.

More: [Logos & stickers](#decals).

<a id="how-turntable-for-client"></a>
#### How do I make a turntable video for a client?

1. Show the machine the way it should look: light look, background, paint colours.
2. In **5 Scene & Render > Turntable video**: set **Length (s)** (10 s is a good start), **Camera height** and
   **Quality** – try **Fast preview (EEVEE)** first.
3. Click **Make turntable video**. It goes into **7 Render queue** and starts; keep working.
4. Click **Time test: Turntable** first if you want to know how long the whole video will take.
5. The finished MP4 is in the "… – for the customer" folder next to the project ([Where outputs go](#for-the-customer)).

The video loops, so it can play on repeat on a screen or a website. More: [Turntable video](#turntable).

<a id="how-web-page-for-customer"></a>
#### How do I give a customer a 3D page he can turn himself?

1. Show the machine as it should look (hide what the customer should not see in 2 Structure).
2. In **5 Scene & Render > Web 3D model**, choose a **Texture size** (**1024** suits most screens) and leave **Hide part
   names** on, so your part numbers stay private.
3. Click **Export…**, choose a file name and save. **Open page** shows the result in your browser.
4. Send the `.html` file, or the `.zip` if the app packed the page. Double-click the unpacked page to open it.
   Drag to turn the model and scroll to zoom.

More: [Web 3D model](#web3d).

<a id="how-brochure-picture"></a>
#### How do I make a brochure picture with a nice sky?

1. Choose **Background & surroundings** first. For print, choose **Brochure A4** under **Format**.
2. Select the machine you want, or clear the selection to show all machines. Under **Light look**, choose
   **Morning mist**, **Night in the park**, **Clear noon** or **Overcast studio**.
3. Check the camera view. A workshop you built stays in place. If a wall or roof blocks the view, select a smaller
   subject and press the brochure button again, or move the camera inside.
4. When the view is clear, render with **Make > Picture** (or F12).

More: [Brochure picture](#brochure), [Background & surroundings](#surroundings), [Image size & render](#image-size).

<a id="how-email-clip"></a>
#### How do I send a short video by e-mail?

1. Open **Make > Animation** and click **Short clip for e-mail**.
2. When the project has a film, answer the one question: **Turn round the model** or **Start of my film**.
3. Read the title and contact line above **Start**. The title can come from the project file name. If the words
   are private, cancel. You can set a film title in **6 Animation** and choose **Start of my film**. Change the
   contact line in **Brand kit & logo**.
4. Press **Start** to render in the background. If a clip is waiting, select its row in **7 Render queue** to
   check the words. Pressing **Short clip for e-mail** again leaves the waiting clip and your edits alone.
5. Check the MP4 in the Renders folder, including its file name, before sending it.

More: [Short clip for e-mail](#email-clip).

<a id="how-every-colour-overnight"></a>
#### How do I render the machine in every colour option overnight?

1. In **3 Looks > Paint schemes & templates** save one scheme per colour option (**+**).
2. In **7 Render queue**, open the fold **Every paint scheme** and tick the schemes (**All** ticks them all).
3. Click **Current view** for a picture or **Animation** for the animation selected in 6 Animation. The queue gets one
   job per scheme.
4. Click **Start queue**, or **Start later** to start at night (the PC must stay on).

More: [7 Render queue](#queue), [Paint schemes & templates](#schemes).

<a id="how-draft-watermark"></a>
#### How do I mark and send a draft picture or video?

1. In **6 Animation > Watermark**, pick **DRAFT** or **CONFIDENTIAL** (or your logo) and set **Size** and
   **See-through**.
2. Switch **Watermark on the next renders** on.
3. Render the picture or video as usual. Open the finished file to check the mark, then send that file as your draft.
4. Switch it off again and render once more for the clean final.

Send the marked draft to your customer for review. People can still copy a watermarked file.

More: [Watermark](#watermark).

<a id="how-lock-for-customer"></a>
#### How do I let a customer look at the project without changing anything?

1. Pick **Client view** in **Workspace** on the left of the view.
2. Press **File > Save** so the project opens in Client view next time. The customer can turn the view, switch
   saved scenes, render and measure.
3. To edit again, choose **Fresing > Unlock…**, then **Leave it**.

More: [Client view](#client-view), [Workspaces](#workspaces).

<a id="how-engineers"></a>
### Engineers – joints, exploded views, checks and lifting

<a id="how-move-a-part"></a>
#### How do I make a part move – a boom, a trolley?

1. In **2 Structure**, click what should move (with **Pick** on **Sub**, one click takes the whole subassembly).
2. In **4 Motion**, click **Add rotate joint** (a boom on its pin) or **Add slide joint** (a trolley).
3. Click the pivot on the model: a hole or shaft, or a flat face. The face lights up first, so you see what you
   would take.
4. Drag the slider in the joint list. **0** is the position in the CAD file; **CAD (0)** jumps back to it.

Next: the lesson **Crane** in [Learn](#learn). More: [4 Motion](#motion).

<a id="how-hydraulic-cylinder"></a>
#### How do I add a hydraulic cylinder that lifts an arm?

1. Make the joint for the arm first (**Add rotate joint**, on the arm's pivot).
2. In **4 Motion > Cylinders**, click the barrel and press **Add selected** under **Barrel**; click the rod and press
   **Add selected** under **Rod**.
3. Press **Add cylinder**, click the barrel's pin, then the rod's pin.
4. Move the arm and the cylinder goes along. Or press **Drives the arm** and set the **Stroke**: the arm turns to match.

More: [Cylinders](#cylinders).

<a id="how-scissor-lift"></a>
#### How do I animate a scissor lift or a four-bar linkage?

1. In **4 Motion > Mechanisms**, pick the **Type**: **Scissor lift**, **Four-bar or parallel arm**, **Slider-crank**
   or **Other linkage**.
2. Click the frame it stands on and press **Base**.
3. Select every moving link (Shift+click) and press **Add mechanism**. The pins are found by themselves.
4. Drag **Height** (scissor lift) or **Drive angle**: every other link follows, without flipping over.

More: [Mechanisms](#mechanisms).

<a id="how-exploded-view"></a>
#### How do I make an exploded view?

1. Open **Fresing > Exploded views…**.
2. Click **Explode**: every subassembly and part is pulled out in one click. Pick a **Kind** (**By assembly level**,
   **Along the stack**, **Radial**, **Realistic take-apart** …) and set **Spread**.
3. Click a part in the 3D view and drag it to where you want it, or type **X mm**, **Y mm**, **Z mm**.
4. **Shown** slides between the CAD places (0 %) and the exploded view (100 %). Tick **Trail lines** for the look of
   an assembly drawing.
5. Render a picture of it, or play it in a video with a step **Explode to view**.

More: [Exploded views](#exploded-views), [Poses & exploded views](#poses).

<a id="how-clash-check"></a>
#### How do I check that parts do not run into each other?

1. Make the motion and **Build & play** it (the left panel). The check works on the built animation.
2. In **6 Animation > Clash check**, click **Check for clashes**. **Cancel** (or Esc) stops it.
3. The list shows the two parts, the frames and how deep they go into each other. The header says "3 clashes" or
   "no clashes".
4. Click a row: the time line jumps to the worst moment and both parts turn red in the view. **No red** takes the
   colour off.

More: [Clash check](#clash).

<a id="how-lifting-plan"></a>
#### How do I make a lifting plan?

1. Open **8 Lifting plan** (the workspace **Lifting plans** shows it). The first time, click **Start the Lifting plan…** and
   **I understand**.
2. Under **Equipment**, pick a crane from the library and click **Place …**; click on the ground where it stands.
3. Under **Load**, select the parts to lift and click **Use selected parts** (or **Box…** and type the size and mass).
4. Click **Hook to here**: the crane slews, luffs and telescopes to the load and shows its crane use at that radius.
5. Under **Plan and drawings**, **Plan sheet (PDF)…** writes the lift plan.

The app checks the plan against the data entered in it only: a competent person must approve it. More: [8 Lifting
plan](#lifting), [Equipment](#lifting-place), [Load](#lifting-load), [Plan and drawings](#lifting-plan).

<a id="how-new-revision"></a>
#### How do I update the model to a new CAD revision and keep my work?

1. In **1 Import**, click **Update to new revision…** under the model's name and pick the new STEP file. If
   **Import settings** opens, check the saved choices and click **Continue**.
2. If the window **What the update would lose** opens: pick which new part each old one is now, then **Update** (or
   **Cancel**: nothing changes).
3. Wait for the report: only the changed parts are read again.
4. Check **Parts** for new or missing parts. Under **Motion**, check **Lost** and **Look at this** before
   playing. Use **Pick axis for** to set a doubtful joint again. **Last model update** opens the report again.
5. **Select new parts** selects the new ones, so you can give them a material.

More: [Update to a new revision](#update-model).

<a id="how-see-inside"></a>
#### How do I show the inside of a machine?

1. In **3 Looks > Slice**, choose **Plane** or **Box**.
2. Select a subassembly and click **Add slice: the selected** (or **This group**, or **Whole model**). The cut faces
   are filled with a red cap colour, as on a section drawing.
3. To see through a part instead, use **X-ray look**: select the part and click **X-ray the selected**.
4. In a video, a housing that fades away is a step **Fade out subassembly**.

More: [Slice](#slice), [X-ray look](#xray), [Fade a housing away](#fade).

<a id="how-measure"></a>
#### How do I measure a distance or a hole's diameter?

1. Open **Measure** on the top bar (right of Lead motions), or press **M** with the mouse over the 3D view.
2. Pick the kind: **Measure**, **Distance**, **Edge length**, **Face to face**, **Angle**, **Radius / diameter** or
   **Point to axis**.
3. Click on the model. The face under the mouse lights up and the click jumps to corners, edge middles and centres.
4. The value stays as a label in the view. The copy button puts it on the clipboard; **Clear all** removes the labels.

More: [Measure in the 3D view](#measure).

<a id="how-hide-parts"></a>
#### How do I hide the parts I do not want to see?

1. In **2 Structure**, click the part or subassembly (or type part of its name in **Find in the tree**).
2. Click **Hide**, or the eye in its row. **Show only** hides everything else; **Show all** brings everything back.
3. To keep a set of hidden parts, click **+** under **Visibility sets** and type a name; **Use** restores it.
4. If the animation was already built, click **Build & play** again to use the new visibility.

More: [2 Structure](#structure), [Visibility sets](#visibility).

<a id="how-hose"></a>
#### How do I add a hose that follows the motion?

1. In **4 Motion > Hoses and drag chains**, press **Draw hose** (or **Draw cable**).
2. Click the fitting at end A, then the clips it runs through, then the fitting at end B, then press **Enter**.
3. The hose appears in the list and follows the joints. Give the joints their **Limits** and press **Length as drawn**
   so its length covers the whole travel.

More: [Draw a hose](#draw-hose), [Hoses and drag chains](#hoses).

<a id="how-animators"></a>
### Animators – videos, cameras, labels and the render queue

<a id="how-first-animation"></a>
#### How do I make my first animation?

1. Make the joints in **4 Motion** and add a camera in **5 Scene & Render**. To start with a particular pose,
   camera and look together, click **+** in **Saved scenes** to save a start scene.
2. In **6 Animation**, click **+** next to the animation list and give it a name.
3. Click **+** next to the list of steps and pick a **Move joint** step: set **To**, **Starts**, **Lasts** and
   **Motion** (**Smooth** is a good start).
4. Add more steps; a new one starts after the one above it. Steps that overlap in time play together.
5. Click **Build & play** (left panel). Change a step and build again.

Next: the lesson **Animate a camera** in [Learn](#learn). More: [6 Animation](#animation).

<a id="how-product-video"></a>
#### How do I get a first complete film in one click?

1. Open the fold **Product video settings** at the top of **6 Animation**.
2. Pick the **Length** (20, 30, 60 or 90 seconds), what to **Take apart** and how many **Motions to show**.
3. Fill the **Brand kit & logo** if you want your title card, end card and logo.
4. Click **Make a product video**. The new animation **Product video** is an ordinary animation: change any step.
5. Click **Time test: Product video** to know the render time, then **Build & play** to watch it. To render, use **Make > Animation > Render animation** or add it to the [render queue](#queue).

More: [Make a product video](#product-video), [Brand kit & logo](#brand-kit).

<a id="how-labels"></a>
#### How do I add labels with a line to a part?

1. In **6 Animation > Labels**, press **Add a label** and click the spot on the machine.
2. Type the words in **Words**. The box places itself beside the machine, never on top of another label.
3. To show it only for a while, pick an animation step under **Only during**.
4. Tick **Show in the camera view** to see the labels as the video will have them.

When the part moves, the line follows it. More: [Labels](#labels).

<a id="how-camera-move"></a>
#### How do I make the camera fly through the scene?

1. Save a few cameras in **5 Scene & Render > Camera** (a camera button, or **Where I look now**).
2. In **6 Animation**, add a **Camera** step and pick **Fly a path**.
3. Click **Make path from saved cameras**, or fly the view to a spot and click **Add this view**, spot by spot.
4. Tick **Closed loop** for a camera that goes round and round. **Edit in the view** lets you drag the points.
5. **Build & play** to see it.

Quicker: a [ready-made move](#camera-moves) (Orbit, Push in, Crane up …) fits itself to the machine. For a camera that stays on a moving part use **Ride along**; to keep a part in the middle use **Watch part**. More:
[Camera that rides along, flies a path or watches a part](#camera-path).

<a id="how-fade-cover"></a>
#### How do I fade a cover away to show what moves inside?

1. Select the housing in the view or in 2 Structure.
2. In **6 Animation**, add a step **Fade out subassembly** and set the times beside **Starts** and **Lasts**.
3. **Stop at** 0 % makes it vanish; or tick **Fade to X-ray** for a see-through look with glowing edges.
4. Add a step **Fade in subassembly** later to bring it back.
5. **Build & play**.

More: [Fade a housing away](#fade).

<a id="how-take-apart-video"></a>
#### How do I show a machine being taken apart in a video?

1. Select the subassembly and add a step **Assembly sequence** in 6 Animation.
2. Choose **Take apart** (or **Put together**), the **Order** (**Outside in** takes the bolts first) and the
   **Direction**.
3. Set **Per part** and **Overlap**: the step's length follows from them.
4. Drag **Preview** to see it without building, then **Build & play**.

More: [Take a subassembly apart](#sequence).

<a id="how-title-card-music"></a>
#### How do I add a title card, a logo and music?

1. In **6 Animation > Brand kit & logo**, type the **Kit** name, pick the **Logo** (PNG or JPG), the colours and the
   **Contact** line, then **Save kit**.
2. In the folds **Pictures** and **Music** add a picture card or a music file (MP4 videos only).
3. Render the animation: the title card, the end card and the logo come with it.

More: [Brand kit & logo](#brand-kit), [Pictures and music](#pictures-music).

<a id="how-weather-change"></a>
#### How do I change the weather or the time of day during a video?

1. In **5 Scene & Render**, pick the outdoor background under **Background & surroundings** (**Open sea**,
   **Quayside** …) and tick **Weather & time**.
2. Put the playhead where the weather should change, pick **Change to** and **Over** (how many seconds).
3. Click **Add at playhead**. Add another change later if you like.
4. **Build & play**.

More: [Weather & time](#weather).

<a id="how-render-overnight"></a>
#### How do I render videos overnight in the background?

1. In **6 Animation** click **Time test:** and your film's name (in the Video box) to see how long the video takes.
2. In **7 Render queue**, click **Animation '…'** (or **Current view**, **All scenes**) for each job.
3. Click **Start queue**, or **Start later** and pick **In …** or **At …** (the PC must stay on).
4. Keep working or close the app: the queue goes on. **Open** plays a finished job; **Show in folder** shows the file.

More: [7 Render queue](#queue), [The time first](#time-first).

<a id="how-quick-look"></a>
#### How do I check the motion quickly, before the real render?

1. Make the animation as usual.
2. In **Make > Animation**, click **Quick look (MP4, …)**. It records the 3D view's own drawing through the
   animation's camera.
3. The row says how far it is and how long it still takes; **Cancel** or **Esc** stops it.
4. **Open** beside the button plays it. It is not a real render: use it to check the motion, the camera and the timing.

More: [Quick look](#quick-look).

<a id="how-render-a-piece"></a>
#### How do I render only a piece of the film?

1. In **Make > Animation**, tick **Only a piece of the film** under **File**.
2. Change **From (s)** and **To (s)**: the line under them says what will be rendered.
3. Render. The file gets the piece in its name, so it never overwrites the whole film.

More: [Only a piece of the film](#film-piece).


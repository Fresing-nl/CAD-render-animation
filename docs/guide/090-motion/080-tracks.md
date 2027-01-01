<a id="tracks"></a>
### Tracks and belts

A cable-laying tensioner grips the cable between two caterpillar tracks; a belt carries something on a loop of
links. In the CAD file the links stand where they stood when you drew them. Here the chain **runs round its
wheels**: every link, pad and plate travels round the loop, and the wheels turn one tooth for every link that
passes. The pads on the run the cable passes move **with the cable, exactly as fast**. Once both tracks of a
tensioner are made, the tensioner grips the cable: its pads close on the cable's Ø and the cable runs straight
between them (see [A tensioner that grips the cable](#grip)).

**Learn it:** [Tensioners](#learn-tensioner) in Fresing > Learn… adds four tracks, step by step.

<img class="panel" src="img/panel_tracks.png" alt="Tracks and belts: three tracks in the list, the bottom track chosen: its links, its speed from the cable, the wheels with their diameter and how far the chain wraps them">

<img class="wide" src="img/view_tracks.jpg" alt="The test model: the cable between the bottom track and the top track, which is lifted a little; on the right a belt over three pulleys">

There are three ways to a track. Which one depends on what your model has there:

| In your model | Press |
| --- | --- |
| only wheels or discs, or one plain block that stands for a crawler track | [Make a track](#make-track) |
| a boom with a wheel at both ends | [Make a digging chain](#make-digging-chain) |
| the links themselves, drawn one by one | **Add track**, below |

<a id="make-track"></a>
**Make a track: the app makes the shoes**

For a simple concept model. The app makes the shoes, links, rollers and sprocket teeth, so that they fit.

1. In 4 Motion > **Tracks and belts**, press **Make a track**.
2. **Wheels in the model:** click the drive wheel (the one that gets the sprocket teeth), then the wheel at the other
   end, and press **Enter**. Click only the wheels at the ends of the loop: the rollers between them come by themselves.
   **A plain block:** click the block. That is all: the track is as long and as wide as the block and stands on the
   same ground, and the block itself is no longer drawn.
3. Set how it looks under the list:
   - **Shoes**: single, double or triple grouser, flat pads, or a rubber track.
   - **Width**, **Shoe length** and **Grousers** (their height). The app takes the shoe length nearest to yours that
     gives whole shoes round the loop and whole teeth on the sprocket; the line above says how many and how long.
   - **Rollers** and **Sprocket teeth**: untick them when your model has its own. **Sprocket at the other end** is for a
     block.
4. Set **Runs at** (metres per second) and press **Add a Run motor step**, then **Build & play**.

<img class="wide" src="img/view_made_chains.jpg" alt="A concept machine: tracks with three-bar shoes in place of its plain blocks, a rubber track round two discs, and a digging chain with teeth round the boom">

<a id="wheel-pairs"></a>
#### More wheel pairs like these two

After making a loop on two wheels, select it and press **More wheel pairs like these two…**. Check the list, drive wheel first, then press **Make these loops**. The app copies the settings to unused copies of the wheels with the same spacing. It skips pairs where either wheel has more than one possible partner.

<a id="make-digging-chain"></a>
**Make a digging chain**

1. Press **Make a digging chain**, click the drive wheel at the head of the boom, then the wheel at its nose, and press
   **Enter**.
2. Under the list, **Teeth** says where the teeth stand: left, middle, right (one after the other), one by one, a V shape,
   or all across. **Scraper every** 6 puts a bar over the whole width on every sixth link; 0 = none. **Width**, **Link
   length** and **Tooth height** are the sizes.
3. The teeth lean the way the chain runs: tick **Runs the other way** and they turn round.

**The boom may tilt and get longer.** Its joint carries both wheels, so the chain goes along. When a **slide joint** moves
the nose wheel outwards, the chain gets more links, each as long as before. The new ones come out at the drive wheel. At
most lengths the last link there is not a whole one; the panel says at which lengths the chain closes exactly ("Boom +230
mm: 66 links, closes exactly at +177 mm and +266 mm"). Stop the boom there for a close-up of the drive wheel.

**Good to know about made tracks and chains**

- The links are steel with worn edges; where they rub they are bright. The rust goes round with each link.
- A made chain is one object, not hundreds of parts, so it plays fast. It is not in 2 Structure and the clash check leaves
  it out.
- File > Export mesh takes it along as it stands. On a web 3D page it stands still.
- Put the boom on another joint later? **Read the wheels again** (Build & play does it by itself).
- **−** takes it off the list: the block it stood for is back.

**Add a track that is in the CAD file**

1. In 4 Motion > **Tracks and belts**, press **Add track**. Click the pulley itself. A click through its hole can hit the plate behind it and be refused.
2. Click the wheels round the loop in the 3D view, one by one: the sprockets, the idlers and the support rollers.
   Press **Enter**. The status bar at the bottom says what to click next.
3. Click **one link** of the chain. The app finds all the others by name in the same subassembly. Before you click,
   the words by the status bar say what a click would take: **Link: 22 like it**, or **Not a link** with the reason.
   A click on something else is refused, names the part and waits for the next click.
4. If the links carry pads or back plates, click one pad and one plate. Each clicked part's copies come along. Press
   **Enter**. Until a pad is clicked it says **No pad yet**: press **Enter** at once only for a track without pads.
5. The track gets a line in the list. **Esc** or a right click cancels at any step.

The app reads the chain's pins from the round hinge faces of the links, lays the loop round the wheels and puts
every link, pad and plate on it. The wheels' own joints are used and coupled to the track; a wheel without a joint
gets one made by the app.

**Speed**

By default a track runs with the **cable** of **Cables and paths** that passes through it (its joint), so the pads
grip the cable without slipping. With no cable the app makes a slide joint "Track <name>" whose value is the
metres of chain that have gone round. If a cable runs close by all the same, the panel says **Grips no cable:
nearest … away**: press **Follow this cable** and the track runs with it (clear **Follows** to undo it).

- **Speed**: change the joint that drives the track: any slide joint, or the joint of one of its own wheels.
- **Follows**: let the track follow a joint of the machine itself – see below.
- **Runs the other way**: turns the direction round.
- **Add a Run motor step**: adds a step on the joint the track runs on to the animation in 6 Animation, 10 m/min of
  chain for 5 s (for a turning joint: the turns per minute that give 10 m/min). Change it there as any step.

<a id="track-drive"></a>
**Follows: a track driven by the machine's own drive**

A real track is driven: a motor turns the drive sprocket, or the cable it grips pulls it along. Pick that joint in
**Follows** and the track runs with it – in the 3D view, in Build & play and in the video – and its wheels turn with
it, one tooth per link.

- **A turning joint** (a motor, a gearbox shaft): the chain runs the sprocket's radius times the turn.
  - Is it the joint of one of the track's own wheels? Then the panel says "Turns '…': its teeth set the chain's run"
    and nothing more is needed.
  - Otherwise type its sprocket's **Radius**, or select the wheel of the same size in the list under **Wheels** and
    press **From wheel**.
- **A cable's joint**: the chain runs as far as the cable pays out, the way the cable passes it.
- **Any slide joint**: one metre of chain per metre.

Its own speed joint is kept (greyed): clear **Follows** and the track runs on it again. Tick **Runs the other way**
when it runs the wrong way round (a wheel's own joint always turns the chain the way that wheel turns).

A track carried by joints – the top track of a tensioner sits on a lift and a tilt – moves with them, and its pads
keep running.

The panel shows the number of links and their pitch, the length of the loop and of the chain, and under **Wheels**
each wheel with its diameter at the chain's pins and how far the chain wraps it (in degrees, or "–" for a support
roller the chain only runs over).

**Warnings**

A track that cannot be made says why in red and nothing changes:

- the chain is **open**: a link is missing in the CAD file;
- the links do not all have **one pitch**;
- the wheels' **axes are not parallel**;
- the chain's places in the CAD file **do not lie on one loop** round these wheels: a wheel is missing, or you
  clicked one the chain does not go round;
- a wheel is **too small** for the chain;
- a wheel **moves against the others** (a tension idler on a joint of its own): not done yet.

A **note** in the panel is not a refusal: the loop is longer or shorter than the chain (links × pitch) by more than
2 % of a link, or a wheel already follows the speed joint by a coupling of your own at another ratio – it is kept,
and the note says "its teeth will drift through the links".

**Good to know**

- The tick box in the list switches a track off: its parts are as in the CAD file and stand still.
- **−** takes it off the list (the joints the app made for it go too); the arrow button selects its parts.
- Nothing is worked out per frame in Python: it works in the render queue and with scripts switched off.
- The clash check (6 Animation) leaves the parts of a track out.
- A model update keeps the tracks.


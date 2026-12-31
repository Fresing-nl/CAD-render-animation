<a id="vessel-motion"></a>
### Vessel motion

<img class="panel" src="img/panel_5_vessel_motion.png" alt="Vessel motion">

**Learn it:** [The ship at sea](#learn-ship-at-sea) in Fresing > Learn… turns it on, step by step.

The machine really works on a moving ship: the deck, the machine and the props heave (rise and fall), pitch (bow
and stern up and down) and roll (side to side) gently with the sea, while the sea, the sky and the camera stay put –
as a drone sees it. It works on the **Open sea** and the **Vessel deck**. Without a sea the panel shows one
line and the button **Use the Open sea**, which sets it up.

1. In **5 Scene & Render > Vessel motion**, tick **Move with the sea**. Press Play (Space) on the time line to see it; a picture of one frame shows the
   vessel as it lies at that moment.
2. With **Ocean type** set to **Custom**, **Sea** offers **Calm**, **Rough** or **From the wind**, the same setting as
   under **Background & surroundings**. Other ocean types use their own waves (below).
   - **Calm** (a working day of a cable-lay vessel): roll about ±1–1.5° once in 10–12 s, pitch ±0.3–0.6° in 6–8 s,
     heave ±0.2–0.4 m in 7–9 s, mixed so it never repeats.
   - **Rough** (near the working limit): about three times that, roll up to about ±4°.
3. **Waves from**: **Head sea** (at the bow: it pitches, hardly rolls), **Bow quarter** (the usual heading; the
   numbers above are for this one), **Beam sea** (from the side: it rolls the most, Calm up to about ±2°),
   **Stern quarter**, **Following sea**.
4. **Strength**: 100% is the sea state's own motion, 0% holds it still, 200% doubles it.

The line under them says what the vessel does over 2 minutes ("roll ±1.5° (every 11 s) …"); the panel's header
shows "Calm · roll ±1.5°" or "Off".

Winches, sheaves, rollers and tracks turn with their cable just as they do on a still ship. An animation built with an
earlier version, whose wheels turned wrong on the moving ship, says once when you open it: press **Build & play**.

<a id="vessel-on-type"></a>
**On an ocean type** (Background & surroundings > Sea: North Sea, Atlantic swell, Storm …) the vessel moves with
**that** sea – its own waves, its own swells, its current – not with Calm or Rough:

- **Sea** shows the ocean type, and **Waves from** is the sea's own "Waves from": the waves come from the bow, the
  bow quarter, the side, the stern quarter or astern, seen from the vessel. It is **one setting** in two places –
  turning it here turns the sea's waves, and the other way round. An angle that is none of the five shows as "Own
  angle 30°".
- The motion grows with the sea by itself. On the 124 m reference hull (peaks over 10 minutes, worked out by the
  app, not measured on a real vessel): **Harbour, Fjord, Lake** practically still (under 0.05°, a few mm),
  **North Sea** at the bow quarter about ±2° roll and ±0.4 m heave, **Atlantic swell** in a beam sea about ±5°,
  **Storm** about ±11°, **Severe North Sea storm** in a beam sea about ±17° roll and ±5.7 m heave (the roll is damped
  more the further the vessel rolls, as bilge keels do).
- **The vessel's size counts.** A long hull ignores short waves, and a small hull rocks quicker (its roll and pitch
  periods get shorter with its width and length). In a harbour a 124 m ship lies still while a 10 m boat rolls
  about ±1° and rises and falls about ±5 cm in the waves that come into the basin. Set the size in the fold
  **Vessel** (Length, Beam; down to 5 m × 2 m on an ocean type). The **Roll period** you set is for a vessel 28 m
  wide or wider; a narrower one rolls quicker by itself.
- No swell is added: the type's own swells move the vessel. With **Height for the picture** above 100 % the vessel
  rides the taller waves as drawn.
- Changing the type, Hs, Tp, Waves from, a swell or the current moves the vessel at once; a built animation's hoses,
  sea cables and riding cameras are worked out again for it. Foam, colours, ripples and the like change nothing of
  the motion.

An older project on Calm / Rough / From the wind moves exactly as before.

The vessel rises when a wave crest passes under it: it moves on the same waves the sea shows. With vessel motion on
the sea gets a long, low swell (with Detail **Detailed** you see it near the machine); switched off, the sea is
exactly as before.

**Vessel** (the fold):

- **Size from the model**: on the Vessel deck the deck's own hull, on the Open sea the model's size (your model is
  the vessel). Untick it to type in **Length** and **Beam**. A long vessel ignores short waves.
- **Roll period (s)**: the time of one roll from side to side and back (most work vessels 10–12 s).
- **Turns about**: **Auto** (at the waterline under the middle of the vessel; on the Open sea under the middle of the
  model) or a **Picked point**: click the pipette, then a point on the deck, the machine or the water.

**Stays still** (the fold): select a subassembly (in the view or in 2 Structure), then

- **Still**: it keeps its place in the world – a motion-compensated gangway, or a hook that holds its place over
  the seabed while the vessel moves under it;
- **Level**: roll and pitch are taken out, it still rises and falls with the vessel.

Its joints still work as if the vessel lay still (a boom marked Still still turns when its joint turns). × in the
list makes it move with the vessel again.

**Camera on board:** the cameras stay in the world (a drone's view). To film from the deck, add a **Camera** step in
6 Animation, choose **Ride along** and pick any part of the machine: the camera then rolls with the vessel. Tick
**Keep level** and it rides along while the horizon stays still. After changing the sea or the heading, press
**Build & play** again: a riding camera is worked out when the animation is built.

Joints, cylinders, mechanisms, labels, way covers, fades and trail lines keep working on the moving vessel. It plays
with "Auto Run Python Scripts" off, in the render queue and at any frame rate, and stays through Save, a model
update and saved scenes (it is one setting for the whole project, not per saved scene). It costs no render time
(measured on a 4-core test machine without a graphics card: 2.25 s per Draft frame with it, 2.27 s without) and
about 6 ms per frame of playback on a 3,000-part machine.


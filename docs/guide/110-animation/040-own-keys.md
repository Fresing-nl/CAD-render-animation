<a id="own-keys"></a>
### Your own keys

Build & play fits the timeline to the whole animation. A key of the built animation you change by
hand (in Blender's Graph Editor or Dope Sheet, Full access) stays at the next Build & play of that animation – also in
the render queue and with F12 – as long as the steps that made that key stay the same; the warnings say "Kept your own
change to the keys of …", the message line under the panel's top says "your own keys of … kept", and this section
says **Built with your own keys**. A curve you add on a channel the steps do not key (the camera's f-stop, a new curve
on a joint's helper) stays too. Everything that takes the animation off – a lead motion slider, Make turntable, Hide
selected, Go to a saved scene, Fit camera, building another animation – keeps your changes for the next Build & play
of this animation (here: "Your own keys of … come back at the next Build & play", with **Forget** beside it to let
them go without building). Renaming the joint keeps them too. The keys are matched by their frame: a key you added or
deleted stays added or deleted, and when a lead slider, a saved scene or a hand move put the joint elsewhere before
the Build, only the keys the steps now make differently (its start) are made anew – the warnings and the message line
say "Build replaced (part of) your own change … the joint stood elsewhere when Build started". Change a step's start
or **Duration** and the keys you changed inside it move along with it (a key 4/5 into the step stays 4/5 into it). A
key you moved past the end of the steps makes the animation longer: "Your own key at frame 76 is past the end of the
steps (frame 51): the animation now runs to frame 76". To return to the steps’ keys, click **×** (**Stop animation**). If you added any keys with **I**, click **Forget**
before you **Build & play** again. Build & play leaves **Quality** and **Size** of 5 Scene &
Render as you set them, even when the animation's start scene was saved with others (only Go to that scene puts
them back). Keys of your own on a part (keyed by hand before Build) play along while the animation is built – also
on a part a Fade step fades – and are back as they were after the X; where a step moves the same thing, the step wins
while built and the warnings name it.

<a id="hand-keys"></a>
#### Your own keys with I

While an animation is built you can key a joint yourself, as in any animation program:

1. Click **Build & play**, then press **Space** to pause playback. Move the playhead to the frame you want to
   change, for example frame 38.
2. In 4 Motion > Joints pick the joint (the boom) and drag its **Angle** / **Distance** (or type it, or **CAD (0)** /
   **Min** / **Max**).
3. Press **Key at 38** under it – or <kbd>I</kbd> with the mouse over the value, in every workspace. The joint now
   passes through your value at that frame: the keys play at once (the key icon turns solid while the playhead is on
   one of your keys). Where the joint was holding still, it now moves smoothly into your key and on to the steps'
   next key – no jump.
4. **Build & play** keeps your key: it lays the steps' keys first and your keys on top (a key of yours on a frame
   where a step had one replaces it). Hoses, cables and mechanisms that follow the joint catch up at that Build: until
   then the section says **Built · changed – Build & play**.

**×** next to Key (or <kbd>Alt</kbd>+<kbd>I</kbd> over the value) takes your key at the playhead away; the next Build
puts the steps' own key back there. Your keys belong to the animation: **Stop animation** keeps them – with the value
you gave them last, also when you dragged one up or down in the Graph Editor – and with the
animation not built, 6 Animation says "Your own keys of joint 'Boom' come back at the next Build & play" with
**Forget** beside it, which lets them go. Change a step's start or **Duration** and your keys inside it move with the
step (a key halfway through stays halfway through; also a key you set in the Graph Editor on a piece an Explode to view step or a take-apart moves: it rides with that step) – **Build & play asks first**: "Build moves your own keys: joint
'Boom': your key at frame 51 → 76 (its step got another time)"; Undo (<kbd>Ctrl</kbd>+<kbd>Z</kbd>) after the Build
puts them back. Build & play asks only when a key really lands on another frame: a step that kept its time moves
nothing (also a Back to CAD step after a Take apart, which moves the joints only in its last part). When a step is
added, removed or switched off, or moved so far that your keys before it would have no room left (a step moved to
start at 0 s), your keys stay on their frames, in their order. A key past the end of
the steps makes the animation longer. A joint that follows another one has no keys of its own (key the one it
follows); a joint no step moves gets a curve of its own from your first key.

**Show its keys** (beside Key) opens Blender's Graph Editor over the whole window on that one joint's curve – the
steps' keys and yours, the joint's parts selected so you see which they are when you go back with <kbd>Esc</kbd>, with
**Back to Previous** at the top, or with **Show its keys** again – the strip at the bottom is the timeline again (frame
field, play). Drag a key there and the next Build keeps that change too, as above.

To change a key (Full access):

1. Build & play the animation, then select the part whose motion you want to change (or nothing, for every joint).
2. Press **Edit keys in the Graph Editor** (under Fit camera). Blender's Graph Editor fills the window with the keys
   of the built animation in it; the joint's curve is selected – its keys sit on the joint's hidden helper ("Joint Boom
   (motion)"), which the button shows and selects. An animation that only moves the camera opens with the camera's
   keys. <kbd>Esc</kbd> (or **Back to Previous** at the top) puts the window back as it was, with the timeline.
3. Click a key and drag it (<kbd>G</kbd>), or type its value in the Graph Editor's side panel (<kbd>N</kbd>) – a turn
   is in radians.
4. <kbd>Space</kbd> plays the changed motion. The helper is hidden again when the animation comes off.


<a id="weather"></a>
### Weather & time

<img class="panel" src="img/panel_5_weather.png" alt="Weather & time">

Sets the time of day and the weather for a picture or a video in one place: sunrise to night, clouds, haze, fog and
sea mist, rain, hail, snow, lightning, heat and wind. Open **Weather & time** in **5 Scene & Render**.
The panel's header shows the time and what falls ("13:00 rain"); the line under Time says the part of the
day and the sun's height.

**How it works, step by step:**

1. Tick **Weather & time**. The first time it starts from your project's own sky (Sun or Overcast, Sun height, Turn
   sun), so nothing jumps. The weather shows outdoors: pick the **Open sea**, the **Vessel deck**, the **Quayside** or
   **Sky** under Background & surroundings.
2. Click a name (or the big picture) under **Presets**: a ready-made weather sets every value below it at once (the clock, clouds,
   visibility, rain, wind …). The name of the weather in use is pressed; the big picture shows it.
3. Change anything you like: the clock, the clouds, the rain. The preset then reads **Own settings**. Live preview
   shows it. If **Save into start scene** appears, click it to use these settings when you build the animation again.
4. For a video: put the playhead where the weather should change, pick **Change to** (a preset) and **Over** (how many
   seconds the change takes), click **Add at playhead**. Move the playhead later and add another change – the storm
   comes and goes again. **Build & play** shows it.

Behind the scenes every value is a number the app keys at Build for each frame, so the sky, the light, the rain and
the lightning play the same way in the view, in a picture of one frame and in the render queue – also with "Auto Run
Python Scripts" off.

<a id="weather-presets"></a>
**Presets** (the pictures are drawn from each preset's own values; each preset has one name – the same under the buttons, in
the lists and in a step's name): **Clear day**; **Sunrise** (the sun just up in the east: golden low light, long
shadows, dew); **Sunset** (the sun low in the west, orange light); **Grey sea** (the grey North Sea: overcast,
Beaufort 6, drizzle, haze, the machine wet); **Sea mist** (fog: mist lying on the water, about 200 m, banks of it
drifting by); **Storm** (a gale, heavy rain, low clouds, white water and spray, 2.5 km visibility); **Thunderstorm**
(dark storm clouds, a downpour, lightning); **Hail / sleet** (hail stones and sleet bouncing on the deck, grey and
wet); **Snow** (snow at the quay: snow falling, a snow layer); **Hot and calm** (bright haze, heat shimmer, no wind: a
flat sea when the sea follows the wind); **Night shift** (dark sky with stars and the moon, floodlights, a damp
sheen). The big picture shows the weather in use: **click it** to see every preset as a picture and click one to use
it; or click a name under it. The **Preset** list above shows the same choice.

<a id="each-weather"></a>
**Queue a picture in each weather…** (under the presets) puts the same view into 7 Render queue once per weather:
tick the weathers in its window (Clear day, Sunrise, Grey sea and Night shift are ticked to start with) and click
**Queue**. Each picture is the active camera's view of the model as it is now – only the weather differs (on a studio
or hall background the plain sky is used). Your project keeps its own weather. The jobs are called "Queue weather
Storm" and so on; Start queue (or Start later) renders them.

**For the sun of a real place on a real date** use [Real sun for this place](#real-sun): it takes over the clock and north here.

**Time**: the clock (sun time: 12:00 is when the sun stands highest – no time zone or summer time needed). It sets
the sun's height and direction and the sky's colour: sunrise, day, golden hour, dusk, night. **North** turns the
sun's path (and the wind) around the machine: 90 means north is behind the machine, so the noon sun comes from the
front. Without a date the sun rises at 6:00 and sets at 18:00; open **Date and place** and tick **Real sun path** for
the sun of one day (**Day of the year**: 172 = 21 June) at a **Latitude** (the southern North Sea about 54) – the
line under it gives sunrise and sunset.

**Sky**: **Clouds** (0 a clear blue sky, 1 overcast: soft light, no sun), **Low clouds** (a dark, low deck), and
**Visibility**: 40 km is clear air, 10 km haze, 2 km mist, below 1 km fog that hides the far sea and the quay. When
the active camera is further from the model than that – Sea mist's 1.5 km with a camera over a wind park – the line
under it turns into a warning with the button **Clear the air** (its tooltip says how far the camera is: "the air
hides what is further than 1.5 km: camera 'Park overview' is 2.1–4.8 km from the model, so all of it fades into
grey"). The button makes the air clear enough for that camera and thins the sea mist by the same share; the mist
stays.

<a id="weather-mist"></a>
**Sea mist**: mist lying low on the water (or on the ground on land): thick near the surface, thin 25 m up and more,
so the top of a tall machine stands above it. Banks of it drift with the wind (at least a light air) and change
slowly, so in a video the machine fades in and out. 1 is very thick: about 150 m at the water. It is laid over the
picture after rendering (it costs next to no render time) and needs where each pixel is: the app switches the
Position pass on while it is used and off again after.

<a id="weather-heat"></a>
**Heat**: a hot day – the haze turns bright and a little warm, and in a render the far distance wavers with heat
shimmer (a few pixels, more the further away; nothing close by moves). Also laid over the picture after rendering.

**Rain, snow and hail**: **Rain** (0.1 drizzle … 1 a downpour) falls slanting with the wind and splashes on the deck,
the quay and the sea. **Drop size** is in mm. At **Preview** quality the renderer draws about a quarter of the drops
and splashes to save time. **Final** and **Best** use the full amount. The wet look stays the same.

**Wet**: the machine and the deck look wet – darker and glossier, drops and
run-off streaks on sloped faces, puddles on flat ones. It works without rain too (after the rain); rain and hail make
things at least as wet as they are heavy. On outdoor ground, hollows collect water first.
For a view after a shower, turn **Rain** down to zero and keep **Wet** high. Lower **Wet** to see cracks in dry mud
again. The damp line along a bank follows the water even in dry weather. **Snow**: falling flakes that drift with the wind. **Snow layer**: snow on
every face that looks up under the open sky; parts under a roof, a cover or a boom stay clear (best seen in Cycles).
<a id="weather-hail"></a>
**Hail**: small ice stones (8 mm) fall at their own speed (about 10 m/s) and hop once on every face that looks up –
the deck, the quay, the machine's top faces – but not on the sea. With some rain and a little snow it is sleet (the
Hail / sleet preset).

<a id="weather-lightning"></a>
**Lightning**: how often lightning flashes (0.3 now and then, 1 every few seconds). In a video (Build & play) each
flash lights the whole scene for a few frames – it flickers, as lightning does – the clouds light up from inside and a
bolt strikes in the distance, one of four in the direction the camera looks. The flashes come at random while the
lightning is above 0, more often and brighter the higher it is, and stop where it is 0: a storm that passes takes its
lightning with it. A picture shows the storm between flashes; tick **Flash in the picture** for a picture of the
moment of a flash. A Weather & time step can also flash at set moments: **Flash at** in the step (seconds from its
start, e.g. "1.5, 3"). **Change to** a weather with lightning puts one flash near the end of the change, so a short
video always has one.

**Wind**: strength in **Beaufort** (the line above says what it is called and how many m/s), **From** (where it comes
from) and **Measured**: **Compass** (0 = from the north, 90 = from the east) or **From the bow** of the vessel
(0 = ahead, 90 = from starboard). Rain and snow slant
and drift with it; **Spray** blows off the wave tops and flies up at the bow from Beaufort 6; **Flag** puts a flag on a
pole at the stern (or the back of the machine) that flies in the wind. For the waves to follow the wind, pick
**From the wind** as the Sea under Background & surroundings. **Vessel (kn)** (knots, Open sea and Vessel deck): a
wake of foam behind the stern; leave it at 0 for a vessel laying cable or lying still. **Bow**: which way the bow
points. It is the one direction everything uses: the wake trails behind the stern, the bow throws up the spray, the
wind **From the bow** blows from it and the swell of Vessel motion comes in at the heading you picked against it.
**From the hull** reads it from the waterline (the bow is the narrower end, also on a small boat with
outboards; the Vessel deck's bow is at -x, and so is that of a hull alike at both ends); set **+x** or **-x** when your model says otherwise.

**Night lights** (the fold): **Floodlights** on masts round the deck or the quay, set up for you: **Auto** (on from
dusk to dawn), **On**, **Off**, and their **Strength**. The picture opens up at dusk and night the way a camera (or
your eye) does, on top of your own Exposure.

**Work lights** (the fold, also with Weather & time off): click a lamp part on the machine, then **Spot** or
**Flood**: light shines from it and moves with it. Each work light has its colour, **Power** and **Beam**; × takes
it away. Work lights stay through a model update.

<a id="vehicle-lamps"></a>
**Vehicle lamps**: vehicles, ships and machines the app makes can have lamps that work – headlamps, indicators, stop
lamps, beacons, work lights, a ship's lights. They follow the clock: **Auto** and **Driving** come on at dusk, as the
floodlights do; indicators flash and beacons turn when you play, and a picture of one frame shows them as they are at
that frame. In mist, fog and rain the headlamps' beams show in the air. A ship's side light is seen from its own side
only. Every lamp glows by itself; the row **Vehicle lamps that light the ground** (it shows when the project has such
lamps) sets how many of them also throw real light on the road and on what stands near: **Few** (headlamps, work
lights and beacons near the camera – for many vehicles), **Normal**, or **All** (also the small ones – for a close
picture). More real light takes longer to render and gives more grain. On the 3D page the lamps glow and light nothing.
The test tour's stop "Vehicle lamps at night" shows a truck, a trailer and a van.

**Where it works:** on the **Open sea**, the **Vessel deck**, the **Quayside** and **Sky** everything works. With a
**360° photo** the photo keeps its own sun and sky; rain, snow, wind and the wet look work. Indoors (halls,
studios, a plain background) nothing falls and the sky is not seen: only work lights.

<a id="weather-change"></a>
**In a video:** the quickest way is **Change to ▸ … Over … Add at playhead** (step 4 above): it adds a **Weather &
time** step to the animation picked in 6 Animation (it makes one called "Weather" when there is none) starting at the
playhead, or changes the step that already starts there. The step list shows it as "Weather to Thunderstorm (16:00)".
You can also add a **Weather & time** step in 6 Animation by hand. A step starts from the weather before it (the
panel's, or the step before) and changes to the values in the step over its duration: **To** (a preset, or your own),
**Time**, **Clouds**, **Low clouds**, **Visibility**, **Rain**, **Wet**, **Snow**, **Snow layer**, **Wind**, **Wind
from**, **Drop size**, **Hail**, **Sea mist**, **Heat**, **Lightning** and **Flash at**.

When two changes run at the same time (Thunderstorm 2–7 s and Hail / sleet 6–11 s), the box under **Add at playhead**
names them: they blend while both run. Move one if each should finish first.

Every value blends smoothly over the step: the rain starts and stops gradually, the snow layer grows, the fog rolls in,
the lightning fades out, the sun moves with the clock. The clock goes the shorter way round (22:00 → 02:00 runs on
through midnight, 15:00 → 14:00 goes back an hour) and slows down through sunrise and sunset, so even a change of
twelve hours in five seconds turns the light on or off over many frames instead of one. New steps start and stop
gently (Smooth). The waves themselves keep the wind of the start; white caps, spray, rain and snow follow the wind of
each moment. Saved scenes keep their weather; the render queue renders it, also for every paint scheme. An animation
that starts from a saved scene (its start scene) gets that scene's weather back at **Build & play** – also "no
weather" when the scene was saved before you set it. Build then says so ("The start scene … has no weather, so Build
switched the weather off"): set the weather and save that scene again to keep it. Rain, snow, hail, spray, the flag
and the lightning depend only on the frame, so a frame looks the same every time it is rendered. Everything plays
with "Auto Run Python Scripts" off.

<a id="real-sun"></a>
#### The real sun for a place and a date

<img class="panel" src="img/panel_5_real_sun.png" alt="Real sun for this place">

Shows the machine in the light it really gets: the sun of that place, on that day, at that time – its height, its side,
its colour and its strength, dusk and night too.

1. Open **5 Scene & Render > Background & surroundings** and pick an outdoor background, such as **Sky** or
   **Quayside** (a hall or a studio shows no sun, so the row is not there).
2. Tick **Real sun for this place**. The date is today's.
3. Under **Place**, paste a link you copied from Google Maps, Apple Maps, Bing Maps or OpenStreetMap, or type the
   coordinates (`51.95, 4.13` or `51.95 N 4.13 E`). **Nothing goes over the network:** the numbers are read from the
   link, the link is not opened. A short share link has no numbers in it: open it in your browser and copy the long
   one. When two numbers can be read in two ways, two buttons ask which place you mean.
4. Set the **Date** and the **Time**: type `14:30`, or drag the slider beside it.

Below them you read where the sun stands ("The sun stands 61° high in the south: day"), and that day's sunrise and
sunset. When the sun is down it says **dusk**, **dawn** or **night**: the sky goes dark, and on the quay and the deck the
floodlights come on.

**Time runs in the film**: tick it and set **Until**. At 14:00 until 18:00 the first picture of the film has the
light of 14:00 and the last one that of 18:00, however long the film is. An earlier time than the start means the next
day (22:00 until 4:00 = 6 hours of night). Click **Build & play** to see it.

**Clock and north** (the fold):

- **Clock**: the time zone. The app takes the one the place most likely has, and **summer time goes by itself**. Where it
  had to guess it says so: check it. **Another clock** is for the
  rest of the world: type how many hours it is ahead of UTC (without summer time by itself).
- **North**: where north is, seen from the machine; 90 = behind it.
- **North arrow**: the arrow with the **N** on the ground beside the machine. **Press on the N and drag** to turn north;
  the sun and its shadows turn when you let go. **X** with the mouse on it hides it, a right click offers the four sides,
  Ctrl+Z puts it back. It is never in a picture or a film.

<img src="img/view_real_sun.jpg" alt="The crane on the quay with the north arrow">

Good to know:

- It uses the sky of [Weather & time](#weather) and switches that on; clouds, rain and wind are still set there, and
  its clock is this one as long as the tick is on. Untick the row and everything is as it was before – your own weather
  and its time too. If you apply a [weather report](#day-weather), its changes stay.
- The [presets](#weather-presets) keep your place: **Sunrise** and **Sunset** take the time of that day's real sunrise and
  sunset, **Night shift** 23:00, the others leave the time as it is.
- A [saved scene](#saved-scenes) keeps the place, the date and the time.
- The moon is not the real one, and mountains or buildings on the horizon are not known: the sun rises over flat land.

<a id="day-weather"></a>
#### Weather of that day

Use a forecast or type a report to set the weather and waves at the time you chose.

<img src="img/view_day_weather.jpg" alt="Rain blowing across the quay in a south-west gale">

In this example, **Wind (m/s)** is 18.9, **Wind from (°)** is 225 and **Rain (mm/h)** is 20.

1. Set [Real sun for this place](#real-sun) and check the local date, time and clock. Tick **Weather of that day**
   below it or in **Weather & time**. It starts unticked.
2. **For a past day**, type the figures from a weather report. For example, 300 metres of sight is **0.3** in
   **Sight (km)**. Wind is in metres per second. A south-west wind comes **from 225°**. The words beside the
   numbers help you recognise fog, a gale or drizzle. Tick **Include waves** to enter the height, peak period
   and compass direction they come from.
3. **For now or the next few days**, save the project first. Tick **Include waves** if you want waves in northern
   European waters. Click **Get forecast**. The first time, read the [terms](https://api.met.no/doc/TermsOfService)
   and click **I agree, get forecast** only if you have authority to accept them. MET Norway logs the IP address
   and the coordinates. **Withdraw weather permission** makes the app ask again.
4. Check the report before clicking **Use this weather**. The forecast time shown is in UTC. Further ahead,
   rain and snow can be averages over six hours. Sight and wave period are estimates. Check them against your
   own report. The sea controls count the direction from the bow. Combined height includes swell, so extra
   swell becomes zero. A Custom sea changes to North Sea when you use waves.
5. You can still change any value under **Weather & time** or the sea controls. **Ctrl+Z** puts the previous weather back.
   Unticking the report closes it. A film keeps the chosen weather as the sun moves.

To use the forecast offline, keep the **_weather** folder beside the project, set the same place and time and
click **Read saved forecast**. Save the project to keep your edits. Opening it, changing the time and rendering
never ask a server. There is no history service.

For work you share, credit the adapted forecast as **Based on data from [MET Norway](https://api.met.no/),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)**.


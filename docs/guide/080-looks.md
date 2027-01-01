<a id="looks"></a>
## 3 Looks – materials and colours

<img class="panel" src="img/panel_3_looks.png" alt="3 Looks with the material groups">

Every part is in a **material group**, and every group has one material. The import sorts the parts
into groups by itself, with the project's **rule set** (at the top of 3 Looks, see
[Rule sets](#rule-sets)). The built-in rule set **Standard** uses:

- **fasteners** – bolts, nuts, washers recognised by their DIN/ISO names – by type and finish
  (galvanised, stainless, black…);
- **part types** by name: profiles, shafts, chrome rods, cylinders, bearings, hoses, cables, cable
  chains, motors, sensors, guards and many more – also Dutch and German names and supplier order
  codes (Misumi, SMC, Festo, igus, HIWIN, THK, SKF, Sick, Omron and many more), also when the code
  sits inside a longer name such as "PSFJ20-300_SHAFT" or "_LMUW20_1". Since 0.2.222 also hose ends and tube
  fittings ("Schneidring", "SNIJRING", "HOSE TAIL"), test points, rotary unions, compressors, coolers,
  receivers, pressure and temperature sensors, linear scales, claw and bellows couplings, crossed roller
  guides, wire rope ends and lifting points ("Kausche", "PERSHULS", "Lastöse"), rod seals and wipers,
  index plungers, magnet catches, thrust washers and more, and the German and Dutch one-word fasteners
  ("Federscheibe", "Nutmutter", "SLEUFMOER", "Senkniet");
- the **shape**, only for parts whose name says nothing ("Part123", "Onderdeel4", a drawing number): a
  thin flat ring with a round hole is a **washer**, a hexagon with a bore about as high as a nut is a
  **hex nut** (both go to the fasteners), a torus is an **O-ring** (Seals & O-rings). Anything else
  keeps the group its CAD material or colour gives it;
- the **material name** in the STEP file (Fusion writes it);
- the **CAD colour**.

A part that fits nothing goes to **Unsorted**; the header then says "… unsorted" in red.

**Plain steel** (S235, S355, C45, St37, 42CrMo4, "Steel", "Steel, Mild" in the CAD file, or in the part's name) comes
in as **Steel plate, bare (rolled)**: satin bare plate with a soft, even grain and no tool marks – it looks right on a
4 m boom as on a small bracket. Only parts the app can tell are machined keep **Steel, machined** with its milled
marks: shafts, pins, spacers, collars and blocks, and every part whose CAD material says "machined" or "milled" (group
**Machined steel parts**); turned, ground and polished steel keep their own looks. The plates, tubes, posts and gussets
of a **weldment** (an assembly named "… weldment", "welded …", "Lasconstructie", "Schweißbaugruppe" …) come in alike:
one group and one look for one colour or material, never a shaft's look for its post. A part without a CAD colour in a
part type whose other parts are painted in their CAD colour gets a group of its own, **No CAD colour – …** (for example
**No CAD colour – Welded frames & structures** beside **Welded frames & structures #F9A800**). Groups made before
version 0.2.357 keep their looks.

Faces painted in CAD come in painted: a face with its own colour or appearance in Inventor or Fusion
keeps it, and the rest of the part gets the part's material (see [Paint faces](#faces)).

**Give a group its material**

1. Click the group in the list (the number is how many parts it has; a brush with a number: a group
   used only by painted faces).
2. **More materials…** (in the group's box, above Material) opens the **Assets** window on the **Materials** tab: a picture of every
   material – aluminium profile, anodised, stainless, ground or turned steel, chrome, hydraulic chrome rod, cast
   iron, galvanised, rubber, POM, RAL paints, knurls, carbon fibre … – and your own (see
   [The material picker](#material-picker)). Click a name twice to give the group that material. The materials you
   use often in this project sit right above Material as small pictures (**This project's materials**): one click.
   Or choose a **Material** in the drop-down yourself and, for paints and plastics, a **Colour**: a RAL code
   (RAL 5010) or a hex code (#13447C). The magnifier picks from the RAL list.
3. The view shows the new colour at once (the real material in **Live preview**, top left).
4. **Wear** (slider under the material, 0 = new): how used the parts look. Sharp edges turn lighter or
   bare metal in places and corners get a little dirt. 0 is right for marketing pictures; 0.2–0.4 looks
   "in service". The edges show in Cycles renders; Fast preview (EEVEE) shows only the dirt in corners.
5. **Rust** (slider under Wear, 0 = none): see [Rust](#rust) – only steel and iron have it.

**What the materials look like**

<img src="img/material_sheet.jpg" alt="Material sheet: every ready-made material on a block, a disc and a shaft">

- **Metals** have the fine marks of how they were made, read from the part's own shape, so every copy
  looks the same: **Steel, ground** (fine straight lines along the part's longest side – ways, shafts),
  **Steel, turned** (rings round the part's round axis), **Aluminium, machined** (faint face-milling
  arcs), **Stainless, brushed** (brushed along the longest side), **Hydraulic chrome rod** (mirror-like,
  polished along the rod). The marks are smaller than a millimetre: close up you see them, from a
  distance the metal just looks real.
- **Anodised aluminium** (natural, black, colour) has the soft satin sheen of real anodising.
- **Raw stock for milling**: **Aluminium, sawn plate** (rolled plate, a little dull, faint rolling lines
  along its longest side), **Steel, raw / mill scale**, **Cast iron**, **POM / PE, white** and **POM,
  black**. Give the block one of these: the faces the bit cuts get a fresh-cut look of their own (4 Motion >
  Milling > Cut faces).
- **Cast iron** as cast (rough, slightly mottled) and **Cast iron, painted** (paint over the casting's
  waviness, any RAL colour).
- **Paint**: gloss, satin and marine paint have a little orange peel (seen in reflections), powder
  coat its fine structure.
- **Rubber** is not pure black: a soft sheen and a little dust. **Glass and polycarbonate** look like
  glass in Cycles and in Fast preview.
- **At sea and outdoors**: **Marine paint, growth below the waterline** is marine paint in your colour with
  dark green-brown sea growth below the water (its top edge ragged, a little below the waterline) and a
  splash zone of about 2.5 m above it with a greenish tint and thin rust streaks. The waterline follows the
  sea of 5 Scene & Render > Background & surroundings (without a sea: height 0). **Marine paint, run-down streaks**:
  light dirt and rust streaks running down upright faces (towers, walls), never on decks.
  **Marine paint, worn leading edge (blades)**: for a wind turbine blade. Along the blade's front edge, from
  about 60 % of its length to the tip, the paint is worn away in patches: dull grey glass-fibre shows, with
  small chips. It expects the blade as the CAD file draws it (length along the part's z axis, front edge
  towards -y); a blade drawn the other way round wears on its back edge.
  **Concrete**: cast concrete for foundations and pedestals, matte light grey.

An older project keeps its looks when you open it. To bring in the new looks, open the **Fresing** menu and
click **Use the new Fresing looks…**. The window shows the look now and with the new looks before you make the change.

**More in this section**

- **Select its parts** selects them in the view; **Show only these** hides all other parts
  (**Show everything again** in 2 Structure brings them back).
- **Put selected in**: the parts selected in the view go into this group, whatever the rules say.
  **Back to the rules**: the rules decide again for them.
- **Make it a rule** under "Everything in … to this group" (shown when a subassembly is selected in
  2 Structure): every part in that subassembly goes into this group, also in later revisions.
- **+** adds a group; **−** removes the selected group (its parts are sorted again by the rules).
- Click a part in the view (with **Part** chosen in 2 Structure): a box shows its group, CAD colour
  and CAD material, with **Move selected to group…**. When the selection includes a subassembly,
  all its parts go into the group, including hidden ones. The message counts each placed part once.
- **Sort parts into groups** sorts everything again with the rules. Parts you put in a group yourself
  stay there.

<a id="looks-words"></a>
### Describe the looks

Type which part gets which look in the line **Describe the looks** of 3 Looks, for example
`frame RAL 5010, cylinders chrome, guards RAL 1023, gratings galvanised`, and press Enter. English, Dutch and German
work; a customer's words can be pasted in. No AI reads them and nothing leaves the PC.

- **Looks**: a RAL code or the RAL name of a colour ("traffic yellow"), a colour word (yellow, anthracite, gelb …), a
  material (galvanised, stainless, chrome, aluminium, anodised, rubber, powder coated, gloss, matt …).
- **Steel** and **bare steel** (blank staal, blanker Stahl) mean unpainted steel: "rails and spindle bare steel".
  "Steel" beside a colour or another material is only what the part is made of: "steel frame red" paints it red. In
  front of a part it says which part: "paint the steel frame" asks for the look.
- **Parts**: a part word (frame, boom, cylinder, rods, guard, cover, grating, rail, handrail, cabinet, hose, pipe,
  motor, wheel, bolts …), any word that is in a part's or sub-assembly's name, "blue parts" (the parts the CAD file painted blue) or
  "everything".
- **Words side by side are one name**: "boom cover red" paints BOOM COVER only, not the boom and not the other covers.
  When no part has all the words, each word is used by itself and the list says so.
- **The last word of a part's name says what it is**: MOTOR GUARD is a guard, so "motors blue" leaves it alone.
  "Rails" are all rails (linear rails, door rail, hand rails); "handrail" only the hand rails.
- **A part called just what you wrote** is taken alone: "spindle" paints SPINDLE, not SPINDLE HOUSING or SPINDLE
  MOTOR, "skid" only the SKID and not the other frames, and "sliding door" or "doors" not the DOOR RAIL. The list names
  what was not taken along, and what a word took only for its kind (a boom is a welded frame too).
- **Cabinet** (kast, Schrank) takes the ENCLOSURE when no part is called a cabinet; the list says so.
- **Leave parts out**: "everything grey except the boom", "alles grijs behalve de giek", "alles grau bis auf den
  Ausleger", "don't paint the boom, pedestal and hook red" (none of the three), "leave the hoses". **Left out** in the list names
  what stays as it is. "But also" (maar ook, aber auch) adds a part; "but not" leaves it out.
- Put a **comma** between two looks. The list under the line shows what each piece would paint and how many parts;
  **Apply these looks** does it (Ctrl+Z takes it back).
- **Not understood** lists what was not used: an unknown word, a part that does not exist, two looks in one
  piece. Beside "everything" one unknown word is enough: that piece then paints nothing. Read it before you press Apply.
- A colour for "cylinders" leaves the piston rods chrome; write "rods …" to change them. Bolts, nuts and pins stay as they
  are under "everything"; write "bolts" or the part's own name.
- The button with the arrow puts your **last words** back. The same line is in the import settings window: its words are
  used after the CAD paint, on that import.

<a id="own-material"></a>
**Your own material stays** (a material you made yourself in Blender): a part that has one is left alone by
**Sort parts into groups**, by a new look of its group and by **Use the new Fresing looks**. Sort parts says so
under its button: "3 parts kept their own material". Click the part: its box says "Own material: Red_cast
(made in Blender)". **Let Sort parts set it** gives the material up – the selected parts get their group's look
and are sorted like any other part. Materials the app made (group looks, library and pack looks, "FRM …" copies)
never count as your own.

<a id="assets-window"></a>
<a id="material-picker"></a>
### The Assets window: materials, environments, 360° photos, props and parts

<img src="img/material_picker.png" alt="The Assets window on its tab Materials: filters on the left, a picture of every material, the picked one large on the right">

One window holds everything you can put into a picture: **Materials · Environments · 360° photos · Props · Parts** – the tabs
along its top ([Parts](#parts-library): click one twice and it hangs on your mouse). It is a window of its own: drag it anywhere (also onto a second screen); it stays open while you work
and comes back where it was. It opens from **More materials…** (3 Looks, on the tab Materials), and from **More…**
beside the picture strips in 5 Scene & Render (on the tab of that strip).

The tabs Environments, 360° photos and Props work alike:

- **Source** on the left: **Fresing** always first (the app's own environments, props and the pack's photos), then
  each [library by address](#libraries-by-address), **Company**, each **Department** and **Mine** – only those that
  have something of this kind. Under **Show**, choose **On this PC** to leave out what would have to be downloaded first.
  **Add my own…** puts a file of your own in ([+ Add my own](#add-my-own)); **Look in the folders again** reads your
  folders again after you copied files into them.
- **Find**: words in the name, the description, the tags, the source or the licence. It searches only what is on this
  PC – the libraries' listings included – and never asks the internet.
- **A page at a time**: the window shows about 60 pictures at once. The line above them says which ones ("1–60 of
  800 360° photos"); the arrows beside it (and under the last row) go to the next and the previous page. A new search
  or another source starts at the first page again. Only the pictures of the page you see are fetched, so the window
  opens quickly and the online sources are asked for little.
- **The pictures**: one per item, with its **source** under it and a **licence badge**: **FAL** (the Fresing assets
  licence), **CC0**, **RF** (royalty-free), **CC BY**, **GPL** (the app's own built-in looks), **own** (your
  own), **?** (not known). A **download mark** (an arrow into a tray) means the item is still online. **Download and use**
  fetches it first (a line in the window shows how far). Without internet such items say so
  and only what is on this PC can be used – nothing waits and no window pops up. A download that comes in after you
  opened another project is not put into that one: it stays on this PC, and the window says so – press **Use** to put
  it into the project open now.
- **Fresing's own environments and props** (the halls, the deck, the quay, the sea, the pallet, the person …) are
  pictured by a small drawing of the app's own model: a hall seen from above with its near walls left out, your
  machine as a pale box in the middle. The app draws each one the first time it is shown (a fraction of a second;
  Blender's small icon shows meanwhile) and keeps it on this PC – never in the project. When the
  [Fresing assets pack](#assets-pack) has its own picture of an item, that picture is shown instead.
- **Click a picture**: it shows large on the right with its **Source**, **Licence**, **Real size** (for props),
  **May travel** (yes / no / ask – may a project that uses it be given to a client) and **On this PC**. Click **Use** for a local item or **Download and use** for an online one.
  A quick second click on the picture does the same:
  - an **environment** stands under the machine, its floor where the machine stands; a second environment replaces
    the first;
  - a **360° photo** becomes the background and the light, packed inside the project once (so it opens on any PC);
  - a **prop** stands beside the machine **at its real size**. When its size does not fit what it is (a pallet 100 ×
    too big: drawn in millimetres), one line names it with **Make it 1:1** and **Keep this size** – nothing is ever
    scaled without your click.
- **Keep…** copies a downloaded library item into your own folder, so it stays usable offline and when the library
  drops it ([Keep…](#add-my-own)).

Each asset carries its source, licence and **May travel** details in the project. The check before a project
leaves the PC uses those details.

**Picture strips.** Under **Background & surroundings** (5 Scene & Render) a strip of small pictures shows Factory,
Sea and Quay and the environments and photos you used last; **Props for scale** has one with the props. A click puts it
in; **More…** opens the window on that tab. What you used last is kept per user (it comes back in every project).
The strip holds as many pictures as the side panel's width allows (3 at its usual width); each name is short enough
to read whole (Factory, Sea, Quay) – rest the mouse on it for the whole name.

**Client view**: the window cannot be opened (as before); a 360° photo of the strip can still be used (the background
is a look of the picture), environments and props cannot (they change the scene). In a window that was already open,
the pages, a photo's size (1k · 2k · 4k) and ambientCG's credit line work too – they change nothing in the project.

**The tab Materials** always works on the group picked in 3 Looks (its name is in the window): pick another group in
3 Looks and the window follows, so you can walk through the groups with the window open.

- **The names** read whole: a name too long for one line goes on a second line (both lines are the same button), and
  no two buttons read the same. In a narrow panel the cells get wider instead of the names shorter. Point at a
  name to see its full name and what the material is.
- **The pictures**: every material on the same small block with a knurled knob and a round cap – metals, paints,
  plastics, glass, finishes. A paint or coloured plastic is pictured in a typical colour; a small square in its
  corner shows the colour your group has now (that is the colour it gets).
- **The Fresing mark** (a small ball with a chequered pattern next to a name): in a project that uses the
  [Fresing assets pack](#assets-pack), this material's look comes from the pack; its picture is the pack's. Without a
  pack nothing of it shows.
- **Filters** on the left: **Find** (words in the name, description or tags: "blue gloss", "knurl"), **Source**
  (Built-in, This project, your company's and department's folders, Mine), **Material** (Paint, Steel, Stainless,
  Aluminium, Other metals, Fastener finish, Plastic, Rubber, Glass & clear, Light, Fabric, Other), **Colour** ("Any
  colour (the group's)" = paints that take your colour, or white, grey, black, red … metal-coloured) and **Look**
  (gloss, satin, matte, brushed, machined / turned, polished, textured, knurled / patterned, see-through, glowing,
  weathered). **Show all** clears them. **Size** makes the pictures larger or smaller.
- **Click a name** to preview a material before using it. The picture, source, tags and description show on the right.
  **Click it again within a second**, or click **Use for** followed by the group name, and the group gets it – every part and painted face of the
  group changes at once. A paint keeps the group's colour; change it right there (**Colour**), and **Wear**.
- **The star** next to a name (or **Add to this project**) puts the material on **This project's materials**: the
  row of small pictures in 3 Looks above Material. A click there gives the picked group that material; the **×**
  takes it off the list (groups that use it keep it). Materials the groups use show there too, with a link mark.
  The list is saved with the project and in a **template** (3 Looks > Templates): a company template can carry its
  standard list.
- The ready-made materials of before (paint RAL 7035, black matte plastic, tinted grey glass …) are built-in
  entries of the window, each with its colour.

<a id="blendkit"></a>
#### Blendkit

**Blendkit** (blendkit.com, once called BlenderKit) is a large library of models, materials and 360° photos. It is a
separate add-on from Blendkit that you install yourself and sign in to with your own Blendkit account; this app never
installs it, never talks to Blendkit's server and never opens its helper program.

Under the **Source** list of the [Assets window](#assets-window) there is one line:

- **Blendkit  Get…** – their add-on is not on this PC. **Get…** opens Blendkit's own page in your browser, where you
  install it. Free assets need no account; paid plans are per seat.
- **Blendkit  Open** – their add-on is installed. **Open** shows all of Blender (the same as *Show all of Blender* in the
  Fresing menu), opens the 3D view's side panel and picks their tab **Blendkit**: search and drag and drop work there,
  as they do in Blender. **Back to the Fresing window** (Fresing menu) returns.

What you download from Blendkit shows in the Assets window as **Blendkit (on this PC)**, on the tab of its kind (Props,
Materials, 360° photos), with the licence their file says: **RF** (Royalty Free) or **CC0**; a file that does not say
shows "see Blendkit". The licence is read by a small helper Blender in the background (an empty project; a second or
so for all files), so your project is never touched and the window does not stutter on a big model. The app only reads
their download folders (`blenderkit_data` in your user folder, and the folder
beside your project) – nothing is changed there. **Use** works as for every other source. A Royalty Free asset may
be part of a project you send to a customer, but not of a public web page or Viewer file: the check before a project
leaves the PC asks about it.

**Company IT:** Blendkit's add-on runs its own helper program, sends usage data unless you switch that off in its
settings, and keeps its downloads in `blenderkit_data` and next to your projects. The set-up file's `"assets":
{"online": false}` hides this line and the source.

<a id="adjust-a-look"></a>
**Adjust a look: a few plain sliders**

Every ready-made look can be changed without knowing anything about nodes. In the Assets window (tab Materials), pick the material
the group uses (or click a name twice to use it): under the **Use for** button a box **Adjust** shows the sliders that
mean something for that look, and the group's parts change while you move them.

- **Colour** (paints and coloured plastics: a RAL code, a hex colour or the magnifier's list), **Shine** (left duller,
  right shinier; the middle is as made), **Metal ↔ paint** (left more like paint or plastic, right more like bare
  metal), **Wear and edges**, **Rust** (only where steel rusts), **Dirt** (dust and grime in soft patches),
  the pattern's own settings for a finish (**Pitch** / **Size**, **Angle** …), **Relief** (how strongly the surface's
  texture shows: 0 smooth, 1 as made, 2 twice as deep) and **Clear coat** (a clear lacquer on top).
- The sliders stay inside safe limits: nothing turns black, mirror-perfect or glowing.
- The large picture on the right is made again with your changes a moment after you stop (a few seconds, in the
  background; "Making the picture of your changes…" says so meanwhile).
- **Reset** puts the look back as the material came: the sliders, Wear, Rust and the pattern's settings. A paint keeps
  the colour you gave the group.
- **Save as my material…** keeps the adjusted look as your own material (with every slider you moved); another group
  that uses it gets the same sliders.
- Picking another material starts its sliders as that material comes (a built-in: all in the middle / at 0).
- **Open in the shader editor** (only in the workspace **Full access**): the group's material opens in Blender's own
  shader editor, in a window of its own. The node **FR adjust** holds the same sliders under the same names (Shine,
  Metal ↔ paint, Dirt, Relief, Clear coat); the nodes before it are the ready-made look. A change in the app (another
  material, colour, Wear) builds the nodes again: to keep your own node work, save it with **From a Blender
  material…**.
- **Slower to render**: a small clock next to a name in the window marks a look that takes clearly longer to render
  than plain paint (measured: 1.5 × or more); the picked material says how much. Moving the Adjust sliders costs
  next to nothing.

<a id="own-materials"></a>
**Your own materials – and your department's and company's**

- **Save as my material…** keeps what the picked group shows now – its material, colour, wear, rust, a
  finish's settings and the Adjust sliders – as a material of your own: give it a name and a line of description. It goes into your
  Materials folder (Fresing Settings > Locations > Materials; when you may write to more than one, you choose). The
  group then uses it, and every project lists it under **Mine**. Its picture is made in the background (a few
  seconds; the app does not wait); **Make the picture again** makes it once more.
- **From a Blender material…** is for users who build materials in Blender's own shader editor (Fresing > Show all
  of Blender): pick a material of the project, give it a name. It is kept as a Blender file in its own folder.
  When a group uses it, it is **copied into the project** (not linked), so the project still renders on a PC
  without that folder. Its colour and wear come from the material itself (the group shows "its own look, made in
  Blender"). If it uses picture files that are not packed into the project, the window says so: on another PC
  they are missing – File > External Data > Pack Resources packs them first.
- **One folder per material**: `material.json` (name, tags, description, author, the built-in it starts from and
  what it changes, including the Adjust sliders you moved), `picture.png`, and for a Blender material `material.blend`. Copy the folder to give the material
  to a colleague; **Show in folder** opens it.
- **Your company's and your department's materials** come from the Materials folders of their set-up (Fresing
  Settings > Locations): each is marked with its badge, and the same name in two places shows twice. A folder on a
  server that does not answer is never waited for; **Look in the folders again** reads them once more. A broken
  material folder (a file that cannot be read, made by a newer version) is listed greyed with what is wrong, never
  used.
- **A project keeps a copy** of every own material its groups use (and of the ones on its list): it renders on a PC
  without the folder, and the window then lists it under **This project**. Paint schemes, the render queue's paint
  schemes, model updates, rule sets and the Web 3D model see an ordinary group.
- **Fresing Settings > Materials** says where Save as my material saves, how many materials each folder has, and
  which folders have a problem.

<a id="texture-folder"></a>
**A texture folder of your own**

On the tab Materials, **Add my own: a texture folder…** turns a folder of texture pictures – as Poly Haven,
ambientCG and most texture sites hand them out – into a material of your own:

1. Pick the folder (it may hold one more folder level, e.g. a zip unpacked into a folder of its own).
2. The app recognises the pictures by their names: colour (`_diff`, `_col`, `_color`, `_albedo`), roughness (`_rough`),
   gloss, metal (`_metal`), ambient occlusion (`_ao`), height (`_disp`, `_height`) and normal pictures (`_nor_gl`,
   `_nor_dx`, `_normal`) – upper or lower case, `.jpg`, `.png` or `.exr`. When the folder has the same texture in
   several sizes (1k, 2k, 4k), it takes 2k.
3. It asks one thing: **Real size of the texture** – how many metres one picture covers on a part. It reads it from
   the folder's name when it is there ("Planks 50 cm", "concrete_2m"); else 1 m.
4. **Add**: the material is in your Materials folder (**Mine**, or your department's or company's when you may write
   there and chose it) with a picture of its own, ready for any group.

The pictures are laid on the parts from three sides (box mapping, as the assets pack's looks do) at the real size, so
no part needs to be unwrapped; the height picture gives the relief. A normal picture is kept with the material but not
used: it needs an unwrapped part. The pictures are packed into the material, so a project that uses it opens on any PC.
A folder without a colour picture is refused with one line why; nothing is ever written over.

<a id="poly-haven"></a>
### Poly Haven: free 360° photos, textures and models

**Poly Haven** (polyhaven.com) gives its 360° photos, textures and models away under CC0 – free for any use, also in
work for clients. The Assets window lists them as a source of their own on the tabs **360° photos**, **Materials** and
**Props**; every picture says **from Poly Haven** with the badge **CC0**. Poly Haven is an independent site: it does
not make, check or support Fresing Render.

- **When it asks the internet.** Only while the Assets window is open on one of those tabs: it reads Poly Haven's list
  of that kind once (at most once a day; a list read earlier is kept on this PC) and the small pictures only of the
  tiles you see. **Find** searches that list on this PC – your search words are never sent. A file is downloaded only
  when you press **Use** or **Keep…**, and is kept on this PC for the next time.
- **360° photos**: a picked sky shows **1k · 2k · 4k** (2k is set: sharp enough as a background, quick to download;
  4k for close-ups of a sky). Use downloads that one file and makes it the background and the light, packed into the
  project as every 360° photo.
- **Materials**: Use downloads the texture's pictures (2k) and makes it a material as [a texture folder of your
  own](#texture-folder) does, at its real size as Poly Haven gives it; the group gets it at once.
- **Props**: Use downloads the model and puts it beside the machine at its real size, its pictures packed into the
  project; a size that does not fit gets **Make it 1:1** as every prop.
- **Keep…** copies a downloaded item into your own folder (Mine …), with an asset.json that says where it came from:
  it stays usable offline and if Poly Haven ever drops it.
- **Without internet** the source shows one grey line ("Poly Haven: not reachable now – what is on this PC can still be
  used"); what was downloaded before still works. Nothing waits and no window pops up.
- **Switched off**: with Blender's online access off ([Allow online access](#allow-online)) or a company set-up with **Only
  Fresing + own assets** ([assets in a set-up file](#setup-assets)) the app sends Poly Haven nothing at all.

<a id="ambientcg"></a>
### ambientCG: free textures and 360° photos

**ambientCG** (ambientcg.com) gives its materials and 360° photos away under CC0 – free for any use, also in work for
clients. The Assets window lists them as a source of their own on the tabs **Materials** and **360° photos** (ambientCG
has no models); every picture says **from ambientCG** with the badge **CC0**. ambientCG is an independent site, run by one
person: it does not make, check or support Fresing Render – and the app treats its server gently.

- **When it asks the internet.** Only while the Assets window is open on one of those tabs: it reads ambientCG's list of
  that kind once (at most once a day; the list is kept on this PC) and the small pictures only of the tiles you see.
  **Find** searches that list on this PC – your search words are never sent. A file is downloaded only when you press
  **Use** or **Keep…**, one at a time, and is kept on this PC for the next time.
- **Materials**: Use downloads the texture (2K, the smaller JPG pictures), takes out the colour, roughness, metal,
  ambient-occlusion and height pictures and makes a material as [a texture folder of your own](#texture-folder) does –
  box-mapped, **1 m per picture** (ambientCG does not say a real size; set the right one with the material's size if
  it looks too big or small). The group you picked it for gets it at once; the pictures are packed into the project.
- **360° photos**: a picked sky shows **1k · 2k · 4k · 8k** (2k is set); Use downloads that one file and makes it the
  background and the light, packed into the project as every 360° photo.
- **Keep…** copies a downloaded item into your own folder (Mine …), with an asset.json that says where it came from
  (the short link `ambientcg.com/a/<name>`): it stays usable offline and if ambientCG ever drops it.
- **A credit** is appreciated by ambientCG, not required. Under the picked item **Copy credit line** puts their line on
  the clipboard: "Created using <name> from ambientCG.com, licensed under the Creative Commons CC0 1.0 Universal
  License."
- **When ambientCG is down or slow** the source shows one grey line ("ambientCG cannot be reached right now – what is on
  this PC still works."); what was downloaded before still works. The app then waits 10 minutes before it asks again,
  then 20 … at most 6 hours. Nothing waits and no window pops up.
- **Switched off**: with Blender's online access off ([Allow online access](#allow-online)) or a company set-up with **Only
  Fresing + own assets** ([assets in a set-up file](#setup-assets)) the app sends ambientCG nothing at all.

<a id="finishes"></a>
### Finishes: knurls, spun ends, plate patterns, blasted metal, textures

<img src="img/finishes_sheet.jpg" alt="The 23 finishes close up on the finishes test model">

**Finishes** are ready-made materials with a pattern of their own: a knurled knob, the rings of a spun
cap, a tread plate, a perforated sheet, a moulded plastic texture. Pick one as a group's **Material**
(they are in the lists with the other metals, plastics and paints, and in the Assets window).
Nothing else to set up: the pattern finds its own direction and size on every part, without UV maps,
and looks the same on every copy of a part and after a model update.

- **On round parts** – the pattern follows each round face of the part: **Knurled, diamond** and
  **Knurled, straight** (knobs, thumb screws, handles; the end faces get fine rings), **Rubber, moulded
  grip pattern** (handles), **Spun metal** (rings round the centre of caps and discs: the radial highlight
  moves round as the light moves), **Faced end, spiral** (the faced end of a turned part, turned rings on
  its round faces), **Honed bore** (the honing cross-hatch inside bores, turned rings outside).
- **Sheet and plate patterns** – in the part's own directions: **Tread plate**, **Perforated sheet** (round
  holes or slots, see-through), **Expanded metal** (see-through), **Scraped machine ways** (the half-moon
  flaking), **Plastic grille, fine holes** (see-through), **Plastic, moulded cross-hatch** (follows curved
  shells), **Fabric, woven** (speaker cloth).
- **Carbon fibre** and **Perlage** – see [Carbon fibre](#carbon) below. Perlage (engine turning): brushed
  circles laid in rows, each later spot over the earlier ones, each with its own swirl and highlight; on
  stainless, aluminium or brass, **Spot size** 4 mm.
- **Grains** – a 3-D grain without a direction: **Bead-blasted metal**, **Steel, shot-blasted** (before
  paint), **Paint, hammertone**, **Paint, wrinkle finish**, **Paint, anti-skid** (decks, walkways),
  **Plastic, spark-eroded texture (VDI 3400)**, **Plastic, leather grain**, **Plastic, soft-touch**,
  **Hot-dip galvanized, spangle** (large zinc crystals), **As-cast** (sand-cast aluminium or iron).

**A finish's own settings** sit under the group's material – only the ones it has:

- **Metal** – the metal under the finish (a knurl on steel, stainless, aluminium or brass; tread plate on
  aluminium, galvanized or steel …). Paints and plastics take the group's **Colour** instead.
- **Kind** – bead-blasting **Fine / Medium / Coarse**, **Round holes / Slotted holes**, the **VDI 3400 class**
  (24 fine … 36 coarse), the cast metal (**Aluminium / Iron**).
- **Pitch**, **Feed**, **Hole size**, **Grain size**, **Mark size**, **Crystal size** … – the size of the
  pattern in mm (a diamond knurl 0.8 mm, a tread plate 25 mm). Tread plate and scraped ways keep a size that
  fits the web 3D model's tiles (25 mm stays 25 mm, 12 mm becomes 11.8 mm).
- **Angle** – of a diamond knurl's grooves (30° is usual), of the honing cross-hatch, of a moulded grid.
- **Strength** – how far spun metal's highlight stretches.

**Far away a pattern fades by itself** to the look it averages to: a 0.8 mm knurl is crisp in a close-up
and a calm, slightly duller metal on a machine 10 m away – no flicker, no moiré. The app works this out from
the camera and the picture size; nothing to set.

Good to know:

- The round-part finishes use the round faces the STEP file has. A knob made of flat facets in CAD gets no
  knurl on them (the end faces still get their rings).
- Tread plate, expanded metal and the grille are relief in the material: the plate's outline stays flat.
  The see-through finishes (grille, perforated, expanded) put their holes on the part's two large faces only –
  the sides of a plate stay solid. On a thick part (a vent or speaker grille drawn as a solid plate) you see
  straight through the holes of the face you look at; a thin sheet also shows its back face's holes, as a
  real sheet does at an angle.
- In the **web 3D model** the fine finishes (knurls, spun, blasted, VDI, fabric, carbon, perlage …) are exported
  as their average colour and shine; the coarser ones (tread plate, perforated, expanded, hammertone, spangle,
  leather, scraped …) as a texture.
- A rule set or a paint scheme keeps a group's material and colour; a finish's own settings start at their
  defaults there.

<a id="carbon"></a>
### Carbon fibre

<img src="img/carbon.jpg" alt="Carbon fibre on a cup, a tube with a cone, a folded U-panel and a free-form hood">

**Carbon fibre (twill / plain weave)** is a material like the others (in **Other**, or in the Assets window:
search "carbon"). The weave lies on **every CAD face of its own**: round the round faces (a whole
number of tows round a tube, so they meet without a seam), draped over a dome from its middle, flat on flat
faces – and it runs on across a fold or a bend into the next face, as a draped ply would. It never switches
direction in the middle of a curved face (the 45° seam other programs show). Where two faces cannot continue
each other (the end of a tube against its round side, the flat top of a cup) the weave meets as at a ply
joint, where a real part has one too.

- **Kind** – **2x2 twill** (the usual diagonal look) or **Plain weave** (a calm chequer).
- **Tow width** – 2 mm for the common 3K cloth; 1–8 mm.
- **Gloss** – 1 = a glossy clear coat, 0 = matte. The weave shows under the clear coat; each tow's
  highlight runs along its fibres, so neighbouring tows shine in turn as the part or the light moves.
- Far away it becomes an even dark grey with a soft sheen.
- It needs the part's CAD faces (a STEP model); a mesh model shows the weave on its own flat faces.

<a id="rust"></a>
### Rust

<img src="img/rust.jpg" alt="Rust on bare steel, cast iron, painted and galvanized steel; stainless and aluminium stay clean">

**Rust** is a slider under a group's **Wear** (0 = none, 1 = heavy), only where it is logical:

- **Bare steel and cast iron** (machined, ground, raw, cast iron, a steel knurl …): rust patches 10–40 mm
  that start in the corners; a little gives a thin brown film (flash rust), a lot flaking rust.
- **Painted steel**: rust only where the paint is worn through – at the edges and scratches Wear makes (a
  higher Rust wears a little more off) – with short streaks running down the sides below.
- **Galvanized and zinc-plated steel**: red rust only where the zinc is worn, dull white rust on the zinc.
  Chrome and nickel plating: red rust only where worn.
- **Stainless steel, aluminium, brass, copper, plastics, glass**: no slider – the row says why (stainless
  steel does not rust, aluminium only greys …).

It is the same rust as the marine streaks and the welds: welds on the group's parts follow the slider (a
bare steel weld and its heat zone rust first). Rust in corners and at worn edges shows in Cycles; in the
web 3D model the rust patches of bare steel keep their colour, the corners and edges do not.

<a id="condition"></a>
### How worn, how dirty

<img src="img/condition.jpg" alt="The same sample crane brand new, used, and old and rusty">

**3 Looks > How worn, how dirty** says how old something looks: the thing you picked, a group, or the whole scene. It works for
machines, cranes, lifting gear, your own CAD models and workshop furnishings. Outdoor fittings on a building
share a choice. **Brand new** removes the wear. **Used** shows rubbed paint and dirt where the surface collects it.

<img src="img/panel_3_wear.png" alt="The panel How worn, how dirty: for whom, the ready ones, six sliders">

1. Click a part in the 3D view.
2. Say what it is for: **Picked** (only what you picked), **Group** (the whole machine; the button under it offers its
   sub-assemblies, your own groups and the lifting gear of a load), or **Scene** (everything in the project).
3. Click a ready one: **Brand new**, **Nearly new**, **Used**, **Worn**, **Old and rusty**, **Dusty from the store** or **Muddy
   from the site**.
4. Drag the sliders to change it. The 3D view follows. Untick a slider for none of it; it keeps its place for later.

| Slider | What it does |
| --- | --- |
| **Paint worn off** | chipped edges, scratches and slide marks down to the bare steel |
| **Rust** | rust in patches and streaks, only where steel can rust |
| **Faded** | paint gone pale and dull, rubber gone grey |
| **Dirt and mud** | mud and road dirt, from the ground up |
| **Dust** | dust on everything that looks up |
| **Grease** | a dark, greasy film on winches, ropes and what slides |

**Differences** makes things of one kind unlike each other: at 0 all are alike, higher up one has hardly any rust and the next a lot.

- **The nearest choice wins**: a part's own, then its sub-assembly's or machine's, then its group's, then the scene's. The line
  under the buttons says whose choice you see ("Follows the scene"). The round arrow beside it takes this choice away, so that it follows again.
- **Everything in it follows** takes away the choices of single parts inside the machine, group or scene.
- **Make a group of the picked** puts any parts or machines in a group of your own. Type its name in the field that appears; the
  cross takes the group apart.
- **Show wear and dirt**, at the top: untick it to see everything brand new, in the view and in pictures. Your choices stay.
- **What it starts with**: your imported CAD models are brand new. Cranes, lifting gear and boxes from the app's library start
  nearly new, with a little dust. As soon as you choose something for the scene, both follow the scene.
- **Every part wears its own way**: boom and outrigger sections get bright slide marks, tracks and sheaves are rubbed bright on
  their edges, winches are greasy. Rust comes first at the exhaust, the outrigger feet, the lugs and pins and the frame; glass,
  tyres, wood and a chrome cylinder rod never rust. The app goes by the part names, and by the look for a name that says nothing.
- **The hoist rope** of a crane gets old, dark grease and rust in stretches, which travel with the rope.

The material groups keep their own **Wear** and **Rust**. A new colour on a worn machine is worn too, and a copy and a model update keep
the choice. **Brand new** gives the exact look from before. Dirt stays on a part when the machine moves. Chipped edges show in rendered
pictures, not in the Material preview. The 3D web page gives every worn part one duller, browner tone, without spots and streaks.
A close shot of a worn machine takes longer to render, up to about twice as long; when all is brand new it costs nothing extra. **8 Lifting plan >
Equipment** has the same ready ones for the crane picked there (**Condition**) and for the lifting gear of a load.

<a id="wear-areas"></a>
### Wear in one area – rust where the water came

To keep a mark on the part of a machine that went into the sea, build the animation first. You can be back on deck when you add the wear.

1. Click a part of the machine. Open **3 Looks > How worn, how dirty > Wear in one area**.
2. Click **Where the water came**. The app reads every frame, then takes you back to the frame you were on.
3. Choose **Under water** for a dull surface with patches of growth and less dust. For extra rust just above the line, click **Where the water came** again and choose **Splash zone** on the second area.
4. Switch to **Material preview** or render a picture. The mark stays on the machine when you move it. After changing the animation or the sea, click **Read water again** for each water area you want to update.

<img src="img/wear_area_sea.jpg" alt="The blue sample frame halfway into the sea beside the deck">
<img src="img/wear_area_deck.jpg" alt="The frame back on deck with more rust low down and a broken band just above the water line">

Here the two areas show what repeated dips can look like. The mark is there throughout the film. The app samples wave height at each part’s centre and keeps the highest reach at its centre and corners. One long part can span several waves, so the line is an estimate.

- **Below a height** puts a level on the machine. Click **Place in view**, drag the outline to the height you want and release. **Esc** cancels. You can also type **Height**, measured from the machine’s origin.
- **In a box** and **In a ball** let you place the centre the same way. Type the full sizes of the box or the radius of the ball. Try **Rubbed by a cable** or **Walked on**.
- **Chosen parts** takes the parts you picked on this machine. Pick an assembly to include its parts.
- **New to old** sets the age of this area. Try 20% for the first chips and scratches, 50% for a thin film of rust and 90% for blisters and flaking steel. Only **Where the water came** adds salt and growth by age. Zero takes away the area’s finish and leaves the ordinary look underneath.
- Open **More** to change one of twelve finishes. For just one, move **New to old** to zero first, then raise that finish. **Salt at the water line** follows the boundary of a level, a box or a ball. On chosen whole parts it leaves salt all over. **Growth and slime** covers patches inside.
- A slide follows its joint or the long side of the part. On a wheel the marks go round. The app estimates contact from the shape and name. Runs start under nearby bolts, rivets and seams that are separate named parts. For a plain plate with no fixings, try **Blistered paint**. Stainless steel, aluminium and rubber do not get orange rust.
- Moving **New to old** again replaces the separate amounts. The four quick settings and **Less or more than the rest** switch to the six ordinary sliders instead. Positive values add wear and negative ones take it away. Zero leaves that slider alone.
- **Soft edge** sets the width of the change. **Ragged edge** breaks up the outline. Whole parts need no edge.
- Click an area in the list to change it. Use the arrows to change the order. The last area that changes a slider wins where areas overlap. **Remove area** leaves the others in place.

<a id="rule-sets"></a>
### Rule sets

<img class="panel" src="img/panel_3_rule_sets.png" alt="The rule set at the top of 3 Looks, changed, with Manage rule sets open">

A **rule set** is one way of naming and sorting: the sorting rules, the material of each group, and the
group names. Make one for your company, and one for each client whose STEP files use other names. Each
project uses one rule set, shown at the top of 3 Looks next to **Rule set**. **Standard** is built in
and cannot be changed; make a copy to change it.

**Make your own rule set**

1. Open **Manage rule sets** and click **Copy…**. Type a name, for example your company, and click
   **Save**. The project now uses the copy.
2. Change what you want: group materials (above), [sorting rules](#rules), **Make it a rule** in
   [Find & sort parts](#find).
3. The row under **Rule set** turns red: **Changed in this project**, with **Save changes** next to it
   (**Save as new…** for Standard). Save changes puts the changes into the rule set, so other projects
   can use them; **Manage rule sets** lists what differs and has **Save as new…** to make another rule
   set of it. Changes you do not save stay in this project only. (The row is always there – "No changes
   in this project" – so the groups under it never move when you pick a material.)

**Switch a project to another rule set**

1. Click the name next to **Rule set** and pick another rule set.
2. A window first shows what will change: how many parts change group, which groups are new and which
   go away, how many parts are unsorted now and after. Click **Switch**.
3. The parts get their new groups and the groups their new materials. Parts you put in a group by hand
   stay where they are. <kbd>Ctrl</kbd>+<kbd>Z</kbd> goes back.

**More in Manage rule sets**

- **New, empty…** starts a rule set without rules: every part goes to Unsorted, and you build it up
  with Find & sort parts and **Make it a rule**.
- **Rename…** and **Delete…**. Projects that use the rule set keep their own copy of it.
- **New projects**: the rule set every new project starts with (also in Edit > Preferences >
  Add-ons > Fresing Render, **Default rule set**).
- Rule sets are files in the **Rule sets** folders of [Locations](#locations): the company's, a department's and
  your own, so colleagues use the same ones. The list shows them all, each with its badge (**Acme · Company**); the
  same name in two folders is listed twice. **Save as new…** asks where when you can write into more than one
  folder (your own first). **Show in folder** opens the folder new ones go to.

**Good to know**

- A project keeps its own copy of its rule set, so it opens the same on another PC or when the shared
  library cannot be reached.
- When a colleague saved a newer version of your rule set, a box says "The library has a newer version
  of …": **Load it…** takes it over. **Save changes** warns you before it replaces a colleague's newer
  version.
- A rule set that is only in this project (for example after its file was deleted) shows "Only in this
  project" with **Save to library…**.
- Projects made with an older version open unchanged: their rules become a rule set called "From this
  project" (or Standard, when they were never changed).
- A [template](#schemes) remembers its rule set by name and keeps a copy: loading it uses the rule set
  from the library when it is there, otherwise the template's copy.

<a id="faces"></a>
### Paint faces

<img class="panel" src="img/panel_3_faces.png" alt="Paint faces, with one face of the boom painted">

To paint just one face of a part, open **Paint faces** under **3 Looks**. Use it for an end face, a coloured
edge strip or a label area.

1. **Paint with**: the group whose look the faces get. Empty: the group selected in the list above.
   For a new colour, first add a group with **+** and give it its material.
2. **Only this copy**: tick it to paint only the copy you click. Unticked, every copy of the part gets
   the same painted faces.
3. Click **Paint faces…**, then click faces on the model. A click paints the whole CAD face under the
   mouse; <kbd>Shift</kbd>+click gives a face back the look of its part. You can still turn and zoom
   the view. <kbd>Enter</kbd>, <kbd>Esc</kbd>, a right-click or **Done** ends and keeps what you
   painted. Each click is one step of <kbd>Ctrl</kbd>+<kbd>Z</kbd> – also while you are still painting –
   and <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd> brings it back. Undo back to before your first click
   ends painting.
4. Click a part to see its painted faces under the button. **Other group…** gives a set of faces the
   look of another group. **Whole part** makes them look like the rest of the part again. **Only this copy**
   applies to both buttons.

Faces painted in CAD are listed the same way. A sorting rule on their colour can give them another
material, for example "CAD colour is #C0C0C0 → Anodised"; only colour and CAD-material rules act on
single faces. A model update keeps the painted faces of parts whose faces did not change.

<a id="decals"></a>
### Logos & stickers

<img class="panel" src="img/panel_3_decals.png" alt="Logos & stickers, with the type plate on the base opened">

Puts a logo, text, a type plate or a sticker on the machine itself. It lies on the face like a real
sticker, moves with its part (joints, animations, exploded views) and hides with it.

<img class="wide" src="img/decals.jpg" alt="The test crane with text on the boom, a type plate, a warning sign and a CE mark">

1. **Picture / Text / Sticker**: what goes on.
   - **Picture**: a logo or picture file. A PNG with a see-through background looks best; a JPG works
     too. The button right of the field lists the logos in the library (below).
   - **Text**: type it; `|` starts a new line, as in `Fresing|CNC 400`.
   - **Sticker**: ready-made, drawn by the app: CE mark, type plate, warning signs (general, hand
     crush, electricity, hot surface, hanging load), a straight arrow and a turning arrow.
2. **Only this copy**: tick it for something that differs per copy, such as a serial number.
   Unticked, every copy of the part gets it (a type plate on a bought motor).
3. Click **Add decal…**, then click the spot on the model where its centre goes. It lands flat on
   that face, upright. On a round face (a cylinder barrel, a drum, a tank) it wraps round like a real
   sticker. Before you click, the face under the mouse lights up and the note says "lies flat" or "wraps round".
  <kbd>Esc</kbd> or a right-click cancels.

Click a part to see its decals. The dot opens a decal's settings, the eye switches it off (it is kept,
but not shown or rendered) and × removes it (<kbd>Ctrl</kbd>+<kbd>Z</kbd> brings it back).

- **Move with the mouse**: the decal follows the mouse over its part, also onto another face of it.
  The mouse wheel turns it (15° a step, with <kbd>Shift</kbd> 5°), <kbd>Ctrl</kbd>+wheel makes it
  bigger or smaller. Click to put it down; <kbd>Esc</kbd> puts it back where it was.
- **Fit to face**: as big as fits on its face, centred on it. **Upright**: turned upright again.
- **Width** and **Height** in mm (with **Keep proportions** the other one follows), **Right** and
  **Up** move it on the face from the spot you clicked, **Turn** turns it, **Mirror** swaps left and
  right.
- **See-through**: 0 is a solid sticker. **Finish**: Matt, Satin, Gloss or Metal (a printed aluminium
  plate).
- Text and stickers: the **Colour** of the letters or symbol, and a **Background** and a **Border**,
  each on or off with its own colour. Text and type plates: the **Font file** (the button on the
  right lists the fonts on this PC). A type plate has Company, Type, Serial no., Year and Weight, and
  a small CE mark.
- Pictures: **White see-through** makes a white background see-through (for JPG logos).
- **Put it on this copy only** / **Put it on every copy** moves the decal between the two.

**All decals in this project** lists every decal; a click on one clicks its part. **Library of logos
and stickers**: put your logos as PNG files in the folder `Logos`, and stickers of your own in
`Stickers` ([Locations](#locations): your own, and the company's and department's – each picture shows its badge).
They then show in the list next to Picture. The panel has two rows, **Logos** and **Stickers**, each with
**Show in folder**, which opens your own folder of that kind.

Good to know:

- In the normal view (Solid) a decal shows as a see-through coloured patch. The picture itself shows
  in Material Preview and in renders.
- Pictures are kept inside the project: renders in the queue and the project on another PC have
  them, also when the picture file is gone.
- A model update keeps decals whose spot is still on the part, also when the part changed elsewhere.
  A decal whose face moved is switched off and named in the update report: open it, click **Move
  with the mouse** and click its new spot.
- A [template](#schemes) keeps the decals with the names of their parts: used on another machine, it
  puts them on parts with the same name, where the spot lies on the part.

<a id="welds"></a>
### Welds

<img class="panel" src="img/panel_3_welds.png" alt="3 Looks > Welds with a weld opened: its seams, size, metal and finish">

Lays a real weld bead where two parts meet – picked like Inventor's welds: the faces of one part, then the faces
of the other, and a bead is laid on every line where the two sets meet. Steel, stainless or aluminium, painted
over or bare, rusty where it would be. The bead moves, hides, fades and is sliced with its part.

<img class="wide" src="img/welds.jpg" alt="Welds on the test weldment: painted, MAG with spatter, rusty, stainless with heat tint, pickled, aluminium and ground flush">

1. Click **Add weld…**, then click the faces of the **first part** – the bead moves with this part.
   A click picks that face; <kbd>Shift</kbd>-click adds a face or takes it away again. Picked faces turn blue,
   the face under the mouse magenta.
2. Press <kbd>Enter</kbd> (or **Next** in the panel), then click the faces of the **part it is welded to**
   (orange). The seams where the two sets meet show in the view at once, in green.
3. The panel lists the seams with a tick each (length, fillet / butt / all round, the corner's angle). Untick
   the ones you do not want – for a fillet on one side only, untick the other side. Press <kbd>Enter</kbd> or
   **Done**. <kbd>Esc</kbd> or a right-click cancels.

**The quick way**: select two parts (click one, <kbd>Shift</kbd>-click the other) and press **Weld two parts**:
every line where they meet gets a bead, each seam with a tick. Or right-click a face and choose **Weld to another
part…**: that face is the first part's face.

Where the parts meet: faces that touch, or with a gap up to 2 mm (a root gap, a loose fit in the CAD model; change
it with **Gap up to** under Seams). A plate on a plate, a gusset in a corner, a tube in a plate's hole (all round),
a coped tube on a tube (the saddle), a tube pushed through a plate without a hole, two plates edge to edge (a butt
weld) – each is found the same way. Faces lying on each other (the inside of the joint) never get a bead.

Click a weld in the list to see its settings:

- **Seams**: the ticks, **Gap up to**, **Find seams again** (after you moved a part) and **Pick again**.
- **Kind**: As found (a fillet in a corner, a butt where two faces lie flush), Fillet or Butt. **Size a**: the
  throat of a fillet, as on a drawing ("a5"); it starts at half the thinner plate. **Cap width** for a butt weld.
  **End craters**: a small dip where the bead starts and stops. **Intermittent**: pieces of **Piece** length every
  **Pitch**.
- **Metal**: From the parts (their looks: stainless, aluminium, else steel), or chosen. **Process**: MAG for steel
  (even ripples, a blue-grey oxide), TIG for stainless and thin aluminium (fine ripples), MIG for aluminium (wide
  "stacked coins", a sooty band beside it), Stick for steel (coarse, darker).
- **Finish**: **As welded**; **Painted** – the bead and its heat zone take the paint of the part you choose under
  **Paint of** (it starts painted when a part is painted); the ripples show through the paint, and with Wear the
  paint goes first at the bead's edges; **Ground flush** – no ripples, a brushed band.
- **Heat tint**: the colours the heat leaves beside the bead – stainless straw, purple and blue bands, steel a
  narrow blue-grey. **Pickled** (stainless): cleaned after welding, no tint, a matt bead. **Spatter** (MAG, stick):
  small drops beside the bead.
- **Rust**: a bare steel weld and its heat zone rust first, more than the plate; a painted weld only where Wear
  took the paint off; galvanised parts rust where the weld burnt the zinc, unless **Zinc sprayed after welding**;
  stainless only gets a faint tea stain (none when pickled); aluminium never rusts.
- Two different metals welded: a calm note says so. The eye in the list hides a weld; **Remove** takes it away.

Good to know:

- **Motion**: the bead goes with the first part. When a joint moves one welded part and not the other, the weld says
  "These parts are welded but move apart" with **Make them move as one**: the second part joins the first part's
  joint (or leaves its own when the first part stands still).
- **Model update**: a weld finds its faces again on the new parts. A weld whose faces or part are gone stays in the
  list, marked "Weld lost its faces – pick again", and is named in the update report: press **Pick again**.
- Hidden parts, the X-ray look, fades and the [Slice](#slice) take the weld along. The clash check leaves welds out.
- The [web 3D model](#web3d-welds) shows the welds as the renders do: the ripples along the bead and the heat tint
  beside it.
- In the Client view welds show but cannot be changed.

<a id="weld-copies"></a>
#### Copies take their welds along

Copy a welded subassembly, some welded parts or a whole model (right-click > **Copy**, then **Paste** or **Paste
here**; <kbd>Ctrl</kbd>+<kbd>C</kbd> / <kbd>Ctrl</kbd>+<kbd>V</kbd> – see [Copy and paste](#copy-paste)): every weld
whose **two parts are both in the copy** comes along, with its seams, ticks and settings; its name gets the copy's
number ("BASE PLATE – FIN (2)"). A weld with **one part outside** the copy is left out – the line in the Move / turn
window after the paste names it. <kbd>Ctrl</kbd>+<kbd>Z</kbd> takes the copied welds away with the copy. A copy of a
whole model follows a model update of the original: its welds find their faces again, as the original's do.

<a id="weld-symbols"></a>
#### Weld symbols

Tick **Weld symbols** (under **Weld two parts**; off by default, kept with the project): every weld that is shown
gets an ISO 2553 symbol (system A, as on a European drawing) beside its longest seam – an arrow to the seam, the
reference line with the dashed line, and on it:

- the **symbol**: the triangle of a fillet weld, ‖ for a square butt (plates up to 4 mm), V for a single-V butt;
- left of it the **size** (a5 = throat 5 mm), right of it the **length** in mm, or **n × l (e)** for an intermittent
  weld (n pieces of l mm, e mm between them);
- a symbol on **both sides** of the line (and no dashed line) when the weld is on both sides – a fin welded left and
  right, a double-V butt; a **circle** at the bend when it goes **all round**; a bar over the symbol when it is
  **ground flush**;
- the **tail** (<) with the process number of ISO 4063 – 135 MAG, 131 MIG, 141 TIG, 111 stick – and the weld's
  **number** (its place in the list).

The symbols keep their size on the screen however far you zoom. They are **not in renders** unless you tick **Show
in renders** – then each symbol is a label pointing at its seam, in the label style of the brand kit. A symbol
describes the weld's longest ticked seam; the weld list has all of them.

<a id="weld-list"></a>
#### Weld list

**Weld list…** opens a window with one row per weld: its number (the one on the symbol), the two parts, the type
(fillet, butt, both sides, all round, intermittent), the size, the length of all its ticked seams, the process, the
finish and the symbol. **Export CSV…** writes it as a file that opens in Excel (the metal is in it too). The file
follows Windows' own **list separator** (Settings > Time & language > Region, or the Control Panel's Region > Additional
settings): a Dutch or German Windows gets ";" between the columns and "," as the decimal sign, an English one "," and
"." – so a double-click opens it in columns. Every CSV the app writes (also the PC check's stress table) does the same.

<a id="welds-from-cad"></a>
#### Welds from the CAD file

A STEP file with **solid welds** brings them along: at the import each weld bead in the file becomes a weld in the
list – with the app's looks on the bead (ripples, heat tint, paint, rust) and its size in the weld list and the
symbols – without picking any faces. The import's message says how many ("6 welds from the CAD file"); the list marks
them with the import icon.

<img class="panel" src="img/panel_3_welds_cad.png" alt="3 Looks > Welds with six welds from the CAD file, From the CAD file open">

What comes through, by CAD program:

- **Inventor**: solid welds (fillet, groove) come out of a STEP export as **one part with all the beads** of the
  weldment. The app splits it into one weld per bead; the part itself is left out (its beads are the welds now).
  Inventor's **cosmetic welds** are only drawn on the screen – they are **not in the STEP file**, so nothing comes
  through: weld those with **Add weld…**.
- **SolidWorks**: weld beads are drawn on the screen only – not in the STEP file.
- **Creo** (8 and newer): each solid weld is a body of its own – one weld each.
- **Fusion** and others: a bead the designer drew as a body. Named "Weld …" it is taken by its name; with another
  name it is taken **by its shape** – a long thin body in the corner or the gap between two parts, with a triangular
  or groove section, lying on both. Those are said in the import's message ("found 2 welds by their shape – check
  them") and in the weld's box. Bars, keys, gaskets, screws and folded strips that only look a bit like a bead are left
  alone. At an import this search by shape takes at most 10 seconds (the message says so when it stopped); **Find in
  CAD file** looks without a limit.

What the app reads from each bead:

- the **two parts** it joins (the bead moves with the bigger one); a bead lying on one part or on three is kept and
  says "joins 1 part" / "joins 3 parts";
- the **kind**: a fillet in a corner, or a groove (butt) weld that fills the gap between two plate edges – also a
  **square groove with a root gap** (plate ends a few mm apart, the bead filling the gap; its box says "square groove,
  gap 3 mm" and its symbol is the square butt ‖);
- the **size**: a fillet's legs z1 / z2 on each part and its throat **a** (as on a drawing, rounded to 0.5 mm;
  unequal legs are said: "legs 10 × 6 mm"), a groove's cap width; the **length**; **all round** when it goes round
  a tube or a post; pieces of one line as one **intermittent** weld (n × l (e));
- the **metal**: from the bead's own CAD material (Inventor's weld bead material, e.g. "Welded Steel Mild"), else
  from its parts, as a weld you place yourself. **Painted or bare**: a CAD file does not say – it is painted when a
  part it joins is painted, bare otherwise, as for any weld.

The bead keeps **its own shape from the CAD file** (its exact size), with the app's looks on it and the heat-tint
strips beside it. **Use the app's bead instead** (in the weld's box) lays the app's bead on the same seam, sized by
**Size a** – handy when the CAD bead is drawn coarse; **Use the CAD shape again** goes back. While the CAD shape is
used, Kind and Size are grey: the CAD shape has its own.

**From the CAD file** (a fold above the list, when there are such welds) changes them **all at once**: **CAD shape** /
**App's bead**, **Painted** / **Bare**. **Back to the CAD part** removes the welds that came from the CAD file and
shows the part they came from again; **Find in CAD file** (beside Weld two parts) looks for beads again – after
that, or in a project imported with an older version.

From then on they are welds like the others: in the weld list and the symbols, copied with their parts, moving with
the first part, left out of the clash check, in the web 3D model and the Client view. A **model update** keeps your
changes on a weld whose bead came back in the same place (its new size and length are taken and said), lists a
weld whose bead is gone ("Weld lost in the new model") and adds a new bead as a new weld (said in the report).

A frame with hundreds of welds imports without a long wait: the welds are found and made on all the PC's cores at
once (300 welds: about 7 seconds on a 4-core machine).

<a id="xray"></a>
### X-ray look

<img class="panel" src="img/panel_3_xray.png" alt="3 Looks > X-ray look with the cover in X-ray">

See inside or behind a part in a still picture: an X-ray part is see-through with glowing edges.

1. Pick the **Colour** (light blue by default) and the **Strength** (0.7 by default).
2. Select a subassembly or a part and click **X-ray the selected**; or pick a material group in the list
   above and click **X-ray this group** (the parts in it now).
3. **Selected back to own look** takes the look off the selected parts, **All parts back to own look** off every part. Changing the
   colour or strength changes every X-ray part.

It shows in the rendered view, in pictures and videos (Cycles and EEVEE), and is kept with the project. For a
housing that turns X-ray *during* a video, use a **Fade out** step with **Fade to X-ray** (6 Animation).

<a id="cutaway"></a>
<a id="slice"></a>
### Slice

<img class="panel" src="img/panel_3_cutaway.png" alt="3 Looks > Slice with a plane slice through the pedestal and the boom">

Show the inside of a machine: a slice takes away part of the parts you choose, and the faces where it cuts through
the material are filled with a **cap colour** (a strong red, as on a section drawing). The parts are not changed –
switch the slice off and they are whole again.

<img class="wide" src="img/cutaway.jpg" alt="The test crane with its pedestal and boom sliced open: red hatched cut faces, the pin inside">

1. Open **Slice** under **3 Looks**. Choose **Plane** (the default, cuts the parts in two) or **Box**
   (takes away a corner or a quarter).
2. Select a subassembly (or a part) and click **Add slice: the selected**; or pick a material group in the list
   above and click **This group**; or **Whole model**. The slice goes through the middle of what it cuts and takes
   away the side that faces you in the view (or the camera), so you see the inside at once.
3. Under the list of slices: **Flip** (the other side goes; for a box: everything outside it), the **Cap colour**,
   **Hatch lines** with **Line spacing**, and **Box size** for a box. **Cuts … parts** lists what it cuts: **Add
   selected** / **Add group** adds more, the × takes one out (a gearbox housing sliced, the gears inside whole).
4. Move it: **Select the arrow**, then in the view press **G** to move it or **R** to turn it. The arrow points to
   the side a plane takes away. Or set it in **Place by numbers** (in the model's coordinates). **To the middle**
   puts it back.

Several slices per project are fine; the tick in the list switches one on or off, and the panel header shows how
many are on. Slices are kept with the project, in saved scenes (which are on), in the render queue and through a
model update (**Update to new revision…**, 1 Import).

**A slice that moves in a video.** Each slice has its own slide joint with the same name (**Slice 1** …): the
**Slide** value moves the slice along its arrow (0 = where you put it). In 6 Animation, a **Move joint** step with
that joint slides the slice in – "the housing opens up". Poses keep the slide too.

Good to know:

- Slices show in the rendered view (**Z > Rendered**), in pictures and videos, Cycles and EEVEE. The grey solid view
  shows the parts whole.
- Light falls in through the slice as it would through a real cut; parts inside cast their shadows.
- The cap colour is right for closed solids (every STEP solid is). A part made of open surfaces (a sheet drawn as a
  single surface) shows its inside face in the cap colour.
- Glass and logos/stickers are cut, but get no cap.
- Adding the first slice sets the **Floor gap** (5 Scene & Render) to 0.1 mm, if it was 0: a floor touching the
  bottom of a sliced part would otherwise show through its cut face.
- A slice and a [fade](#animation) work together: a sliced part that fades, fades with its cut faces.

<a id="find"></a>
### Find & sort parts

<img class="panel" src="img/panel_3_find.png" alt="Find & sort parts">

The quickest way to sort the unsorted parts, or to give one kind of part its own look.

1. Type a word of the part name. Several words: all must be in the name. `*` stands for any text, as
   in `M6*20`.
2. The list shows the names found, how many parts, and their group now. Tick the ones you want (the
   two buttons on the right tick or untick all of them). **Select the ticked parts in the view** shows
   where they are.
3. **Put ticked in new group '…'** makes a new group named after your search; **Put ticked in a
   group…** uses an existing one. Then give the group its material (above).
4. **Make it a rule → …** saves the search as a sorting rule for the selected group: the next
   revision sorts itself the same way.

Also here: **Common words in unsorted parts** (only when parts are unsorted; one click searches for
the word) and **Only inside …** (searches only the subassembly selected in 2 Structure). **Show only
the unsorted parts** (above, in red) shows what still needs a group.

<a id="rules"></a>
### Sorting rules

<img class="panel" src="img/panel_3_rules.png" alt="Sorting rules">

The rules decide each part's group. They are checked from the top, and the first rule that fits a part
decides. The order is: fasteners → part type → CAD material → CAD colour → Unsorted. A washer or nut known
only by its shape counts as a fastener (type "Washer" / "Hex nut", no finish), an O-ring known only by its
shape as part type "Seals & O-rings".

- The tick switches a rule on or off; the number shows how many parts it caught.
- Click a rule to change it: **If** [*what*: part name, assembly path, CAD colour, finish, part type,
  CAD material…] [*test*: contains, is, starts with, matches pattern…] [*value*] → **Group**. A group
  name may hold {color}, {finish}, {kind}, {part_type} or {cad_material}: then you get one group per
  colour, finish, type or material. Rest the mouse on a choice in the lists to see what it means.
- **+** adds a rule at the top of the list (so it wins) for the group selected in 3 Looks; **Add from the
  clicked part** adds one "Part name contains *the name of the part you clicked*". The arrows move the
  selected rule up or down, **−** removes it.
- **Back to the defaults** replaces all rules with those of Standard. Projects made before version 0.2.8 that
  still had the old built-in rules get the new ones when they are opened; your own rules are kept.
- After changing rules, click **Sort parts into groups** in 3 Looks.
- The rules belong to the project's [rule set](#rule-sets): the header says **changed** when they
  differ from it. **Save changes** at the top of 3 Looks keeps them for other projects.

<a id="schemes"></a>
### Paint schemes & templates

<img class="panel" src="img/panel_3_schemes.png" alt="Paint schemes & templates">

- A **paint scheme** stores the material and colour of every group, for example "Customer blue" and
  "Fresing grey". **+** saves the colours you have now; **Use** switches every group at once.
- <a id="scheme-from-ral"></a>**New scheme from RAL numbers…** (under the list, and in 7 Render queue > Every paint
  scheme) makes a scheme from a customer's colours without touching yours: one field per painted group (paint, powder
  coat, coloured plastic …). Type the number – **5015** shows "Sky blue" beside it, a number that is not RAL Classic
  says so – leave a field empty to keep that group's colour, give the scheme a name and **Save**. Your crane keeps its
  colours; **Use** switches to the new scheme, and Every paint scheme renders a picture or video in it (it is ticked
  there already). The colours on screen are the commonly published screen values of the RAL colours; compare with a
  real RAL fan for an exact match.
- A **template** keeps the rule set, paint schemes, background (with the sea and its ocean floor) and image settings, and the logos and
  stickers on parts ([Logos & stickers](#decals)), for the next project. **Save** writes a template file, **Load** reads one, **Library** picks one from your
  Templates folders.
- The folders the app reads from – 360° photos, templates, rule sets, logos, stickers and more – are set in
  [Fresing Settings > Locations](#locations): your own ones are ready from the first start, a company or department
  adds its own with one set-up file. **Default template** and **Default rule set** (Fresing Settings > General) are
  used for every new import.


<a id="usage"></a>
## Your usage and the favourites bar

The app counts which of its functions you use – **on your own PC only; nothing is ever sent anywhere** – and uses
that to keep your side panel short: a favourites bar with your most used buttons, now and then a quiet offer to
hide a panel you never use, and a page **My usage** in [Fresing Settings](#settings) with where your time goes.

**What is stored, and where.** One small text file, `fresing_usage.json`, in your Blender settings folder (the
same folder as your preferences; **My usage > Show the file** shows it in its folder). It holds: how often you clicked each
function's button and opened each panel, how many times the app was started, the active time per stage, the
estimated time saved, your pins and the panels you hid. It holds no part names, no file names and nothing of your
models. It belongs to your Windows user and stays when the app is updated. **Track my usage** (Settings > My usage) switches
the counting off; **Clear my usage data** deletes what was counted (your pins, hidden panels and learning list stay unless you tick the list). The test
runs, the PC check and the render queue never count.

<a id="favourites"></a>
### The favourites bar

<img class="panel" src="img/usage_bar.png" alt="The left panel with the favourites bar: its title row with the fold arrow, the star and the gear">

On the left panel, under the **Learning hub**, the bar shows the functions you use most. Change **Buttons** under
**Fresing > Settings… > Side panel** (6 by default, 5 to 8). The new size takes effect when the app next starts.
A function can join the bar once you have used it twice. **The bar is sorted when the app starts and
never while you work**, so a button does not move under your mouse.

- **Click a favourite**: its section opens (as with the section tabs; **All** shows every section again) down to
  its panel, and its button is pointed at for a few seconds. A menu function (PC check, Check for updates) runs
  straight away.
- **Pin** a function so it always stays on the bar: **Fresing > My usage…**, the pin beside it in the list (the
  small gear at the right of its title row opens the same window). A new pin shows at once at the end of the bar; pinned
  buttons have a pin icon and always come first.
- **Switch the bar off**: untick **Show the favourites bar** in Fresing > Settings… > Side panel.

The bar shows only functions your workspace shows, and only once it has buttons: in a new installation it appears
after a few starts. The arrow in its title row folds it; it stays folded or open, also after a restart. Folded, its
title row says **1 question** when a question below is waiting.

<a id="declutter"></a>
### A panel you never use: learn it or hide it

When you have not used a panel in **3 app starts** (**After starts** in **Fresing > Settings… > Side panel**), a quiet question appears under **Favourites** on the left of the view: *"You haven't used Way covers recently. Maybe you do not know it yet?"* – with what the function does
in one line, and:

<img class="panel" src="img/learn_question.png" alt="The question about an unused panel: Show me in the guide, Show me in the Learning hub, Add to my learning list, Hide it, Not now, Don't ask again">

- **Show me in the guide** – opens the user guide at that function's section. The question stays, with a tick on the
  button, so you can come back and choose.
- **Show me in the Learning hub** – sets up the Learning hub's stop for it and points at its button (greyed, with the reason,
  when the tour has no stop for it; if the tour is not made yet it says so).
- **Show me in a lesson** – opens the lesson at that function when there is a lesson step for it.
- **Add to my learning list** – you come back to it later ([the list](#learning-list)).
- **Hide it** – the panel goes out of your side panel, in every workspace except **Full access**.
- **Not now** – the panel stays; it is not asked about again.
- **Don't ask again** – no more questions (switch them back on with **Offer to hide unused panels** and **Offer to
  teach unused functions** in Settings > Side panel). With teaching switched off the question only offers to hide, as before.

A panel that **What's new** has just listed is not asked about until 10 app starts have passed: you cannot have used
what you have not seen yet. A panel you hid shows again by itself when the project starts using it.

<a id="tidy-up"></a>
**Tidy up at any time:** open **Workspace** on the left and click **Hide what I don't use…**. The window lists the panels you have not
used lately, already ticked. Untick any you want to keep and press **Hide**; they go out of
your side panel in every workspace except **Full access**, just like **Hide it** above.

Use **Add to my learning list** to keep a function for later. The app asks at most one question per start and
asks about each panel once.
**Never about a panel the open project uses**: a project with a way cover shows Way covers even when you hid it, and
is never asked about it. Hiding changes nothing in the project or in renders, and it does not change the workspace
itself – it is your own layer on top. To undo it: **Workspace > Back as it came** (it shows how many panels you hid)
or **My usage > Back to the workspace as it came**: your hidden panels show again and your pins are dropped.

<a id="learn-as-you-go"></a>
### Learn as you go

A function you never use may be one you do not know yet – not one you do not want. So the app offers to **teach** it as
readily as to hide it, and keeps a short list of what you want to learn. Everything stays on your PC, like your usage
counts. There are three ways onto the list: the question above; a **right-click on any button** that belongs to a
function (**Add to my learning list**); and **What's new** after an update (**Add the new functions to my learning
list**). Switch the whole thing off with **Offer to teach unused functions** and **Suggest what to learn next** in **Fresing > Settings… > Side panel**.

<a id="learning-list"></a>
### My learning list

**Fresing > My learning list…** opens the list in a [window of its own](#function-windows).

<img class="panel" src="img/learning_list.png" alt="My learning list: each function with Guide, Hub, Show me and Build, Done and a cross">
 Each line has the function's name and **Guide** (its section in this
guide), **Hub** (its stop in the Learning hub, with the button pointed at), **Done** (tick it yourself; click again to take
the tick away) and a cross (take it off). **Show me** and **Build** open the function's [lesson](#learn) at its own
step (greyed while its sample project has no lesson yet). **A function is
ticked by itself when you use it on 3 different days** (a setting in Settings > My usage: *Days of use = learned*); the list says so
once: *"You've got the hang of …"*. **Clear my usage data** asks whether to clear the list too; the list only goes in an
exported profile when you include your usage counts.

<a id="next-to-learn"></a>
### Next to learn

Now and then – at most once per start – the **What's next** card has one quiet line: *"Next to learn: Way covers – you
work with Machine motion, and have not tried this yet"*, with **Learn** (puts it on your list and opens its guide section)
and **Not interested** (never suggested again). It picks, by plain rules and without looking at your models: a function
that your workspace shows, in a kind of work you already use, that you never used, did not hide or turn down, and the open
project does not use. Switch it off with **Suggest what to learn next** in Settings > Side panel.

<a id="my-usage"></a>
### My usage

**Fresing > My usage…** (also at the end of the **Help** menu) opens [Fresing Settings](#settings) on its tab
**My usage**:

<img class="panel" src="img/usage_window.png" alt="Fresing Settings, tab My usage: the switch, the favourites with pins, time per stage as bars, time saved as an estimate">

1. **Track my usage**, **Show the file** – the switch, and the file in its folder.
2. **Your most used functions** – how often you used each, and a pin that keeps it on the favourites bar (the bar's
   switch and size are on the tab **Side panel**).
3. **Where your time goes** – a bar per stage: Import & structure, Looks, Motion & rigging, Scene & surroundings,
   Animation, Render & export. Time counts to the stage of the last function you used, and **only while you use the
   app**: a mouse move, a click, the wheel, a button. When none of these comes for 2 minutes, that time is left out –
   also while the app plays an animation, renders, shows a Live preview or works through the queue by itself.
4. **Time saved – an estimate** – what the app's automatic functions (sorting parts into material groups, the
   exploded view, model update, cylinders, hoses, cables, way covers, the assembly sequence, the turntable, the
   product video, the clash check, the web 3D model, every paint scheme, the toolpath) saved you, each with how it is
   worked out ("about 5 s per part by hand: pick the part and give it its material"). **This is not a measurement**:
   it is the number of uses counted here times a guess of the manual work – the guesses are in the app's function
   list and can be changed.
5. **Learning list** – the days of use that count as learned, and **My learning list…**.
6. **Back to the workspace as it came**, **Export profile… / Import profile… / Clear my usage data**.

<a id="usage-profiles"></a>
### Profiles: your side panel as one file

Open **Fresing > My usage…** for **Export profile…** and **Import profile…**.

**Export profile…** saves the project's workspace together with your favourites bar (its pins, on/off, size) and
the panels you hid (kept apart from the workspace's own settings), as one file in your **Workspaces** folder – the same kind of file as
[your own workspaces](#own-workspaces), with the bar added. Your usage counts go in only when you tick **Include my
usage counts**. The project uses the profile from then on.

**Import profile…** takes such a file (from a colleague, or one a team keeps in a shared folder): it is copied
into your Workspaces folder – replacing your own workspace of the same name –, the project switches to it and your
favourites bar takes its pins; the panels it hides are added to your own, so **Back to the workspace as it came**
(Settings > My usage) shows them again. Counts in the file are added to yours only when you tick **Add the usage counts in
the file**. An older version of the app opens a profile as a plain workspace.


<a id="review-motions"></a>
### Review: check every motion one by one

<img class="panel" src="img/panel_review.png" alt="Review in the left panel: the list of motions, the filter and the buttons">

Before a film or a render you want to know that every joint turns the right way, stops where it should and hits nothing.
**Review** in the left panel lists every motion of the project in one place – joints, cylinders, mechanisms, way covers,
cables, lead motions and the steps of your animations – from the base outwards, so a wrong first axis shows before what
rides on it.

1. Save the project once. The app keeps the review marks in a folder named **…_review** beside the project file.
2. Open **Review** in the left panel and click the first motion. Its parts light up, its row in 4 Motion is picked, and
   its **card** opens over the 3D view – at the top or the bottom, where fewer moving parts are.
3. Read the card: the name, what it does ("Joint · turns about Y · moves 6 parts") and what the checks found, in words.
   Green is fine, orange is worth a look, red is a problem ("Limit too small: …").
4. Press **Test move**. The model goes through the motion and back in a few seconds and then stands exactly as it stood.
   Or drag the slider and hold it where you want to look; let go and the model goes back.
5. Right? Press **Checked – next** (or Enter). The motion gets its mark and the next one opens. **‹** and **›** (or the
   arrow keys) go back and next without a mark.

<img src="img/review_card.png" alt="The Boom's card over the 3D view: the slider, the values, the checks and Checked – next">

- **Unchecked · Remarks · All** above the list: only what still has to be looked at, only where a check says something, or
  everything. **Go to the next unchecked** opens the next one from where you are.
- **A mark falls off by itself** when the motion changes – its axis, its limits, its parts, its times, or the joint it sits
  on – and says why: "Its limits changed since it was checked on 12 Dec". Put it back exactly as it was and the mark
  is there again. Moving the joint to another pose is no change.
- **The first look** reads the settings only. **Check this motion** also moves it and looks for clashes at a few moments;
  **Check all … motions** does that for the whole list, with progress. **Stop** works after the motion being checked: up to
  7 seconds on a big model. What was checked is kept until the motion changes.
- **The film counts as Build plays it.** Each step starts where the steps before it have brought the joint – a saved pose, a
  lead motion, a lift, a cylinder, a program – or where it stands now. So "Boom goes down" after a pose with the boom up is
  right, and a pose that takes a joint past its limit, or moves it while another step does, is red.
- **Names.** A step called "Boom goes up" that takes the boom down is red. The name of a joint alone is never red: "Boom down"
  that rises is orange, a thing to look at. English, Dutch and German words count (up, omhoog, hoch, down, omlaag,
  runter …); "Hold down lever", "Pick up arm" and "Set up slide" are read as names.
- **"With the other joints as they stand now"** behind a clash means: the film has another joint somewhere else, or
  moving too, at that moment. Look at it in the film before you change anything.
- It looks at a few moments of each motion only. To be sure, run **Check for clashes** in 6 Animation: that looks
  at the whole film.
- **A built film holds the model.** The card says so; press **Stop** at the top left and the motions can be moved again.
- **−** on the card makes it one line, **×** closes it. The keys work while the mouse is over the 3D view.
- **Save As under a new name** takes the marks along: the new project gets a review folder of its own, and from then on
  each project keeps its own marks. When the folder cannot be copied (a read-only place, no room), **Review** says so
  under its buttons until it is solved; **Copy them to this project** tries again.
- **Notes that are not this project's** are never written into. Save a project where another one's review folder already
  lies – of an earlier project with the same name, for example – and Review asks whose they are: **Yes, use them** or
  **No, start new notes**. Nothing is deleted: a folder in the way gets "(old)" in its name.
- **You renamed or moved the project outside the app?** Rename or move its "…_review" folder with it. Is it still beside
  the project under its old name, press **Copy them to this project**.
- **In the Client view** a visitor sees the list and the card and can run a test move. There is nothing to try, apply or mark.

<a id="review-try"></a>
#### Try another value on the card

Something not right? Try it on the card, without changing the project yet.

1. Click the value on the card, for example **highest angle 38°**. The box under it opens (or press **T** with the mouse
   over the view).
2. Type another one – `45`, `120 mm`, `2.5 s` – and press **Enter** or **Try**. The model has it now, and the card says
   **TRY – not counted yet**. A button without a value, such as **Try the other way round**, tries it at once.
3. Press **Test move** to look at it.
4. **Apply** (or Enter) keeps it. **Reset** (or Esc) puts everything back as it was.

- Going to another motion or closing the card with a try open puts it back too, and says so.
- While a try is open, the app's Save, Build & play and most other buttons wait and name the open try.
- **Ctrl+Z** after Apply opens the try again; once more puts the old value back.
- A tried value does not leave the project: what you save, or paste into another project, has the old value until you
  press Apply. Another scene that shows the same parts waits for the try too, and says in which scene it is open.
- One try at a time, on the motion whose card is open.

<a id="review-changes"></a>
#### Take back a change or put it back

<img class="panel" src="img/panel_review_changes.png" alt="Review showing a change to the furthest position of a trolley">

Open **Review > Changes** in the left panel. **By run** groups the results of Find joints, values you applied
in Review and requests to a helper. **By thing** puts the changes to one joint or step together.

1. Open a group and click a change. Check who made it, the old and new values, the reason and any checks.
   **Now** comes from the project. Click the round arrow to read it again after editing elsewhere.
   A step that starts after another step has a time worked out by the app.
2. On a motion setting, click **Before** to see the old value on the model. **Back to now** ends the try.
   Saving during a try keeps the project as it was before the try.
3. Press **Take back** on one change. For several changes, tick their rows or press **Select group**,
   then **Take back** below the ticks. Read what else will change before you press **Confirm**.
   For example, taking back a joint can also remove steps that move it.
4. **Put back** brings the changes back. For two changes to the same setting, take the newest back first
   and put the oldest back first. **Ctrl+Z** undoes a confirmed action in one go.

**Chosen by you** means the current value differs from the recorded change. When a helper proposes a
replacement, open the row and choose **Yours** or **Proposed**. Accept all waits for that choice.
If the list cannot identify the original part or setting, it leaves it alone. Some older cards lack the
details needed to put them back. Save the project once to keep its review folder beside it.

<a id="review-proposed"></a>
#### Proposed changes: accept or skip them

A helper – an AI app you [let work with the project](#ai-apps) – never changes anything by itself. What it
wants to change waits for you under **Review > Changes > Proposed**, grouped by what was asked ("by Claude
Desktop: …"). The test tour's stop *Proposed changes on cards* shows it with an example.

<img src="img/review_proposed.png" alt="A proposed change on its card over the 3D view, with Accept, Skip and Accept all">

1. Click a proposed change. Its parts light up and its **card** opens over the model.
2. Read it: what would change, what stands **now**, and what the checks say. A new joint already says which parts it would
   leave behind.
3. Press **Accept** (or Enter). The app writes the value, reads it back and checks the motion. Or press **Skip**: the
   project stays as it is.
4. You saw the whole plan and it is right? **Accept all** (or **Accept all** followed by a count) takes the waiting cards of that request in their order. It stops
   at a problem and opens that card.

- **Ctrl+Z** takes one accepted card back, and the card waits again. A joint with its limits is one card and one step.
- **Did you change the value yourself meanwhile?** The card says so and writes nothing. Press Accept again if you still
  want its value.
- While you try a value on a motion's card, Accept waits: Apply or Reset first.
- What was accepted and skipped is kept beside the project, in its review folder. Save a new project once for that.
- A card that cannot be done says why and changes nothing: a film you built stays built.
- Parts hidden by a card while a film is built show again at **Stop**: the card says so. To hide them for good, press
  Stop first.
- A helper's conversation is about one project. Open another project and the helper has to start a new one.
- In the Client view nothing is proposed and nothing can be accepted.

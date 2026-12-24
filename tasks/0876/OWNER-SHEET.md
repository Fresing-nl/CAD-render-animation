# The rented day – your sheet (task 0876a)

We rent a big computer at Amazon for one day and let it run all our tests. That shows whether the machine of list B (about €5,700) is the right
one **before** you buy it. You click and paste; the day itself runs without you.

| | |
| --- | --- |
| **Your time** | ~30 minutes a few days before · ~10 minutes to start · ~10 minutes to fetch and delete |
| **The machine** | works 5 – 7 hours by itself, 8 at most |
| **Expected cost** | €40 – 57 without VAT (€50 – 70 with) |
| **The most, if you only follow Part B** | **€70 without VAT, €85 with.** The machine switches itself off after 8 hours, whatever happens |
| **If you forget to delete it afterwards** | it is off, but its disk goes on: **~€2 a day, ~€62 a month with VAT** |
| **If its own clock should fail as well** | ~€190 a day without VAT, ~€230 with. So look in the evening (step B5: what to do then) |

Prices: Amazon's own list, 24 Dec 2026; 1 € = $1.07 (rate of 23 Dec). A new account gets $100 of credit from Amazon: it may pay the whole day.

**Three words:** *the console* = Amazon's website after you signed in. *CloudShell* = a black window inside that website where you paste lines.
**Pasting in CloudShell:** Ctrl+V; if it asks "Safe Paste", press **Paste**. Then press Enter.

---

## Part A – a few days before (~30 minutes)

**A1 – Make the account**
1. Open **https://aws.amazon.com** and click **Create account** (top right; on some days it says "Create an AWS Account").
2. Type your e-mail address and a name for the account ("Fresing"), then the code that comes by e-mail, then a password. Write the password down.
3. When it asks for a plan, choose **Paid plan**. (With the free plan Amazon does not give a machine this big. You still get the $100.)
4. Choose **Business**, fill in the company's address, then your card. Amazon may take about €1 to check the card; it comes back.
5. Confirm by phone. Support plan: **Basic support – Free**.
6. You are done when an e-mail says that the account is ready. This can take a few minutes, at most a day.

**A2 – The second lock.** Sign in at **https://console.aws.amazon.com** (choose **Root user**, your e-mail address). Click your account name
(top right) → **Security credentials** → **Assign MFA device** → type a name for it ("phone") → follow it with your phone or a passkey. If somebody got in, they could rent at your
cost: do not skip this.

**A3 – Your VAT number.** In the search box at the top type **Tax settings**, open it, tick your account → **Manage tax registration** → **Edit** → fill in the VAT
number → **Update**. If the page looks different: skip it, nothing else depends on it, and ask your bookkeeper later.

**A4 – Open the black window**
1. Top right, beside your name, stands a region (for example "Ohio" or "N. Virginia"). Click it and choose **Europe (Frankfurt) eu-central-1**.
   **It must say Frankfurt every time you come back** (the lines refuse to work in another region).
2. In the search box at the top type **CloudShell** and open it. After about a minute there is a line that ends with **$**. That is where you paste.

**A5 – Ask for the big machine.** Paste this line:

```bash
curl -fsSL https://raw.githubusercontent.com/Fresing-nl/CAD-render-animation/main/tasks/0876/rent.sh -o rent.sh && bash rent.sh limit
```

It should say **ASKED** (or **OK**, then nothing needs asking). This costs nothing. A new account may use only a tiny machine until Amazon says yes, by e-mail,
mostly in one or two days. If Amazon asks what it is for: *"Running our software's automatic tests for one day on one c6a.metal, about 8 hours, then deleting it."*

**A6 – The spending alarm.** Put your own e-mail address in place of the last word:

```bash
bash rent.sh alarm you@example.com
```

It should say **ALARM SET**: an e-mail at $40, $80 and $120. The one at $40 is normal on the day. The alarm comes hours late and switches nothing off.

**A7 – A day later: is it allowed?** Open CloudShell again (Frankfurt!) and paste:

```bash
bash rent.sh limit
```

**OK** = go on with Part B on any day you like. **Asked already** = look again tomorrow. **ASKED** once more = Amazon said no or gave less than we need, and the
line asked again: send the e-mail's text to the lead chat.

---

## Part B – the day

Start in the morning, so that you can look in the evening.

**B1 – Open CloudShell** (console → **Frankfurt** → CloudShell), as in A4.

**B2 – Take the newest script and start.** Paste:

```bash
curl -fsSL https://raw.githubusercontent.com/Fresing-nl/CAD-render-animation/main/tasks/0876/rent.sh -o rent.sh && bash rent.sh start
```

It says what the machine costs and asks **Rent it now?** Type **yes** and press Enter. **From here it costs money.**
It should say **RENTED** with a number like i-0abc…. If it says **STOPPED: no machine free**, nothing was rented: try again in an hour.

**B3 – After half an hour: does it work?** Paste:

```bash
bash rent.sh look
```

You should see **running**, "goes off:" with a time, and lines with **==** (the steps). "It does not answer yet" is normal for the first 20 – 30 minutes. Only if there is
no line with == after **75 minutes**: go to B7 (delete) and tell the lead chat.

**B4 – Leave it alone.** You may close the browser and switch your PC off.

**B5 – In the evening (after 6 – 8 hours):** the same line as in B3.

- **stopped** = off. Go on with B6. (Off already within 4 hours? Something went wrong: do B6 and B7 all the same and tell the lead chat.)
- **running** = it still works; it goes off by itself at the time it shows. Look again after that time.
- **Still running 9 hours after the start?** Its clock failed: do B6 at once (the file is then called **day-result-part.tgz**), then B7. If B7 asks whether to delete it all the same: type **yes**.

**B6 – Fetch the result.** When it says **stopped**, paste:

```bash
bash rent.sh fetch
```

It wakes the machine for a few minutes as a very small one (a few cents), shows the result and says **FETCHED**.
(**NOT FINISHED** = the machine still works. Do not delete; look again later.) Then bring the file to your PC:
1. In CloudShell click **Actions** (top right of the black window) → **Download file**.
2. Type **day-result.tgz** and click **Download**. The file is now in your Downloads folder.
3. Give that file to the lead chat (attach it). If that does not work, copy the text on the screen.

**B7 – DELETE THE MACHINE.** The most important step. First check that day-result.tgz is in your Downloads folder. Then paste:

```bash
bash rent.sh delete
```

If it asks **Delete it all the same?**, the result is not here yet: press Enter and do B6 first. Deleting can take 20 minutes, the look afterwards ~3; leave the window open.
At the end it must say:

> **NOTHING RUNS: no machine, no disk, no copy, no address in … regions.**

If it says anything else (**not gone yet**, for example), paste the same line again after 10 minutes. The window closed meanwhile? Open CloudShell again and paste the same line.

**B8 – The next day: look once more.**

```bash
bash rent.sh check
```

It must say **NOTHING RUNS** again. In the search box type **Billing**: the amount of the day shows there after about a day (or 0, when the $100 credit paid it).
The bill of the day can come next month; the months after that must be 0.

### If the lines do not work: delete by hand
1. Console → **Frankfurt** → search **EC2** → left **Instances**.
2. Tick the line called **fr-rented-day** → **Instance state** (top) → **Terminate (delete) instance** → confirm. After a while it says *Terminated*: then it costs nothing any more.
3. Left **Volumes**: the list must be empty. If not: tick → **Actions** → **Delete volume**.

"Stop" is **not** enough: a stopped machine keeps its disk, and that costs about €2 a day.

### Never needed again?
Account name (top right) → **Account** → at the bottom **Close account**. Only after B8 said NOTHING RUNS.

---

## Part C – two small measurements on your PC (no Amazon needed, any day)

**C1 – How much graphics memory does your heaviest project need?** (~10 minutes, mostly waiting.) This decides between a €378 card and one of ~€1,300 – 1,450.
1. Close other programs that use the card (games, Inventor, Fusion). Open your heaviest project in Fresing Render and choose the camera with the most in view.
2. Under Make, set the picture to **Final** and the size you really use (4K if you make those). Do not start the render yet.
3. Click the Windows Start button, type **PowerShell**, open **Windows PowerShell**. Paste this line (right-click pastes) and press Enter:

```powershell
irm https://raw.githubusercontent.com/Fresing-nl/CAD-render-animation/main/tasks/0876/card_memory.ps1 | iex
```

4. It says **WATCHING**. Go to Fresing Render and press **Render image** at once; do not turn the view and do not use other programs
   until it is done. About 15 seconds after the picture is finished it prints the result (after 12 minutes in any case; that is enough, the memory is full early in a render).
5. Copy the lines from **RESULT card memory** on into the lead chat.

Read the number behind **"the render itself"**:

| The render itself | Card for the private renders |
| --- | --- |
| under 8 GB | used RTX 3080, 10 GB, €378 |
| 8 – 13 GB | new RTX 5070 Ti, 16 GB, ~€1,300 |
| above 13 GB | used RTX 3090, 24 GB, ~€1,450 |

**C2 – Do the app's own tests run faster on the graphics card?** (2 minutes of your time; it then works alone.) Only on the PC where Ubuntu
from the local test run is set up (task 0770). Not there? Skip C2, nothing in the purchase waits for it.
1. Start button → type **Ubuntu** → open it.
2. Paste (right-click) and press Enter:

```bash
cd ~/fr && git fetch -q origin main && git checkout -q FETCH_HEAD && python3 tasks/0876/window_on_card.py
```

3. Send the lead chat the last lines it prints.

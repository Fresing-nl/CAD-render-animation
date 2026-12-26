# The test box – set-up guide for Sebastian (DRAFT, task 0659)

What this gives you: your spare desktop (i5-11600K, 32 GB) tests every new Fresing Render release at night with a real
graphics chip and real Windows drivers, and tells the lead in the morning when something broke or got slower. It never
holds up a merge. About **1 hour** once the box is built and Windows is on it (not counted: building the box, installing
Windows and its updates).

**Do this only after your picks** (report of task 0659, "Choices for the owner") **and after build task B2 is merged**
– until then the workflow `box.yml` is not on GitHub and the box would have nothing to run.

Every step is **yours** (👤): nobody else can click in your GitHub organization or on your PC. Steps marked 🧩 are
optional.

---

## A. The box (before the hour starts)

1. 👤 **Parts still needed:**
   - a **power supply**: **550–650 W, "80 Plus Gold"** (the i5-11600K can draw up to ~250 W for short bursts, a later
     card 75–190 W, the rest ~50 W; 650 W leaves room for any card in the report's list);
   - an **NVMe SSD, 1 TB** (500 GB is the minimum: Windows ~40 GB, each night's fresh install ~3 GB, the big test
     models and their caches ~50–100 GB, results small);
   - a **processor cooler** if you have none – the "K" processors come without one; a tower cooler for ~150–250 W;
   - **the case** – your own design for this box and the old server (report, "Your own case for both machines").
2. 👤 **Check the processor's name** on its top (or in the BIOS): **i5-11600K** has built-in graphics (Intel UHD 750);
   **i5-11600KF** has none – then the box cannot start without a graphics card. Tell the lead which one it is.
3. 👤 Plug the monitor into the **motherboard's** video port (built-in graphics). Later, with a card in it, into the
   card.
4. 👤 In the BIOS (Del or F2 at start): **Resizable BAR / "Above 4G decoding" ON** (needed by an Intel Arc card later);
   **"Restore on AC power loss": Power On** (after a power cut the box comes back by itself); **Wake on LAN: Enabled**
   🧩.
5. 👤 Install **Windows 11 Pro** (Home works too; Pro lets you limit Windows Update better). Make your own admin
   account as usual. Install the **Intel graphics driver** from Intel's site (Windows Update's is often older); later the
   card's own driver.
6. 👤 Plug the box into your network **by cable**. 🧩 If your router has a **guest network** or "device isolation" for
   one port, put the box there (report, "Its own corner of your network").

## B. A plain Windows user for the runner (5 min)

7. 👤 Settings → Accounts → **Other users** → Add account → "I don't have this person's sign-in information" → "Add a
   user without a Microsoft account". Name **`boxrunner`**, a long password you keep in your password manager.
   Leave it a **Standard user** (not Administrator).
8. 👤 Make the folder **`C:\box`**. Right-click → Properties → Security → Edit → Add **`boxrunner`** → tick **Full control** → OK.

## C. GitHub: a runner group that only the test box workflow may use (10 min)

9. 👤 On github.com: **Fresing-nl** (the organization) → **Settings** → left: **Actions** → **Runner groups** →
   **New runner group**.
   - Name: **`Test box`**
   - Repository access: **Selected repositories** → tick **CAD-render-animation** only.
   - Tick **Allow public repositories** (the repository is public; without this tick GitHub refuses to run its jobs
     on the group).
   - Workflow access: **Selected workflows** → add the one line the lead gives you from B2's report, of the form
     `Fresing-nl/CAD-render-animation/.github/workflows/box-job.yml@<a long commit code of 40 characters>`.
     This "pin" is the lock: only that exact version of the box's job may use the box. Nobody else can change it –
     not a worker, not the lead (section H).
   - **Create group**.
10. 👤 Fresing-nl → Settings → Actions → **General** → "Approval for running fork pull request workflows from
    contributors": pick **Require approval for all external contributors**. Save. (The box never runs pull requests
    anyway; this keeps GitHub's own machines safe too.)
11. 👤 Fresing-nl → Settings → Actions → **Runners** → **New runner** → **New self-hosted runner** → Windows, x64. Leave
    this page open: it shows a **token** valid for one hour (never paste it anywhere else; it is used once).
12. 👤 CAD-render-animation → Settings → Secrets and variables → Actions → **Variables** tab → **New repository
    variable**: name `BOX_CYCLES_GPU`, value **`no`** (built-in graphics only; set it to `yes` once a card is in). This is
    a plain setting, not a secret.

## D. The runner on the box (15 min)

13. 👤 On the box, as **your admin account**: open **Terminal (Admin)**.
14. 👤 Type, one line at a time (the page of step 11 shows the same commands with the newest version number and the
    token – use those):
    ```
    mkdir C:\box\runner; cd C:\box\runner
    (the download and unzip lines from the GitHub page)
    .\config.cmd --url https://github.com/Fresing-nl --token <the token from the page> --runnergroup "Test box" --labels fresing-box,gpu-intel --name fresing-box --work C:\box\_work --runasservice --windowslogonaccount .\boxrunner --windowslogonpassword <boxrunner's password>
    ```
    When it asks questions, press **Enter** for the default.
    You should see: "Runner successfully added", "Runner connection is good", and "Service … started successfully".
15. 👤 Back on GitHub (Fresing-nl → Settings → Actions → Runners): **fresing-box** shows **Idle** with a green dot, in
    the group **Test box**, labels `self-hosted, Windows, X64, fresing-box, gpu-intel`.

## E. Sleep and wake at night (10 min)

16. 👤 Settings → System → **Power** → Screen and sleep: "When plugged in, put my device to sleep after" **30 minutes**.
    (A night run keeps the box awake by itself while it works, then it falls asleep again.)
17. 👤 Control Panel → Power Options → Change plan settings → Change advanced power settings → **Sleep → Allow wake
    timers: Enable** → OK.
18. 👤 Start → **Task Scheduler** → Create Task…
    - General: name **"Wake for the test box"**; "Run whether user is logged on or not".
    - Triggers: New → **Daily**, **01:15**.
    - Actions: New → Program `cmd.exe`, arguments `/c exit`.
    - Conditions: tick **"Wake the computer to run this task"**.
    - OK (it asks your password once).
19. 👤 Settings → **Windows Update** → Advanced options → **Active hours**: set them manually to **00:00 – 08:00**
    (Windows then does not restart for updates during the night's run). 🧩 Pause updates for a week before an
    important test night.

## F. The first run (by hand, 5 min + the run)

20. 👤 github.com/Fresing-nl/CAD-render-animation → **Actions** → left: **Test box (nightly)** → **Run workflow** →
    what: **quick** → **Run workflow**. (The box must be awake: move its mouse first.)
21. 👤 After 2–3 minutes the run's job **"Box - quick"** is running; after ~15 minutes it is green. Its **Summary**
    shows the release tested, the install time and the PC check's result. Tell the lead "the box ran"; the lead reads
    the rest.
22. 👤 The next night it runs by itself at ~01:23. A morning with **"Test box: offline – night skipped"** means the box
    did not wake (power, sleep, Windows update): wake it, and look at step 18.

## G. Switch it off, or remove it

- **For a while (holidays):** on GitHub Fresing-nl → Settings → Actions → Runners → fresing-box: nothing to do – just
  switch the box off; each night is skipped after 45 minutes with "offline". Or CAD-render-animation → Actions → Test
  box (nightly) → **⋯ → Disable workflow** (nothing is started at all; **Enable workflow** brings it back).
- **Away more than 2 weeks?** GitHub removes a runner that has not been online for 14 days. Coming back: do steps
  11 and 14 again (10 min); nothing else changes.
- **For good:** on the box, Terminal (Admin): `cd C:\box\runner; .\config.cmd remove --token <token>` (the token from
  GitHub's page: Runners → fresing-box → **Remove** shows it). Then on GitHub delete the runner group **Test box**,
  and delete the Windows user `boxrunner`. Nothing else of yours is on the box.
- **Something odd** (a run you did not start, a program you do not know, the network light busy at noon): pull the
  network cable, then tell the lead. The box holds nothing of yours, so you can always wipe it and start again from A5.

## H. When the lead asks you to move the pin (a few times a year)

The box's job only changes when you move the pin. The lead tells you why ("B4 added the comparison") and gives you
the new line.
1. 👤 Open the link the lead gives you to the change of `box-job.yml` and look that it only changes what the lead said
   (the lead's message lists it; if it reaches the internet in a new way, the lead says so).
2. 👤 Fresing-nl → Settings → Actions → Runner groups → **Test box** → Workflow access: replace the line with the new
   one → **Save group**.
3. 👤 Tell the lead "pin moved"; the next night runs the new version. A night that comes back **"not allowed to use
   the runner group"** means the two lines do not match – the box was not touched; send the lead the run's link.

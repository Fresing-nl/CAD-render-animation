# Task 0770 – measure the tests on your own PC (main PC first, the laptop if you like)

> **Done: the main PC, 21 and 22 Dec 2026.** Nothing more is needed for choosing the machine (`SIZING.md`).
>
> **One more run, only if you want to know what a graphics card saves** (the first run used the card by mistake). Turn sleep off (step 3),
> open **Ubuntu 24.04**, paste this line, press **Enter**, let it run for the night (expected ~1½ hours):
>
> ```
> cd ~/fr && git fetch origin main && git checkout -q FETCH_HEAD && python3 tools/local_run.py --setup && python3 tools/local_run.py
> ```
>
> It asks for your Ubuntu password once. At the end it must **not** say "pieces rendered on the graphics card although it was hidden". The next night
> the same with the card: `cd ~/fr && python3 tools/local_run.py --gpu`. Send both `result.json` files (step 6).

What it does: runs every Linux test piece of a full GitHub run on your PC, one after the other and several at a time,
and writes down per piece how long it took, how many cores and how much memory and disk it used. From that file the
worker works out what a test machine needs. Nothing on Windows changes except that Ubuntu is added (WSL2 – a Linux
inside Windows, like an app). You can remove it afterwards (step 7).

**Time:** set-up ~20 min (downloads ~3 GB). The run itself: **expected** 2–4 hours on the main PC (not measured yet –
that is what this measures). Start it in the evening and let it run overnight.

## 1. Install Ubuntu (once, ~10 min)

1. Click **Start**, type `PowerShell`, right-click **Windows PowerShell** → **Run as administrator** → **Yes**.
2. Type this line and press **Enter**:
   ```
   wsl --install -d Ubuntu-24.04
   ```
3. When it says so, **restart the PC**. After the restart a black **Ubuntu** window opens by itself (else: **Start** →
   type `Ubuntu` → click **Ubuntu 24.04**).
4. It asks **Enter new UNIX username**: type a short name in small letters (e.g. `sebastian`) → **Enter**. Then a
   **password** twice (nothing shows while you type – that is normal). Write it down: the set-up asks for it once.

   You should see a line ending in `$`. Ubuntu is ready.

## 2. Give Ubuntu most of the memory (once, ~2 min)

Ubuntu gets half of the PC's memory unless told otherwise. For the measurement it should have most of it.

1. Press **Windows key + R**, type `notepad %UserProfile%\.wslconfig` → **OK** → **Yes** (create a new file).
2. Paste these three lines (main PC, 48 GB):
   ```
   [wsl2]
   memory=42GB
   swap=8GB
   ```
   (The laptop: `memory=` its memory minus 6 GB, e.g. `memory=10GB` for 16 GB.)
3. **File** → **Save**, close Notepad.
4. In the PowerShell window: type `wsl --shutdown` → **Enter**. Then open **Ubuntu 24.04** again from Start.

## 3. Turn sleep off for the night (once)

**Start** → **Settings** → **System** → **Power** (Windows 11: **Power & battery**) → **Screen and sleep** → "When
plugged in, put my device to sleep after" → **Never**. (Put it back after the run.)

## 4. Set up (one command, ~20 min)

In the Ubuntu window, paste this one line (right-click pastes) and press **Enter**:

```
git clone https://github.com/Fresing-nl/CAD-render-animation.git ~/fr && cd ~/fr && python3 tools/local_run.py --setup
```

It asks for your Ubuntu **password** once (`[sudo] password`). It downloads Blender 5.2.3, the Python packages and a
few system parts. **When it worked**, the last lines are:

```
[ok] bpy and OpenCascade load in the venv
[ok] Blender starts
[ok] a virtual screen (xvfb-run)
[info] graphics card: NVIDIA GeForce RTX 3090
[info] AMD Ryzen …: 12 cores / 24 threads, 41.0 GB memory …
ready
```

"NOT ready": copy the whole window's text (select with the mouse, right-click copies) into the lead chat.

## 5. Run (one command, overnight)

```
cd ~/fr && python3 tools/local_run.py
```

It prints one line per finished piece (`[12/131] r7 passed 4.9 min …`). The PC is slow while it runs; best not to
use it. Close nothing – if the window closes, the PC restarts or you press **Ctrl+C**, go on later with:

```
cd ~/fr && python3 tools/local_run.py --resume
```

**When it is done** the last lines say `Done: 131 pieces in … min …` and `Result: /home/<you>/fr-local/<name>/result.json`.
A few pieces may say `failed` – that is fine for the measurement (the worker reads why).

**Second night, with the graphics card** (same pieces, renders on the RTX 3090):

```
cd ~/fr && python3 tools/local_run.py --gpu
```

## 6. Send the result back

1. In the Ubuntu window: `explorer.exe ~/fr-local` → **Enter**. A Windows Explorer window opens with one folder per
   run (named after the PC and the date, `-gpu` for the second).
2. Open each folder and drag its **`result.json`** into the lead chat (the file is small, ~0.3 MB). That is all the
   worker needs.

The laptop: steps 1–6 the same (in step 2 its own memory). One run is enough there (without `--gpu`).

## 7. Afterwards (only if you want Ubuntu gone)

PowerShell → `wsl --unregister Ubuntu-24.04` → **Enter** (deletes Ubuntu with everything in it, ~15 GB). Delete
`%UserProfile%\.wslconfig` with Notepad's **File → Open** or Explorer.

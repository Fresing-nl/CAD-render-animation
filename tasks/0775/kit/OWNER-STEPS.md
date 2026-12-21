# M0 test – Claude Desktop talks to Fresing Render (task 0775) – about 15 minutes

A throw-away test. It checks, on your own PC, that Claude Desktop can read the project open in Fresing Render and ask
for one change, which you Accept or Skip in Fresing Render. Nothing is installed into Fresing Render; only the test
crane is used; nothing leaves your PC except what Claude Desktop itself sends to your Claude plan.

**You need:** Fresing Render (newest version) and Claude Desktop for Windows, signed in.

## 1. Get the kit (1 min)
1. Open https://github.com/Fresing-nl/CAD-render-animation/raw/main/tasks/0775/kit/FresingM0Kit-1.zip – it downloads.
2. Right-click the zip > **Extract All…** > **Extract**. You get a folder **Fresing M0 kit 1**.

## 2. Add the extension to Claude Desktop (2 min)
1. In Claude Desktop: your name (bottom left) > **Settings** > **Extensions**.
2. Drag the file **fresing-render-m0.mcpb** from the kit folder into that page (or **Advanced settings** >
   **Install Extension…** and pick the file).
3. Click **Install**. It may warn that the extension is not verified or not signed: click **Install** anyway.
4. You should see **Fresing Render (M0 test link)**, switched on, with 5 tools.
   **Write down** every warning, and if your plan or company does not allow extensions, say so – then stop here and
   tell me (there is a second way in the kit's folder "fallback").

## 3. Start Fresing Render with the test link (2 min)
1. Close Fresing Render if it is open.
2. Double-click **Start Fresing Render with the M0 test link.bat** in the kit folder. If Windows says "Windows
   protected your PC": **More info** > **Run anyway** (write it down). A black window opens, then Fresing Render.
   Leave the black window open.
3. In Fresing Render: **Fresing** menu (top) > **Learn…** > the **Crane**'s **View**. (If it says the Learning hub
   is made first, wait the few minutes and press **View** again.) The crane opens; its boom and trolley can move.
4. **Fresing** menu > **M0 test link: off – switch on** (at the bottom of the menu; the same entries are also in the
   small **M0** menu in the top bar). The entry now reads **M0 test link: ON**.
   If Windows Firewall or your virus scanner asks anything: click **Cancel** (not Allow) and write down what it said.

## 4. Ask Claude Desktop (5–8 min)
Start a **new chat** in Claude Desktop and send these, one at a time. The first time, Claude Desktop asks whether it
may use a tool of "Fresing Render (M0 test link)": click **Allow** (write down what the choices were).
1. `Which project is open in Fresing Render, and how many parts does it have?`
2. `Which parts of the crane can move, and how far?`
3. `List the first 10 parts of the crane by name.`
4. `Set the boom's limits to -2° and 37°.`
   → In Fresing Render a small window **"M0 test link – the AI app asks"** comes up: **Limits of joint 'Boom' …**.
   Click **Accept**. Claude should say it is done. (If you closed the window with Cancel: the card is still in the
   **Fresing** menu, "M0 card waiting …" – Accept or Skip there.)
5. `Set the trolley's limits to 0 and 1750 mm.` – this time **wait about 1½ minutes** before you click **Accept**.
   Claude should say it waits for you. After Accept, write in the chat `I accepted it` – Claude should check and
   confirm.

For each question note roughly how long Claude took (a few seconds, half a minute …) and if anything went wrong.

## 5. Send me the results (2 min)
1. In Fresing Render: **Fresing** menu > **M0: copy the report**.
2. Paste it into our chat (Ctrl+V), and add in a few words:
   - did questions 1–5 get right answers? roughly how long each?
   - every warning you saw (Claude Desktop's install, SmartScreen, firewall, virus scanner, the tool permission);
   - your Claude plan (Pro, Max, Team …).

## 6. Clean up (1 min)
1. Close Fresing Render (do not save the crane). The black window closes by itself.
2. Claude Desktop > **Settings** > **Extensions** > Fresing Render (M0 test link) > **Uninstall**.
3. Delete the kit folder and the zip. (The folder `%APPDATA%\Fresing Render\m0_link` may be deleted too.)

---
Fallback (only if step 2 fails): the folder **fallback (only if step 2 fails)** has **Show the Claude config
lines.bat**: it prints lines for Claude Desktop's **Settings > Developer > Edit Config**. Tell me first – we do it
together.

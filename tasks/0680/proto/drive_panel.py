"""Task 0680 prototype: the "operator" – headless Chromium clicks the panel page like a person would (Playwright).

  python drive_panel.py --url http://127.0.0.1:8680/ --scenario gantry|crane|guard --shot <png> [--presses 40]

gantry: tick "simulated PLC", Reset, Start, then ``--presses`` short jogs (X+ / X− / Y / Z, 0.4 s held, 0.5 s apart),
        a long X+ hold into the limit switch, the E-stop and Reset / Start again.
crane:  Start, trolley out 2.2 s and release (the PLC ramps it down; the load swings), wait, hoist down, boom up a
        little, the trolley's "joystick" (the slider) back at −60 %, then trolley out again and the E-stop while it
        runs (the brakes stop it hard: the big swing), wait, E-stop out, Reset.
guard:  only tick + Start + a jog: against a server that must refuse writes (the panel stays read only).
"""
from __future__ import annotations

import argparse
import time

from playwright.sync_api import sync_playwright

CHROME = "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8680/")
    p.add_argument("--scenario", default="gantry")
    p.add_argument("--presses", type=int, default=40)
    p.add_argument("--shot", default="")
    a = p.parse_args()
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        pg = br.new_page(viewport={"width": 600, "height": 470}, device_scale_factor=2)
        for _ in range(60):
            try:
                pg.goto(a.url)
                break
            except Exception:
                time.sleep(1)
        pg.wait_for_selector("#j1p", timeout=60000)
        time.sleep(1.0)

        def hold(sel, s):
            pg.locator(sel).dispatch_event("pointerdown")
            time.sleep(s)
            pg.locator(sel).dispatch_event("pointerup")

        def click(sel):
            hold(sel, 0.15)
            time.sleep(0.3)

        pg.check("#tick")
        time.sleep(0.5)
        click("#reset")
        click("#start")
        if a.scenario == "gantry":
            seq = ["#j1p", "#j1n", "#j2p", "#j2n", "#j3n", "#j3p"]
            for i in range(a.presses):
                hold(seq[i % len(seq)], 0.4)
                time.sleep(0.5)
            hold("#j1p", 5.0)                   # into the limit switch at X = 850 mm
            time.sleep(0.5)
            if a.shot:
                pg.screenshot(path=a.shot)
            hold("#j1n", 1.5)
            pg.click("#estop")
            time.sleep(1.0)
            hold("#j1p", 0.5)                   # nothing moves while the E-stop is in
            pg.click("#estop")
            click("#reset")
            click("#start")
            hold("#j1n", 1.0)
        elif a.scenario == "crane":
            time.sleep(1.0)
            hold("#j2p", 2.2)                   # trolley out; released = the PLC ramps it down, the load swings on
            time.sleep(7.0)
            if a.shot:
                pg.screenshot(path=a.shot)
            hold("#j3p", 1.5)                   # hoist: more rope
            time.sleep(1.0)
            hold("#j1p", 2.0)                   # boom up
            time.sleep(1.0)
            r = pg.locator("#joy2")            # the trolley back with the "joystick" at −60 %
            r.evaluate("e => { e.value = -60; e.dispatchEvent(new Event('input')); }")
            time.sleep(2.0)
            r.evaluate("e => { e.value = 0; e.dispatchEvent(new Event('change')); }")
            time.sleep(5.0)
            pg.locator("#j2p").dispatch_event("pointerdown")   # trolley out again – and the E-stop while it runs
            time.sleep(1.8)
            pg.click("#estop")
            pg.locator("#j2p").dispatch_event("pointerup")
            time.sleep(9.0)
            pg.click("#estop")
            click("#reset")
        else:
            hold("#j1p", 1.0)
            time.sleep(1.0)
            if a.shot:
                pg.screenshot(path=a.shot)
        time.sleep(1.0)
        br.close()


if __name__ == "__main__":
    main()

"""The words of the page (task 0889d); ``tools/spmt_page.py`` makes index.html from them, ``tools/support_sheet.py`` its pictures."""
from spmt_page import table

TASK = "0889d"
SEARCH = "Review page with pictures of models carried on a heavy transporter: supports placed by the app and changed by hand. Tick what is good, write a remark, copy the answer."
TITLE = "Carry my model, round 2: supports by hand"
LEAD = ("<p>New: parts 1 to 5. The app still places the supports by itself; now you can change every one of them by hand, with its own size and material. "
        "Parts 6 to 12 are the pictures of round 1.</p>"
        "<p>Tick what is good, write a remark where it is not, press <b>Copy my answer</b> at the bottom and paste the line in the chat. Click a picture to see it large.</p>")

CLIP = ('<figure><video src="img/move_a_support.mp4" poster="img/move_a_support.jpg" controls muted playsinline preload="metadata" style="width:100%;height:auto;display:block"></video>'
        '<figcaption>18 seconds. Taken picture by picture in the real app with a simulated mouse, so it says nothing about speed on your PC.</figcaption></figure>')

PARTS = [
    ("auto", "What the app proposes", "A made-up separator, 88 t. One press of the button: three beams with stools under its frame, a saddle under the drum, chains.",
     [("auto_wide", "The proposal"), ("auto_close", "Close by")], 2, ""),
    ("hand", "The same after changes by hand", "The first beam moved 1.4 m with its stools, the third beam made 5.6 m long, a stack of timber blocks added under the drum, the saddle changed to a yellow steel cradle. "
     "Heights and tonnes were worked out again by themselves; the chains found a way past the new cradle.",
     [("hand_wide", "Changed by hand"), ("hand_close", "Close by")], 2, ""),
    ("move", "Moving a support", "Click a support, press G, move the mouse. Its height follows the load, and the tonnes beside every support change while it moves.", [], 1, CLIP),
    ("materials", "What supports are made of", "In front, from right to left: steel painted, bare and galvanised, hardwood, softwood, timber mats, stacked blocks, concrete, rubber. On top: timber, rubber, plywood, felt or nothing. "
     "Behind: a cradle, a timber saddle, a trestle, a galvanised beam.", [("materials", "All materials side by side")], 1, ""),
    ("box", "The box of one support", "Kind, material, layer on top, paint, sizes and place of the support you clicked. Below it the list: how many tonnes stand on each and how many it may carry.", [("panel", "With one stool selected")], 4,
     "<h3>What you can do</h3>" + table(["You want", "Do this"], [
         ["Move it", "G or <b>Move</b>. X or Y: only along or across. Esc: back"], ["Turn it", "R or <b>Turn</b>, or <b>Turn by 90°</b>"], ["One more of the same", "<b>Copy</b>"],
         ["A new one", "<b>Add a piece</b>, then click on the bed or on the part it is to hold"], ["One away", "<b>Remove</b> or Delete"], ["Two together", "Shift+click both, then move"],
         ["All alike", "<b>All supports</b>: material, layer, paint, new or worn"], ["The app's own again", "<b>Automatic again</b> for one, <b>All automatic again</b> for all"]])
     + "<p>What you changed is marked <b>yours</b> and stays when the weight, the lines or the model change. A support that is too weak or too short is allowed; one sentence says so.</p>"
       "<p>The tonnes are an estimate: the load is taken as stiff, and part of the material strengths are estimates too. It is no strength calculation.</p>"),
    ("ship", "A ship section on stools", "165 t on two trains of 8 lines. Beams across both trains, stools that end right under the hull, chains to the bed. The steps are one of the pieces you add by a click.",
     [("ship_cam1", "From the front corner"), ("ship_cam2", "From the other end"), ("grey_cam1", "Shape only, no colours")], 1, ""),
    ("stool", "Close at a stool", "Steel stool with a foot plate, gussets and hand holes; hardwood on top, cut to the slope of the hull. A thin layer of wood lies under every beam: steel never lies on steel.",
     [("ship_stool2", "In colour"), ("grey_stool2", "Shape only")], 2, ""),
    ("chain", "Close at a chain", "Chain from the eye of the bed to the load, with a red tensioner. It stops at the hull with a plate welded on.", [("ship_chain1", "On the ship section"), ("mill_chain", "On the milling machine")], 2, ""),
    ("machine", "A machine of the app", "The app's own test milling machine, 14 t. It is short and heavy, so two long beams lie on the bed first and the beams across lie on them.",
     [("mill_cam1", "From the corner"), ("mill_stool", "Its feet and its bed each get their own height")], 2, ""),
    ("tube", "A monopile in saddles", "A tube is recognised by itself and gets two saddles with wood along the curve, and straps over it.", [("monopile_cam1", "The whole tube"), ("monopile_saddle", "Close at a saddle")], 1, ""),
    ("stands", "Left on stands", "At the end of the way yellow stands come under the ends of the beams. The bed goes down, the chains come off, the transporter drives out from under it.",
     [("transformer_cam1", "A transformer, just before it is set down")], 1, ""),
    ("loads", "Loads of our own", "To try a transporter without a model; the separator above is the ninth. Every size is a number you can type.",
     [("tp_cam1", "Transition piece"), ("tp_beam", "Its foot on the beams"), ("jacket_foot_cam1", "Jacket foot"), ("column_cam1", "Refinery column"), ("bridge_beam_cam1", "Bridge beam"), ("tunnel_head_cam1", "Tunnel machine head"),
      ("crane_cam1", "The app's test crane, typed as 40 t")], 2, ""),
]

END = ('<section class="end"><h2>Beside the real ones</h2><p>The pictures of real ones belong to their makers, so here are only the links:</p><ul>'
       '<li><a href="https://www.goldhofer.com/en/press/current-news/bridge-launch-on-the-brenner-motorway-in-just-one-night">Goldhofer: a bridge on jacking towers</a></li>'
       '<li><a href="https://www.tii-group.com/tii-scheuerle/our-solutions/spmt/scheuerle-spmt">Scheuerle: loads on their transporters</a></li>'
       '<li><a href="https://storage.bigge.com/webstorage/crane-charts/ENERPAC_JS.pdf">Enerpac jacking towers (PDF, sizes)</a></li></ul>'
       "<h2>Not made</h2><p>Turntables for one long load on two loose transporters, and stop plates welded on the beams. Say so if you want them.</p></section>")

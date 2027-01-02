"""One self-contained, offline film. No templated markup from the project or a reply."""
import base64
import json


def write(out, movie, stamp, parts=()):
    """Stream in multiples of three bytes to keep padding at the very end."""
    out.write(HEAD.encode())
    while chunk := movie.read(3 * 65536):
        out.write(base64.b64encode(chunk))
    data = json.dumps(dict(film=stamp, parts=list(parts))).replace("<", r"\u003c")
    out.write(PAGE.replace("/*DATA*/", data).encode())


HEAD = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'none'; media-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Film review · Fresing Render</title>
<style>
*{box-sizing:border-box}
body{margin:auto;max-width:900px;background:#101921;color:#f1f5f8;font:16px/1.45 system-ui,sans-serif;padding:0 16px 40px}
header,.row{display:flex;align-items:center;justify-content:space-between;gap:10px}
header{margin:18px 0}
h1{font-size:21px;margin:0}
small,p,label{color:#becdd8;font-size:14px}
small{letter-spacing:.04em}
#stage{position:relative;background:black;border-radius:12px;overflow:hidden}
video,canvas{display:block;width:100%}
canvas{position:absolute;inset:0;height:100%;touch-action:none;cursor:crosshair}
[hidden]{display:none!important}
button,input,textarea,.file{font:inherit;min-height:44px;border:0;border-radius:8px;padding:10px 14px}
button,.file{cursor:pointer;background:#293e50;color:white;font-weight:600}
button:disabled{opacity:.55}
button:focus-visible,input:focus,textarea:focus,.file:focus-within{outline:2px solid #ffc45f}
.primary{background:#75e3c9;color:#092922}
input,textarea{width:100%;background:#101921;color:white;border:1px solid #526576;margin:4px 0 10px}
textarea{resize:vertical;display:block}
#edit{background:#1b2b38;padding:14px;border-radius:12px}
.row{margin:12px 0;flex-wrap:wrap}
#edit .row{margin:0}
time{font-variant-numeric:tabular-nums;color:#75e3c9}
#list button{display:block;text-align:left;width:100%;margin:8px 0;overflow-wrap:anywhere;font-weight:400}
#list time{margin-right:12px;font-weight:600}
.file{position:relative;font-size:14px;overflow:hidden}
.file input{position:absolute;inset:0;opacity:0;margin:0;cursor:pointer}
footer{border-top:1px solid #384b5a;margin-top:18px}
#status{min-height:21px}
</style>
<body><header><h1>Film review</h1><small>Fresing Render</small></header>
<div id="stage"><video id="film" playsinline controls preload="auto" src="data:video/mp4;base64,"""


PAGE = r'''"></video><canvas id="ink" hidden></canvas></div>
<div class="row"><button id="pause" class="primary" disabled>+ Note here</button>
<time id="clock">0.00 s</time><button id="save" disabled>Save notes</button></div>
<div id="edit" hidden>
<div class="row"><label>Drag on the film to draw an arrow.</label><button id="clear">Clear</button></div>
<label>Your name<input id="author" maxlength="80" autocomplete="off"></label>
<label id="pick" hidden>Part (optional)<input id="part" list="parts" autocomplete="off"></label><datalist id="parts"></datalist>
<label>What did you notice?<textarea id="words" rows="2" maxlength="1000"></textarea></label>
<div class="row"><button id="cancel">Cancel</button><button id="add" class="primary">Keep note</button></div>
</div>
<p role="status" id="status">Play the film and tap Note here to pause it.</p>
<div id="list"></div>
<footer><p>Save before closing. Send the .frnotes file back to the person who sent you the film. Nothing is sent automatically.</p>
<label class="file">Open answers<input type="file" id="reply" accept=".franswers,application/json"></label></footer>
<script>
"use strict";
const $ = id => document.getElementById(id);
const {film,parts} = /*DATA*/;
const video = $("film"), canvas = $("ink"), ctx = canvas.getContext("2d");
const random = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), x => x.toString(16).padStart(2,"0")).join("");
const session = random(), notes = [];
const say = text => $("status").textContent = text;
const seconds = t => t.toFixed(2) + " s";
const clean = s => s.replace(/[\p{Cc}\p{Cf}\p{Cs}\s]+/gu," ").trim();
let arrow, start, dirty = false, showing = false;
if (parts.length) {
  $("pick").hidden = false;
  for (const p of parts) $("parts").append(new Option(p,p));
}
function draw(a) {
  arrow = a;
  const w = canvas.width = video.videoWidth, h = canvas.height = video.videoHeight;
  if (!a) return;
  const [x,y,u,v] = a.map((n,i) => n * (i%2 ? h : w));
  const size = w * .045, angle = Math.atan2(v-y,u-x);
  ctx.lineCap = ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(u,v);
  for (const d of [-.5,.5]) {
    ctx.moveTo(u,v); ctx.lineTo(u-size*Math.cos(angle+d),v-size*Math.sin(angle+d));
  }
  for (const [color,line] of [["#111",.014],["#ffcd52",.008]]) {
    ctx.lineWidth=w*line; ctx.strokeStyle=color; ctx.stroke();
  }
}
function point(e) {
  const b=canvas.getBoundingClientRect();
  return [(e.clientX-b.left)/b.width,(e.clientY-b.top)/b.height].map(n=>Math.max(0,Math.min(1,n)));
}
canvas.onpointerdown = e => {start=point(e); canvas.setPointerCapture(e.pointerId)};
canvas.onpointermove = e => {if(start) draw([...start,...point(e)])};
canvas.onpointerup = e => {if(start) draw([...start,...point(e)]); start=null};
canvas.onpointercancel = () => start=null;
$("clear").onclick = () => draw(null);
function mode(edit, view=false) {
  showing = view;
  $("edit").hidden = !edit;
  $("pause").disabled = edit;
  $("save").disabled = edit || !notes.length;
  $("reply").disabled = edit;
  $("list").hidden = edit;
  video.controls = canvas.hidden = !edit && !view;
  $("pause").textContent = view ? "Back to film" : "+ Note here";
  canvas.style.pointerEvents = view ? "none" : "auto";
  draw(null);
}
video.onloadedmetadata = () => $("pause").disabled=false;
if(video.readyState) video.onloadedmetadata();
video.ontimeupdate = () => $("clock").textContent=seconds(video.currentTime);
video.onerror = () => say("Open this file in a browser that plays MP4 video.");
$("pause").onclick = () => {
  video.pause();
  mode(!showing);
  say("");
};
$("cancel").onclick = () => {mode(false); $("words").value=$("part").value=""};
function list(row,answer="") {
  const button=document.createElement("button"), time=document.createElement("time");
  time.textContent=seconds(row.t0);
  button.append(time,document.createTextNode([row.part,row.text,answer].filter(Boolean).join(" · ")));
  button.onclick = () => {
    video.pause(); video.currentTime=row.t0; mode(false,true); draw(row.arrow);
    say(answer || row.text);
  };
  $("list").prepend(button);
}
$("add").onclick = () => {
  const by=clean($("author").value), text=clean($("words").value), part=$("part").value;
  if(!by || !text) return say("Fill in your name and a few words.");
  if(part && !parts.includes(part)) return say("Pick a part from the list or clear the part box.");
  const t0 = video.currentTime;
  const row={text,by,t0,t1:t0,stamp:session+random(),when:new Date().toISOString()};
  if(arrow) row.arrow=arrow;
  if(part) row.part=part;
  if(notes.length>=500 || file([...notes,row]).size>2000000)
    return say("This file is full. Save your notes and reopen the film for more.");
  notes.push(row); dirty=true; list(row);
  $("author").readOnly=true;
  $("cancel").click();
  say("Note kept. Save notes before closing.");
};
function file(rows) {
  return new Blob([JSON.stringify({version:1,film,notes:rows})],{type:"application/octet-stream"});
}
$("save").onclick = () => {
  const link=document.createElement("a");
  link.href=URL.createObjectURL(file(notes));
  link.download="film-"+session.slice(0,8)+".frnotes";
  document.body.append(link); link.click(); link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),60000);
  dirty=false; say("Check your downloads for "+link.download);
};
$("reply").onchange = async e => {
  try {
    const f=e.target.files[0];
    if(f.size>8000000) throw Error();
    const data=JSON.parse(await f.text());
    if(!Array.isArray(data.answers) || !data.answers.length || data.answers.length>500 ||
       data.answers.some(r=>!Number.isFinite(r.t0) || typeof r.text!=="string" || typeof r.answer!=="string")) throw Error();
    for(const row of data.answers) list(row,row.answer);
    say(data.film===film ? "Answers opened. Tap a note to see it." : "These answers are for another film. Check the times.");
  } catch {say("Could not read the answers. Choose a .franswers file.")}
};
window.onbeforeunload=e=>{if(dirty || $("words").value){e.preventDefault();e.returnValue=""}};
</script></body></html>'''

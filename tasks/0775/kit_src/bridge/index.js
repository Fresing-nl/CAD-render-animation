// Task 0775 – M0 test bridge (THROW-AWAY, never app code). The program Claude Desktop starts (a desktop extension,
// .mcpb, type "node": Claude Desktop runs it with its own Node). MCP over stdio, one JSON-RPC message per line –
// the same messages as study 0750's bridge.py: the 2026-07-28 form (server/discover, resultType) and the older
// initialize handshake. Every tool call goes to the running Fresing Render through the link file m0_link.py writes.
// A changing tool waits up to WAIT_S for the card (Accept / Skip); then it answers "waiting for the user" with the
// card id and tells the app to keep the card (detach) – card_state reads it later.
// Node standard library only. Writes a log next to the link files: bridge-log.txt (no project data, only names and times).
"use strict";
const fs = require("fs");
const net = require("net");
const os = require("os");
const path = require("path");
const readline = require("readline");

const VERSIONS = ["2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const KIT = "M0 kit 1";
const LINK_DIR = process.env.FRESING_M0_LINK_DIR || (process.platform === "win32"
  ? path.join(process.env.APPDATA || os.homedir(), "Fresing Render", "m0_link")
  : path.join(os.homedir(), ".config", "fresing_render", "m0_link"));
const ANSWER_S = Number(process.env.FRESING_M0_ANSWER_S || 20);   // the app must answer or put up a card by then
const WAIT_S = Number(process.env.FRESING_M0_WAIT_S || 50);       // how long a call waits on a card
const TOOLS = JSON.parse(fs.readFileSync(path.join(__dirname, "tools.json"), "utf8"));
const T0 = Date.now();
let CLIENT = "unknown";

function log(text) {
  try {
    fs.mkdirSync(LINK_DIR, { recursive: true });
    const stamp = new Date().toISOString().replace("T", " ").slice(0, 19);
    fs.appendFileSync(path.join(LINK_DIR, "bridge-log.txt"),
      `${stamp} +${((Date.now() - T0) / 1000).toFixed(1)}s pid ${process.pid} ${text}\n`);
  } catch (e) { /* a log that cannot be written must not stop the bridge */ }
}

function send(obj) { process.stdout.write(JSON.stringify(obj) + "\n"); }

function toolList(readOnly) {
  return TOOLS.filter(t => !readOnly || t.kind === "read").map(t => ({
    name: t.name, description: t.description, inputSchema: t.input_schema,
    annotations: { readOnlyHint: t.kind === "read", destructiveHint: false, openWorldHint: false },
  }));
}

function alive(pid) {
  try { process.kill(pid, 0); return true; } catch (e) { return e.code === "EPERM"; }
}

function openApps() {
  let names = [];
  try { names = fs.readdirSync(LINK_DIR); } catch (e) { return []; }
  const apps = [];
  for (const n of names) {
    if (!/^\d+\.json$/.test(n)) continue;
    try {
      const d = JSON.parse(fs.readFileSync(path.join(LINK_DIR, n), "utf8"));
      if (alive(Number(d.pid))) apps.push(d);
    } catch (e) { /* half written: skip this time */ }
  }
  return apps.sort((a, b) => Number(b.active) - Number(a.active));
}

// ---- one connection to one app; replies matched to calls by id ----
const APP = { sock: null, pid: 0, project: "", others: 0, waiting: new Map(), next: 1, buf: "" };

function closeApp() {
  if (APP.sock) { try { APP.sock.destroy(); } catch (e) { } }
  APP.sock = null;
  for (const w of APP.waiting.values()) w.push({ gone: true });
}

function ensure() {
  return new Promise(resolve => {
    if (APP.sock && alive(APP.pid)) return resolve(null);
    closeApp();
    const apps = openApps();
    if (!apps.length) return resolve("Fresing Render is not open, or its M0 test link is off. Ask the user to " +
      "open Fresing Render with the M0 kit's start file and switch the link on (Fresing menu > M0 test link).");
    const d = apps[0];
    APP.buf = "";
    const s = net.createConnection({ host: "127.0.0.1", port: Number(d.port) });
    let first = true, done = false;
    const fail = (why) => { if (!done) { done = true; try { s.destroy(); } catch (e) { } log("connect failed: " + why); resolve("Fresing Render did not answer (" + why + "). Ask the user to check it is open and the M0 link is on."); } };
    s.setTimeout(5000, () => fail("time-out"));
    s.on("error", e => fail(e.code || String(e)));
    s.on("connect", () => s.write(JSON.stringify({ hello: d.code, client: "mcp:" + CLIENT }) + "\n"));
    s.on("data", chunk => {
      APP.buf += chunk.toString("utf8");
      let i;
      while ((i = APP.buf.indexOf("\n")) >= 0) {
        const line = APP.buf.slice(0, i); APP.buf = APP.buf.slice(i + 1);
        let msg; try { msg = JSON.parse(line); } catch (e) { continue; }
        if (first) {
          first = false;
          if (!msg.ok) { fail("refused"); return; }
          done = true; s.setTimeout(0);
          APP.sock = s; APP.pid = Number(d.pid); APP.project = msg.project || ""; APP.others = apps.length - 1;
          log(`connected to the app (pid ${d.pid}, port ${d.port}, app ${d.version}, ${apps.length} open)`);
          resolve(null);
          continue;
        }
        const w = APP.waiting.get(msg.id);
        if (w) w.push(msg);
      }
    });
    s.on("close", () => { if (APP.sock === s) { log("the app closed the connection"); closeApp(); } else fail("closed"); });
  });
}

// a waiter: a queue of messages for one call, with a promise for the next one
function waiter() {
  const q = []; let wake = null;
  return {
    push(m) { q.push(m); if (wake) { const w = wake; wake = null; w(); } },
    next(ms) {
      if (q.length) return Promise.resolve(q.shift());
      return new Promise(res => {
        const t = setTimeout(() => { wake = null; res(null); }, Math.max(0, ms));
        wake = () => { clearTimeout(t); res(q.shift()); };
      });
    },
  };
}

async function ask(payload, flag) {
  const err = await ensure();
  if (err) return { error: err };
  const mid = APP.next++;
  const w = waiter();
  APP.waiting.set(mid, w);
  flag.appId = mid;
  try {
    APP.sock.write(JSON.stringify(Object.assign({}, payload, { id: mid })) + "\n");
    let deadline = Date.now() + ANSWER_S * 1000, card = null;
    for (;;) {
      if (flag.cancelled) return null;
      const m = await w.next(Math.min(500, deadline - Date.now()));
      if (flag.cancelled) return null;
      if (m === null || m === undefined) {
        if (Date.now() < deadline) continue;
        if (card) {
          APP.sock && APP.sock.write(JSON.stringify({ detach: mid }) + "\n");
          log(`card ${card.id} not answered in ${WAIT_S} s: told the AI app "waiting for the user"`);
          return { result: { card: card.id, state: "waiting for the user", title: card.title,
            note: "The card is still up in Fresing Render. Tell the user to Accept or Skip it there, then call " +
                  "card_state with this card id to see the result. Do not ask for the same change again." } };
        }
        APP.sock && APP.sock.write(JSON.stringify({ cancel: mid }) + "\n");
        return { error: "Fresing Render does not answer: it may be busy (a long job, a dialog open). Nothing changed." };
      }
      if (m.gone) return { error: "Fresing Render was closed (or its M0 link switched off) while this ran." };
      if ("card" in m) { card = { id: m.card, title: m.title }; deadline = Date.now() + WAIT_S * 1000; log(`card ${m.card} up`); continue; }
      return m;
    }
  } catch (e) {
    closeApp();
    return { error: "The connection to Fresing Render broke. Nothing changed after that." };
  } finally {
    APP.waiting.delete(mid);
  }
}

function result(id, res, legacy) {
  if (!legacy) res = Object.assign({}, res, { resultType: "complete" });
  send({ jsonrpc: "2.0", id, result: res });
}

const CALLS = new Map();

async function doCall(id, params, legacy) {
  const flag = CALLS.get(id);
  const name = params.name || "", args = params.arguments || {};
  const t0 = Date.now();
  if (!TOOLS.some(t => t.name === name)) {
    send({ jsonrpc: "2.0", id, error: { code: -32602, message: "Unknown tool: " + name } });
    return;
  }
  log(`call ${name} ${JSON.stringify(args).slice(0, 200)}`);
  const ans = await ask({ call: name, args }, flag);
  CALLS.delete(id);
  if (ans === null || flag.cancelled) { log(`call ${name} cancelled by the AI app after ${((Date.now() - t0) / 1000).toFixed(1)} s`); return; }
  let body, isErr;
  if (ans.error && !("result" in ans)) { body = { error: ans.error }; isErr = true; }
  else {
    body = ans.result; isErr = Boolean(ans.error);
    if (APP.others) body = { app: APP.project, note: `${APP.others + 1} Fresing Render windows are open; this went to the one used last.`, result: body };
  }
  log(`answer ${name} after ${((Date.now() - t0) / 1000).toFixed(2)} s${isErr ? " (error)" : ""}: ${JSON.stringify(body).slice(0, 160)}`);
  result(id, {
    content: [{ type: "text", text: JSON.stringify(body) }],
    structuredContent: (body && typeof body === "object" && !Array.isArray(body)) ? body : { result: body },
    isError: isErr,
  }, legacy);
}

let legacy = false;
log(`start (${KIT}, node ${process.version}, ${process.platform} ${os.release()}, link folder ${LINK_DIR})`);
const rl = readline.createInterface({ input: process.stdin });
rl.on("line", async line => {
  line = line.trim();
  if (!line) return;
  let msg;
  try { msg = JSON.parse(line); } catch (e) { send({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }); return; }
  const method = msg.method, id = msg.id, params = msg.params || {};
  const ci = params.clientInfo || ((params._meta || {})["io.modelcontextprotocol/clientInfo"]) || {};
  if (ci && ci.name) CLIENT = String(ci.name).slice(0, 60) + (ci.version ? " " + String(ci.version).slice(0, 20) : "");
  const info = { name: "fresing-render-m0", version: "0.0.1" };
  const instructions = "You are connected to Fresing Render on the user's PC (a throw-away test link, task 0775). " +
    "Read the project with the reading tools. A change is shown to the user as a card in Fresing Render; nothing " +
    "changes until they click Accept. A skipped card means: do not try the same step again.";
  if (method === "initialize") {
    legacy = true;
    const want = params.protocolVersion || "";
    const ver = VERSIONS.slice(1).includes(want) ? want : VERSIONS[1];
    log(`initialize from ${CLIENT}: asked ${want}, answered ${ver}`);
    send({ jsonrpc: "2.0", id, result: { protocolVersion: ver, capabilities: { tools: { listChanged: false } }, serverInfo: info, instructions } });
  } else if (method === "server/discover") {
    log(`server/discover from ${CLIENT}`);
    result(id, { supportedVersions: VERSIONS, capabilities: { tools: {} }, _meta: { "io.modelcontextprotocol/serverInfo": info }, instructions }, legacy);
  } else if (method === "ping") {
    result(id, {}, legacy);
  } else if (method === "tools/list") {
    let locked = false;
    if (!(await ensure())) { const a = await ask({ tools: true }, {}); locked = Boolean(a && a.locked); }
    log(`tools/list (${locked ? "Client view: reading tools only" : "all tools"})`);
    result(id, { tools: toolList(locked) }, legacy);
  } else if (method === "tools/call") {
    CALLS.set(id, { cancelled: false });
    doCall(id, params, legacy);
  } else if (method === "notifications/cancelled") {
    const f = CALLS.get(params.requestId);
    if (f) {
      f.cancelled = true;
      log(`the AI app cancelled call ${params.requestId}` + (params.reason ? ": " + params.reason : ""));
      if (f.appId && APP.sock) APP.sock.write(JSON.stringify({ cancel: f.appId }) + "\n");
    }
  } else if (method && method.startsWith("notifications/")) {
    // initialized etc.
  } else if (id !== undefined && id !== null) {
    log(`unknown method ${method}`);
    send({ jsonrpc: "2.0", id, error: { code: -32601, message: "Method not found: " + method } });
  }
});
rl.on("close", () => { log("stdin closed: the AI app stopped the bridge"); closeApp(); process.exit(0); });

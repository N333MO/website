// The "login" is a GitHub token: GitHub itself decides who may change the site.
// The token is kept in this tab only (sessionStorage) and sent only to api.github.com.
const $ = s => document.querySelector(s);
const MAX = 95 * 1024 * 1024;
let cfg, site, screens, pending = {};
const say = t => $("#status").textContent = t;

async function gh(path, opts = {}) {
  const r = await fetch(`https://api.github.com/repos/${cfg.owner}/${cfg.repo}${path}`, {
    ...opts, cache: "no-store",
    headers: { Authorization: `Bearer ${cfg.token}`, Accept: "application/vnd.github+json" }
  });
  if (!r.ok) {
    const hint = {401:"Token rejected.", 403:"Token lacks permission (needs Contents: Read and write).",
                  404:"Repository, branch or file not found."}[r.status] || "";
    const e = new Error(`GitHub ${r.status}. ${hint}`); e.status = r.status; throw e;
  }
  return r.json();
}
const post = (p, body, method = "POST") => gh(p, { method, body: JSON.stringify(body) });
const fromB64 = s => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\n/g,"")), c => c.charCodeAt(0)));
const fileB64 = f => new Promise((ok, no) => {
  const r = new FileReader(); r.onload = () => ok(r.result.split(",")[1]); r.onerror = () => no(r.error); r.readAsDataURL(f);
});

async function open_() {
  say("Signing in…");
  const repo = await gh("");
  if (!repo.permissions?.push) throw new Error("This token cannot write to that repository.");
  const file = await gh(`/contents/data/site.json?ref=${encodeURIComponent(cfg.branch)}`);
  site = JSON.parse(fromB64(file.content));
  screens = await (await fetch("data/screens.json", {cache:"no-store"})).json();
  sessionStorage.setItem("n333", JSON.stringify(cfg));
  $("#login").hidden = true; $("#panel").hidden = false; $("#token").value = "";
  render(); say("");
}

function el(tag, props = {}, ...kids) {
  const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n;
}
function render() {
  $("#map").querySelectorAll("b").forEach(b => b.remove());
  $("#videos").replaceChildren(...screens.map(({id, quad}, i) => {
    const mid = k => quad.reduce((s,p) => s+p[k], 0) / 4 * 100 + "%";
    const tag = el("b", {textContent: i+1}); tag.style.left = mid(0); tag.style.top = mid(1); $("#map").append(tag);
    const now = el("span", {textContent: pending[id]?.name || site.videos[id]?.split("/").pop() || "— empty —"});
    const input = el("input", {type:"file", accept:"video/mp4,video/webm"});
    input.onchange = () => {
      const f = input.files[0]; if (!f) return;
      if (f.size > MAX) { input.value = ""; return say(`${f.name} is over 95 MB. Compress it first.`); }
      pending[id] = f; now.textContent = f.name + " (not published yet)"; say("");
    };
    const rm = el("button", {type:"button", textContent:"Remove"});
    rm.onclick = () => { delete pending[id]; delete site.videos[id]; input.value = ""; now.textContent = "— empty —"; };
    return el("div", {className:"row vid"}, el("strong", {textContent:i+1}), now, input, rm);
  }));
  renderLinks();
}
function renderLinks() {
  $("#links").replaceChildren(...site.links.map((l, i) => {
    const field = (k, ph) => { const n = el("input", {value: l[k] || "", placeholder: ph}); n.oninput = () => l[k] = n.value.trim(); return n; };
    const rm = el("button", {type:"button", textContent:"Remove"});
    rm.onclick = () => { site.links.splice(i,1); renderLinks(); };
    return el("div", {className:"row lnk"}, field("label","NAME"), field("sub","short note"), field("url","https://…"), rm);
  }));
}

async function publish() {
  const bad = site.links.find(l => l.url && !/^https?:\/\//i.test(l.url));
  if (bad) return say(`The ${bad.label} link must start with https://`);
  const ref = `/git/ref/heads/${cfg.branch}`;
  const head = (await gh(ref)).object.sha;
  const base = (await gh(`/git/commits/${head}`)).tree.sha;
  const before = JSON.parse(fromB64((await gh(`/contents/data/site.json?ref=${head}`)).content));
  const tree = [], videos = {...site.videos};
  for (const [id, f] of Object.entries(pending)) {
    say(`Uploading ${f.name}…`);
    const ext = /\.webm$/i.test(f.name) ? "webm" : "mp4";
    const path = `videos/screen-${id}-${Date.now()}.${ext}`;
    const blob = await post("/git/blobs", {content: await fileB64(f), encoding:"base64"});
    tree.push({path, mode:"100644", type:"blob", sha: blob.sha});
    videos[id] = path;
  }
  const kept = new Set(Object.values(videos));
  for (const old of new Set(Object.values(before.videos || {})))
    if (!kept.has(old) && old.startsWith("videos/")) tree.push({path: old, mode:"100644", type:"blob", sha: null});
  const next = {...site, videos};
  tree.push({path:"data/site.json", mode:"100644", type:"blob", content: JSON.stringify(next, null, 2) + "\n"});
  say("Saving…");
  const t = await post("/git/trees", {base_tree: base, tree});
  const c = await post("/git/commits", {message:"Update site from config panel", tree: t.sha, parents:[head]});
  await post(`/git/refs/heads/${cfg.branch}`, {sha: c.sha}, "PATCH");
  site = next; pending = {}; render();
  say("Published. GitHub Pages usually takes a minute or two to update.");
}

$("#login").onsubmit = e => {
  e.preventDefault();
  cfg = Object.fromEntries(["owner","repo","branch","token"].map(k => [k, $("#"+k).value.trim()]));
  open_().catch(err => say(err.message));
};
$("#add").onclick = () => { site.links.push({label:"NEW", sub:"", url:""}); renderLinks(); };
$("#save").onclick = async () => {
  $("#save").disabled = true;
  try { await publish(); } catch (e) { say("Not published: " + e.message); }
  $("#save").disabled = false;
};
$("#out").onclick = () => { sessionStorage.removeItem("n333"); location.reload(); };
try { cfg = JSON.parse(sessionStorage.getItem("n333")); if (cfg) open_().catch(e => say(e.message)); } catch {}

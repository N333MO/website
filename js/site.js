const $ = s => document.querySelector(s);
const safe = u => /^https?:\/\//i.test(u || "") ? u : "";
let site = { links: [], videos: {} }, quads = [], sel = 0;

/* ---------- drifting fog + falling ash ---------- */
const puff = document.createElement("canvas"); puff.width = puff.height = 256;
{ const g = puff.getContext("2d"), r = g.createRadialGradient(128,128,0,128,128,128);
  r.addColorStop(0,"rgba(235,238,238,.55)"); r.addColorStop(1,"rgba(235,238,238,0)");
  g.fillStyle = r; g.fillRect(0,0,256,256); }
const fogs = [...document.querySelectorAll(".fog")].map(c => ({
  c, g: c.getContext("2d"),
  puffs: Array.from({length:22}, () => ({x:Math.random(), y:.35+Math.random()*.75, s:.25+Math.random()*.45, v:.004+Math.random()*.012})),
  ash: Array.from({length:70}, () => ({x:Math.random(), y:Math.random(), s:1+Math.random()*3, v:.015+Math.random()*.035}))
}));
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
let last = 0;
function animate(t) {
  const dt = Math.min((t-last)/1000, .1); last = t;
  for (const f of fogs) {
    const {c,g} = f; if (!c.offsetParent) continue;
    if (c.width !== c.clientWidth || c.height !== c.clientHeight) { c.width = c.clientWidth; c.height = c.clientHeight; }
    g.clearRect(0,0,c.width,c.height);
    for (const p of f.puffs) {
      p.x = (p.x + p.v*dt) % 1.4;
      const s = p.s*c.width;
      g.drawImage(puff, (p.x-.2)*c.width - s/2, p.y*c.height - s/4, s, s/2);
    }
    g.fillStyle = "rgba(45,47,50,.55)";
    for (const a of f.ash) {
      a.y = (a.y + a.v*dt) % 1;
      g.fillRect((a.x + Math.sin(a.y*9 + a.s)*.012)*c.width, a.y*c.height, a.s, a.s*.7);
    }
  }
  drawStatic();
  if (!still) requestAnimationFrame(animate);
}

/* ---------- link screen ---------- */
const spots = [[22,36],[78,34],[78,63],[21,64],[30,18],[70,82],[13,50],[88,49]];
function layoutPlay() {
  const w = innerWidth, h = innerHeight;
  const svg = $(".wires"); svg.innerHTML = "";
  [...$("#links").children].forEach((a, i) => {
    let [x,y] = spots[i % spots.length];
    if (w < 700) { x = i%2 ? 66 : 34; y = 24 + i*(58/Math.max(site.links.length-1,1)); }
    a.style.left = x+"%"; a.style.top = y+"%";
    const l = document.createElementNS("http://www.w3.org/2000/svg","line");
    l.setAttribute("x1", w/2); l.setAttribute("y1", h/2);
    l.setAttribute("x2", w*x/100); l.setAttribute("y2", h*y/100);
    svg.append(l);
  });
  select(sel);
}
function select(i) {
  const items = [...$("#links").children]; if (!items.length) return;
  sel = (i + items.length) % items.length;
  items.forEach((a,n) => a.classList.toggle("on", n === sel));
  [...$(".wires").children].forEach((l,n) => l.classList.toggle("on", n === sel));
  const l = site.links[sel];
  $("#hint").textContent = safe(l.url) ? "open " + l.label.toLowerCase() : "link not set yet";
}
function buildLinks() {
  $("#links").replaceChildren(...site.links.map((l,i) => {
    const a = document.createElement("a"), s = document.createElement("small");
    a.textContent = l.label; s.textContent = l.sub || ""; a.append(s);
    a.href = safe(l.url) || "#play";
    if (safe(l.url)) { a.target = "_blank"; a.rel = "noopener"; }
    a.onmouseenter = a.onfocus = () => select(i);
    return a;
  }));
}

/* ---------- TV wall ---------- */
// CSS matrix3d that maps a w×h box onto any four corners (TL, TR, BR, BL)
function warp(w, h, [[x0,y0],[x1,y1],[x2,y2],[x3,y3]]) {
  const dx1=x1-x2, dx2=x3-x2, dy1=y1-y2, dy2=y3-y2, sx=x0-x1+x2-x3, sy=y0-y1+y2-y3;
  const den = dx1*dy2-dx2*dy1, g=(sx*dy2-dx2*sy)/den, k=(dx1*sy-sx*dy1)/den;
  const a=x1-x0+g*x1, b=x3-x0+k*x3, d=y1-y0+g*y1, e=y3-y0+k*y3;
  return `matrix3d(${a/w},${d/w},0,${g/w},${b/h},${e/h},0,${k/h},0,0,1,0,${x0},${y0},0,1)`;
}
function layoutScreens() {
  const st = $(".stage"), W = st.clientWidth, H = st.clientHeight; if (!W) return;
  document.querySelectorAll(".screen").forEach(el => {
    const q = quads.find(q => q.id === el.dataset.id).quad.map(([x,y]) => [x*W, y*H]);
    el.style.transform = warp(400, 300, q);
  });
}
// Each visitor's own TV settings. Sound starts muted because browsers require a click first.
const tv = {};
let current = null;
const screenOf = id => $(`.screen[data-id="${id}"]`);
const number = id => quads.findIndex(q => q.id === id) + 1;

function apply(id) {
  const t = tv[id], el = screenOf(id), v = el.querySelector("video");
  el.classList.toggle("off", !t.power);
  if (v) {
    v.muted = t.muted; v.volume = t.vol;
    if (t.power && !$("#tapes").hidden) v.play().catch(() => { v.muted = t.muted = true; v.play().catch(()=>{}); });
    else v.pause();
  }
  const set = (role, deg) => $(`.knob[data-id="${id}"][data-role="${role}"]`).style.setProperty("--a", deg+"deg");
  set("vol", -135 + t.vol*270); set("mute", t.muted ? -90 : 0); set("power", t.power ? 45 : -45);
  if (id === current) {
    $("#tvname").textContent = "TV " + number(id) + (v ? "" : screenOf(id).querySelector(".bars") ? " (colour bars)" : " (no signal)");
    $("#power").textContent = t.power ? "Turn off" : "Turn on";
    $("#mute").textContent = t.muted ? "Unmute" : "Mute";
    $("#vol").value = Math.round(t.vol*100);
  }
}
function choose(id) {
  const old = current; current = id;
  if (old) screenOf(old).classList.remove("sel");
  screenOf(id).classList.add("sel"); $(".panel .ctl").hidden = false;
  $("#big").hidden = !site.videos[id];
  apply(id);
}
const togglePower = id => { tv[id].power = !tv[id].power; apply(id); };
const toggleMute = id => { tv[id].muted = !tv[id].muted; apply(id); };
function setVolume(id, x) {
  tv[id].vol = Math.min(1, Math.max(0, x)); tv[id].muted = tv[id].vol === 0; apply(id);
}
// clicking a screen moves the sound to that TV
function listen(id) {
  for (const k in tv) if (k !== id && !tv[k].muted) { tv[k].muted = true; apply(k); }
  tv[id].power = true; tv[id].muted = false; if (!tv[id].vol) tv[id].vol = .7;
  choose(id);
}

function makeKnob(id, k) {
  const el = document.createElement("button"); el.type = "button"; el.className = "knob";
  el.dataset.id = id; el.dataset.role = k.role;
  el.style.left = k.x*100+"%"; el.style.top = k.y*100+"%"; el.style.width = k.r*230+"%";
  const name = {power:"PWR", vol:"VOL", mute:"MUTE"}[k.role];
  el.setAttribute("aria-label", `TV ${number(id)} ${name}`); el.title = name;
  el.innerHTML = `<i></i><b>${name}</b>`;
  if (k.role !== "vol") { el.onclick = () => { (k.role === "power" ? togglePower : toggleMute)(id); choose(id); }; return el; }
  // volume: drag up/down, scroll, or click to step
  let start = null, moved = false;
  el.onpointerdown = e => { start = {y:e.clientY, v:tv[id].vol}; moved = false; el.setPointerCapture(e.pointerId); };
  el.onpointermove = e => { if (!start) return; const d = start.y - e.clientY; if (Math.abs(d) > 3) moved = true; if (moved) { setVolume(id, start.v + d/120); choose(id); } };
  el.onpointerup = el.onpointercancel = () => start = null;
  el.onclick = () => { if (!moved) { setVolume(id, tv[id].vol >= 1 ? 0 : tv[id].vol + .25); choose(id); } };
  el.onwheel = e => { e.preventDefault(); setVolume(id, tv[id].vol - Math.sign(e.deltaY)*.1); choose(id); };
  el.onkeydown = e => { const d = {ArrowUp:.1, ArrowRight:.1, ArrowDown:-.1, ArrowLeft:-.1}[e.key]; if (d) { e.preventDefault(); setVolume(id, tv[id].vol + d); choose(id); } };
  return el;
}
// Classic colour bars for one TV that has no video.
function drawBars(c) {
  const g = c.getContext("2d"), W = c.width, H = c.height;
  const row = (cols, y, h) => cols.forEach((col,i) => { g.fillStyle = col; g.fillRect(i*W/cols.length, y, W/cols.length+1, h); });
  row(["#c0c0c0","#c0c000","#00c0c0","#00c000","#c000c0","#c00000","#0000c0"], 0, H*.67);
  row(["#0000c0","#131313","#c000c0","#131313","#00c0c0","#131313","#c0c0c0"], H*.67, H*.08);
  row(["#00214c","#ffffff","#32006a","#131313"], H*.75, H*.25);
}
function buildScreens() {
  const bars = ["g","f","d","b","a","e"].find(id => !site.videos[id]);
  $(".screens").replaceChildren(...quads.map(({id}) => {
    tv[id] ||= {power:true, muted:true, vol:.7};
    const el = document.createElement("button"); el.type = "button"; el.className = "screen"; el.dataset.id = id;
    el.setAttribute("aria-label", "Listen to TV " + number(id));
    el.onclick = () => listen(id);
    const src = site.videos[id];
    if (src) {
      const v = document.createElement("video");
      v.src = src; v.muted = v.loop = v.playsInline = true; v.preload = "metadata";
      el.append(v);
    } else if (id === bars) {
      const c = document.createElement("canvas"); c.width = 280; c.height = 210; c.className = "bars"; drawBars(c); el.append(c);
    } else {
      const c = document.createElement("canvas"); c.width = 100; c.height = 75; el.append(c);
      const s = document.createElement("span");
      s.textContent = id === "c" ? "Nemo" : "NO SIGNAL";
      if (id === "c") s.className = "card";
      el.append(s);
    }
    return el;
  }));
  let layer = $(".knobs");
  if (!layer) { layer = document.createElement("div"); layer.className = "knobs"; $(".stage").append(layer); }
  layer.replaceChildren(...quads.flatMap(q => q.knobs.map(k => makeKnob(q.id, k))));
  quads.forEach(q => apply(q.id));
  if (current) choose(current);
}
$("#power").onclick = () => togglePower(current);
$("#mute").onclick = () => toggleMute(current);
$("#vol").oninput = e => setVolume(current, e.target.value/100);
$("#muteall").onclick = () => { for (const k in tv) { tv[k].muted = true; apply(k); } };
$("#big").onclick = () => {
  const z = $("#zoom video"), t = tv[current];
  screenOf(current).querySelector("video").pause();
  z.src = site.videos[current]; z.volume = t.vol; z.muted = false;
  $("#zoom").showModal(); z.play().catch(()=>{});
};
function drawStatic() {
  if ($("#tapes").hidden) return;
  document.querySelectorAll(".screen canvas:not(.bars)").forEach(c => {
    const g = c.getContext("2d"), d = g.createImageData(c.width, c.height);
    for (let i = 0; i < d.data.length; i += 4) {
      d.data[i] = d.data[i+1] = d.data[i+2] = Math.random()*95; d.data[i+3] = 255;
    }
    g.putImageData(d, 0, 0);
  });
}
$("#zoom button").onclick = () => $("#zoom").close();
$("#zoom").onclose = () => { $("#zoom video").pause(); route(); };

/* ---------- navigation ---------- */
function route() {
  const id = ["play","tapes"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "title";
  document.querySelectorAll(".view").forEach(v => v.hidden = v.id !== id);
  Object.keys(tv).forEach(apply);
  const clip = $("#play video.backdrop");   // may be absent
  if (id === "play" && !still) clip?.play().catch(()=>{}); else clip?.pause();
  if (id === "play") layoutPlay();
  if (id === "tapes") {
    layoutScreens();
    const sc = $(".scroller"); sc.scrollLeft = (sc.scrollWidth - sc.clientWidth) / 2;
  }
  if (still) animate(performance.now());
}
addEventListener("hashchange", () => { $("#zoom").close(); route(); });
addEventListener("resize", () => { layoutPlay(); layoutScreens(); });
addEventListener("keydown", e => {
  if ($("#zoom").open) return;
  const dir = {ArrowRight:1, ArrowDown:1, ArrowLeft:-1, ArrowUp:-1}[e.key];
  if (e.target.matches("input,.knob")) return;
  if (e.key === "Escape" || e.key === "Backspace") location.hash = "";
  else if (dir && !$("#play").hidden) { e.preventDefault(); select(sel+dir); $("#links").children[sel]?.focus(); }
  else if (dir && !$("#title").hidden) {
    e.preventDefault();
    const m = [...document.querySelectorAll(".menu a")], i = m.indexOf(document.activeElement);
    m[i < 0 ? 0 : (i+dir+m.length)%m.length].focus();
  }
});

const load = u => fetch(u, {cache:"no-store"}).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
Promise.allSettled([load("data/site.json"), load("data/screens.json")]).then(([s,q]) => {
  if (s.value) site = s.value;
  if (q.value) quads = q.value;
  buildLinks(); buildScreens(); route();
  if (!still) requestAnimationFrame(animate);
});

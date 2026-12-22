// Snow that follows the cursor, and menu sounds synthesised in the browser (no audio files).
(() => {
  /* ---------- cursor snow ---------- */
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const c = document.createElement("canvas"), g = c.getContext("2d");
  c.style.cssText = "position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:60";
  document.body.append(c);
  const size = () => { c.width = innerWidth; c.height = innerHeight; };
  addEventListener("resize", size); size();
  let flakes = [], running = false, lx = 0, ly = 0, prev = 0;
  function frame(t) {
    const dt = Math.min((t - prev) / 1000 || .016, .05); prev = t;
    g.clearRect(0, 0, c.width, c.height);
    flakes = flakes.filter(f => (f.life -= dt) > 0);
    for (const f of flakes) {
      f.y += f.vy * dt; f.x += (f.vx + Math.sin(f.life * 5 + f.p) * 14) * dt;
      g.globalAlpha = Math.min(1, f.life * 1.6);
      g.fillStyle = "rgba(20,22,24,.45)"; g.fillRect(Math.round(f.x) + 1, Math.round(f.y) + 1, f.s, f.s);
      g.fillStyle = "#fff"; g.fillRect(Math.round(f.x), Math.round(f.y), f.s, f.s);   // square = pixel snow
    }
    g.globalAlpha = 1;
    running = flakes.length > 0;
    if (running) requestAnimationFrame(frame);
  }
  if (!calm) addEventListener("pointermove", e => {
    if (e.pointerType === "touch" || Math.hypot(e.clientX - lx, e.clientY - ly) < 9 || flakes.length > 140) return;
    lx = e.clientX; ly = e.clientY;
    flakes.push({ x: lx + 6 + Math.random()*16 - 8, y: ly + 16, s: [2,3,3,4][Math.random()*4|0],
      vx: Math.random()*24 - 12, vy: 22 + Math.random()*40, life: .7 + Math.random()*.9, p: Math.random()*6 });
    if (!running) { running = true; prev = performance.now(); requestAnimationFrame(frame); }
  });

  /* ---------- menu sounds ---------- */
  let ctx, on = true;
  try { on = localStorage.getItem("nemo-sfx") !== "off"; } catch {}
  const unlock = () => { try { ctx ||= new AudioContext(); if (ctx.state === "suspended") ctx.resume(); } catch {} };
  addEventListener("pointerdown", unlock, true); addEventListener("keydown", unlock, true);

  function tone(type, from, to, at, len, vol) {
    const o = ctx.createOscillator(), a = ctx.createGain(), t = ctx.currentTime + at;
    o.type = type; o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(to, t + len);
    a.gain.setValueAtTime(vol, t); a.gain.exponentialRampToValueAtTime(.0001, t + len);
    o.connect(a).connect(ctx.destination); o.start(t); o.stop(t + len + .02);
  }
  function swish(at, len, vol, freq) {
    const n = ctx.createBuffer(1, Math.ceil(ctx.sampleRate*len), ctx.sampleRate), d = n.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random()*2 - 1) * (1 - i/d.length)**2;
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), a = ctx.createGain();
    s.buffer = n; f.type = "highpass"; f.frequency.value = freq; a.gain.value = vol;
    s.connect(f).connect(a).connect(ctx.destination); s.start(ctx.currentTime + at);
  }
  const hover  = () => { swish(0,.05,.16,3500); tone("square",1450,2100,0,.045,.05); tone("triangle",720,1080,.012,.06,.09); };
  const chosen = () => { swish(0,.16,.22,1800); tone("square",660,660,0,.07,.07); tone("square",990,990,.055,.07,.07); tone("triangle",1320,2640,.11,.16,.12); };
  const back = () => { swish(0,.11,.18,1200); tone("square",880,620,0,.07,.07); tone("triangle",520,260,.06,.13,.14); };
  const play = f => { if (on && ctx && ctx.state === "running") f(); };

  const ITEMS = ".menu a, #links a, .back";
  let over = null;
  const enter = e => {
    const el = e.target.closest?.(ITEMS) || null;
    if (el && el !== over) play(hover);
    over = el;
  };
  document.addEventListener("pointerover", enter);
  document.addEventListener("focusin", e => { if (e.target.matches(ITEMS + ":focus-visible")) enter(e); });
  document.addEventListener("click", e => { if (e.target.closest(ITEMS)) { unlock(); const sound = e.target.closest(".back") ? back : chosen; setTimeout(() => play(sound)); } });
  addEventListener("keydown", e => {
    if ((e.key === "Escape" || e.key === "Backspace") && location.hash.length > 1 && !e.target.matches("input") && !document.querySelector("dialog[open]")) setTimeout(() => play(back));
  }, true);

  const b = document.createElement("button"); b.type = "button"; b.id = "sfx";
  const label = () => b.textContent = on ? "♪ sound on" : "♪ sound off";
  b.onclick = () => { on = !on; label(); try { localStorage.setItem("nemo-sfx", on ? "on" : "off"); } catch {} unlock(); setTimeout(() => play(hover), 30); };
  label(); document.body.append(b);
})();

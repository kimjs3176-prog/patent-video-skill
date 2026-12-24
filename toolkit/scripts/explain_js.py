"""The moving parts of the explain.py scenes, as JavaScript set into the scene page (kept in Python: only .py files are copied as tools)."""
HEAD = r"""/* The moving parts of explain.py's scenes. Every frame is a pure function of the timeline's time, so a frame looks the same
   whichever render worker draws it. P: numbers and colours laid out in Python; draw(t) paints the scene at t seconds. */
const XS = (() => {
  const $ = (id) => document.getElementById("xs-" + id);
  const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  const s5 = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10); };
  const rnd = (n) => { const v = Math.sin(n * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };
  const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const mix = (a, b, u) => { const p = hex(a), q = hex(b); return "rgb(" + p.map((v, i) => Math.round(v + (q[i] - v) * u)).join(",") + ")"; };
  const f1 = (v) => v.toFixed(1);
  const set = (e, o) => { for (const k in o) e.setAttribute(k, o[k]); };
  const NS = "http://www.w3.org/2000/svg";
  const add = (parent, tag, o) => { const e = document.createElementNS(NS, tag); set(e, o); parent.appendChild(e); return e; };

"""
BLEND = r"""  // ---- blend: each ingredient is poured into the jar and settles, then a whisk works the layers into one mass
  const blend = (P) => {
    const { x, y, w, h, items, tm, ink } = P, bot = y + h, xc = x + w / 2, N = 36, spout = y - 74;
    const drops = [], lays = [];
    for (let i = items.length - 1; i >= 0; i--) lays[i] = add($("layers"), "path", { fill: items[i].c }); // each reaches down to the bottom, the lower ones over it: no gaps while they swirl
    items.forEach((m, i) => { const list = []; for (let k = 0; k < (m.liquid ? 7 : 34); k++) list.push(add($("fall"), "circle", { fill: m.c, stroke: ink, "stroke-opacity": 0.28, "stroke-width": 1.5, r: 0 })); drops.push(list); });
    const swirls = []; for (let k = 0; k < 7; k++) swirls.push(add($("swirl"), "ellipse", { fill: "none", stroke: items[k % items.length].c, "stroke-width": 7 + 5 * rnd(k), "stroke-linecap": "round" }));
    const poured = (m, t) => { const u = Math.min(1, Math.max(0, (t - m.t) / m.p)); return u * u * (3 - 2 * u) * 0.35 + u * 0.65; };
    // the height of layer i over the one below it, across the jar (s: -0.5 … 0.5)
    const thick = (i, s, t) => {
      const m = items[i], u = poured(m, t); if (u <= 0) return 0;
      const live = ss(m.t, m.t + m.p * 0.35, t);
      if (m.liquid) { const a = Math.min(15, 5 + m.h * 0.12) * live * (t > m.t + m.p ? Math.exp(-(t - m.t - m.p) / 0.3) : 1); return Math.max(0, m.h * u + a * Math.sin(Math.abs(s) * 26 - (t - m.t) * 19) * Math.exp(-Math.abs(s) * 2.2)); }
      const a = Math.min(46, 9 + m.h * 0.6) * live * (1 - s5(m.t + m.p * 0.82, m.t + m.p + 0.42, t)); // a heap under the stream, which slumps flat
      return Math.max(0, m.h * u + a * (Math.exp(-s * s / 0.026) - 0.286));
    };
    const top = (n, s, t) => { let v = 0; for (let i = 0; i < n; i++) v += thick(i, s, t); return v; };
    const draw = (t) => {
      const M = s5(tm + 0.1, tm + 0.9, t) * (1 - s5(tm + 1.7, tm + 2.5, t)), done = s5(tm + 0.55, tm + 1.85, t), spin = (t - tm) * 9;
      const all = [], base = new Array(N + 1).fill(0);
      for (let k = 0; k <= N; k++) { const s = k / N - 0.5; all.push(top(items.length, s, t) + M * 46 * (4 * s * s - 0.36 + 0.12 * Math.sin(s * 12 + spin))); }
      items.forEach((m, i) => {
        if (t <= m.t) { lays[i].setAttribute("d", ""); return; }
        let d = "";
        for (let k = 0; k <= N; k++) {
          const s = k / N - 0.5;
          base[k] += thick(i, s, t);
          const wob = M * 78 * Math.sin(s * 8 + i * 1.5 + spin * 0.8) * Math.sin(Math.PI * Math.min(1, base[k] / P.fill)), v = i === items.length - 1 ? all[k] : Math.min(base[k] + wob, M > 0 ? all[k] - 4 : 1e9);
          d += (k ? "L" : "M") + f1(x + w * k / N) + " " + f1(bot - v);
        }
        lays[i].setAttribute("d", d + "V" + bot + "H" + x + "z");
        lays[i].setAttribute("fill", mix(m.c, P.dough, done));
      });
      swirls.forEach((e, k) => {
        const rx = w * (0.2 + 0.035 * k), cyy = bot - P.fill * (0.16 + 0.105 * k), len = rx * 1.15;
        set(e, { cx: xc, cy: f1(cyy), rx: f1(rx), ry: f1(rx * 0.17), "stroke-dasharray": f1(len) + " " + f1(rx * 0.98), "stroke-dashoffset": f1(-spin * rx * (0.42 + 0.05 * k)), opacity: f1(M * (1 - done * 0.72) * 10) / 10 });
      });
      // what is in the air
      items.forEach((m, i) => {
        const t0 = m.t - 0.2, end = m.t + m.p - 0.1, land = bot - top(i + 1, 0, t);
        if (m.liquid) {
          const fall = (a) => spout + (land - spout) * Math.min(1, Math.max(0, (t - a) / 0.22)) ** 2, a = fall(t0), b = fall(end);
          if (i === P.streamAt(t)) $("stream").setAttribute("d", t > t0 && b < land - 1 ? "M" + (xc - 11) + " " + f1(b) + "Q" + f1(xc - 5 + 2 * Math.sin(t * 40)) + " " + f1((a + b) / 2) + " " + (xc - 7) + " " + f1(a) + "h14Q" + f1(xc + 5 + 2 * Math.sin(t * 40 + 1)) + " " + f1((a + b) / 2) + " " + (xc + 11) + " " + f1(b) + "z" : "");
          drops[i].forEach((e, k) => { const u = (t - m.t - (k / 7) * m.p) / 0.42, dir = k % 2 ? 1 : -1; // splash
            set(e, u > 0 && u < 1 ? { cx: f1(xc + dir * (16 + 90 * rnd(i * 9 + k)) * u), cy: f1(land - 150 * (0.5 + 0.5 * rnd(i + k * 3)) * u * (1 - u) * 2), r: f1(5.5 * (1 - u * 0.5)) } : { r: 0 }); });
        } else drops[i].forEach((e, k) => { const u = (t - t0 - (end - t0) * (k / 34)) / (0.2 + 0.05 * rnd(k)), s = (rnd(i * 50 + k) - 0.5) * 0.2;
          set(e, u > 0 && u < 1 ? { cx: f1(xc + s * w * (0.3 + 0.7 * u)), cy: f1(spout + (bot - top(i + 1, s, t) - spout) * u * u), r: f1(3 + 4.5 * rnd(k * 7 + i)) } : { r: 0 }); });
      });
      // the bowl that pours
      const i = P.bowlAt(t), m = items[i], tilt = ss(m.t - 0.3, m.t - 0.08, t) * (1 - ss(m.t + m.p - 0.1, m.t + m.p + 0.08, t)), gone = ss(tm - 0.35, tm - 0.05, t);
      set($("bowl"), { transform: "translate(" + f1(xc + 6 + 60 * (1 - ss(0.2, 0.7, t)) + 120 * gone) + " " + f1(spout - 6 - 60 * gone) + ") rotate(" + f1(-58 * tilt) + ")", opacity: f1((ss(0.2, 0.6, t) * (1 - gone)) * 10) / 10 });
      const left = 1 - poured(m, t); set($("load"), { fill: m.c, y: f1(6 + 78 * (1 - left)), height: f1(80 * left) });
      // the whisk
      const W = ss(tm - 0.1, tm + 0.35, t) * (1 - ss(tm + 1.75, tm + 2.2, t));
      set($("whisk"), { transform: "translate(" + f1(xc + 78 * Math.sin(spin * 0.62)) + " " + f1(y - 250 + 270 * W) + ") rotate(" + f1(7 * Math.cos(spin * 0.62)) + ")", opacity: f1(Math.min(1, W * 4) * 10) / 10 });
      $("whisk").querySelectorAll("ellipse").forEach((e, k) => e.setAttribute("rx", f1(Math.abs(58 * Math.cos(spin * 1.4 + k * 1.05)) + 1)));
    };
    const turn = (lag) => (t) => { let k = 0; items.forEach((m, i) => { if (t >= m.t - lag) k = i; }); return k; };
    P.streamAt = turn(0.21); P.bowlAt = turn(0.34);
    return draw;
  };
"""
SPIRAL = r"""  // ---- spiral: one lap a day (or hour, half day, week). One speed curve over all the hours, so the hand never stops between steps
  const spiral = (P) => {
    const { cx, cy, r0, pitch, lap, W, total, stages, D, t0 } = P;
    const R = (h) => r0 + h / lap * pitch, pt = (h) => { const a = h / lap * 2 * Math.PI - Math.PI / 2, r = R(h); return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; };
    const cap = (h) => W / 2 / R(h) * lap / 2 / Math.PI; // the round end drawn past a time, taken off so its front edge stands at that time
    const arc = (a, b) => { let d = ""; const n = Math.max(2, Math.ceil((b - a) / lap * 150)); for (let i = 0; i <= n; i++) { const p = pt(a + (b - a) * i / n); d += (i ? "L" : "M") + p[0].toFixed(2) + " " + p[1].toFixed(2); } return d; };
    const v = (u) => s5(-0.02, 0.24, u) * (1 - s5(0.42, 1.02, u)) + 0.004, N = 1500, I = [0];
    for (let i = 1; i <= N; i++) I[i] = I[i - 1] + v((i - 0.5) / N);
    const ease = (u) => { const k = Math.min(1, Math.max(0, u)) * N, i = Math.min(N - 1, Math.floor(k)); return (I[i] + (I[i + 1] - I[i]) * (k - i)) / I[N]; };
    $("track").setAttribute("d", arc(cap(0), total - cap(total)));
    const c0 = pt(cap(0)); set($("tail"), { cx: c0[0], cy: c0[1] });
    const draw = (t) => {
      const h = ease((t - t0) / D) * total, H = Math.max(cap(0), h - cap(h)), p = pt(H);
      stages.forEach((s, i) => $("arc" + i).setAttribute("d", H > s.a + 1e-4 && s.b > cap(0) ? arc(Math.max(cap(0), s.a), Math.min(H, s.b)) : ""));
      // the round end lies under the arcs, so only its front half shows: it has the colour of the time its edge stands at, or a last step shorter than it was never seen
      const on = stages.filter((s) => s.b - s.a > total / 160 && s.a <= h).pop() || stages[0];
      for (const id of ["head", "hand"]) set($(id), { cx: p[0].toFixed(2), cy: p[1].toFixed(2) });
      $("head").setAttribute("fill", on.c); $("hand").setAttribute("opacity", 1 - ss(t0 + D - 0.2, t0 + D + 0.4, t));
      $("lap").textContent = Math.min(Math.floor(h / lap + 1e-6), Math.ceil(total / lap - 1e-6) - 1) + 1 + P.unit;
      const z = 1 + 0.14 * (1 - ss(t0, t0 + D, t)); set($("turn"), { transform: "translate(" + cx + " " + cy + ") scale(" + z.toFixed(4) + ") translate(" + -cx + " " + -cy + ")" });
    };
    draw.at = (h) => { let u = 0; while (u < 1 && ease(u) * total < h) u += 0.001; return t0 + u * D; };
    return draw;
  };
"""
GRAINS = r"""  // ---- grains: a hundred granules in one kernel. Heat goes in from the skin; each granule swells, wobbles and loses its hard core
  const grains = (P) => {
    const G = [], { pts, stages } = P;
    pts.forEach((p) => { const g = add($("cells"), "g", {}); G.push({ p, g, body: add(g, "ellipse", { rx: 18, ry: 18, "stroke-width": 3 }), core: add(g, "path", { d: "M-6 0H6M0 -5V5", stroke: P.raw[1], "stroke-width": 3, "stroke-linecap": "round" }), shine: add(g, "ellipse", { cx: -7, cy: -8, rx: 5, ry: 3.4, fill: "#ffffff", transform: "rotate(-35)" }) }); });
    const steam = []; for (let k = 0; k < 9; k++) steam.push(add($("steam"), "path", { fill: "none", stroke: P.vapour, "stroke-width": 9, "stroke-linecap": "round" }));
    // when granule k (the skin first) is cooked for certain, and when it joins the upper end of the range
    const full = pts.map(() => 1e9), some = pts.map(() => 1e9);
    stages.forEach((s) => { const was = full.map((v, k) => [v, some[k]]);
      pts.forEach((_, k) => { const at = s.t + 0.15 + s.p * 0.55 * (k / Math.max(1, s.lo)); if (k < s.lo && was[k][0] > 1e8) full[k] = at; else if (k >= s.lo && k < s.hi && was[k][0] > 1e8 && was[k][1] > 1e8) some[k] = s.t + 0.15 + s.p * (0.55 + 0.45 * ((k - s.lo) / Math.max(1, s.hi - s.lo))); }); });
    const draw = (t) => {
      let heat = 0; stages.forEach((s) => { if (!s.hot) return; heat = Math.max(heat, ss(s.t - 0.2, s.t + 0.4, t) * (1 - ss(s.t + s.p, s.t + s.p + 0.7, t))); });
      G.forEach((o, k) => {
        const a = ss(some[k], some[k] + 0.5, t), b = ss(full[k], full[k] + 0.5, t), u = Math.max(a * 0.62, b), pop = (x) => { const d = t - x; return d > 0 && d < 1.4 ? Math.sin(d * 15) * Math.exp(-d * 4.2) : 0; };
        const j = pop(full[k]) + 0.7 * pop(some[k]), r = 17.5 + 7 * u, tr = heat * 0.7, q = k * 2.4;
        set(o.g, { transform: "translate(" + (o.p[0] + tr * Math.sin(t * 31 + q)).toFixed(2) + " " + (o.p[1] + tr * Math.cos(t * 27 + q * 1.3)).toFixed(2) + ")" });
        const pale = mix(P.raw[0], P.pale[0], a), edge = mix(P.raw[1], P.pale[1], a);
        set(o.body, { rx: (r * (1 + 0.16 * j)).toFixed(2), ry: (r * (1 - 0.13 * j)).toFixed(2), fill: b > 0 ? mix(P.pale[0], P.full[0], b) : pale, stroke: b > 0 ? mix(P.pale[1], P.full[1], b) : edge });
        o.core.setAttribute("opacity", (0.75 * (1 - ss(0, 0.8, u))).toFixed(2)); o.shine.setAttribute("opacity", (0.75 * u).toFixed(2));
      });
      $("kernel").setAttribute("stroke-opacity", (0.25 + 0.75 * heat).toFixed(2));
      $("glow").setAttribute("opacity", (0.75 * heat * (0.86 + 0.14 * Math.sin(t * 7))).toFixed(3));
      $("swell").setAttribute("transform", "scale(" + (0.965 + 0.035 * ss(stages[0].t, stages[stages.length - 1].t + stages[stages.length - 1].p, t)).toFixed(4) + ")");
      steam.forEach((e, k) => { const u = ((t * 0.52 + rnd(k + 3)) % 1), x0 = -330 + 82 * k + 24 * rnd(k), y0 = -265 + 55 * Math.abs(k - 4) / 4 - 105 * u; let d = "M" + f1(x0) + " " + f1(y0);
        for (let i = 1; i <= 8; i++) d += "L" + f1(x0 + 11 * Math.sin(i * 0.9 + t * 4 + k)) + " " + f1(y0 - i * 9);
        set(e, { d, opacity: (heat * 0.75 * Math.sin(Math.PI * u)).toFixed(3) }); });
      stages.forEach((s, i) => { const lo = (s.a * ss(s.t + 0.15, s.t + 0.15 + s.p * 0.55, t)).toFixed(s.f), hi = (s.a + (s.b - s.a) * ss(s.t + s.p * 0.55, s.t + s.p + 0.1, t)).toFixed(s.f);
        $("v" + i).textContent = s.b > s.a && t >= s.t + s.p * 0.55 ? s.a + "~" + hi : lo; });
    };
    return draw;
  };
"""


def js(kind):
    """The code one scene type needs."""
    part, name = {"blend": (BLEND, "blend"), "spiral": (SPIRAL, "spiral"), "grain": (GRAINS, "grains")}[kind]
    return HEAD + part + f"  return {{ $, {name} }};\n}})();\n"

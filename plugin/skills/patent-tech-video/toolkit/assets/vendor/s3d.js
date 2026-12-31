/* The 3D stages of templates L (exploded view), M (cutaway) and N (diorama), drawn with three.js inside a scene's page.
   Everything is a function of the scene's timeline time: no Math.random, no clock, and one draw per timeline update, so
   every render of a film is the same. A page that cannot get a WebGL context keeps its text and loses only the model.
   Sources of the data these functions read: toolkit/3d-src (Blender: props.js, C++: flow.js). */
window.S3D = (() => {
  const T3 = THREE, PI = Math.PI;
  const lin = (v) => Math.pow(v / 255, 2.2);
  const clamp = (v) => Math.min(1, Math.max(0, v));
  const smooth = (v) => { v = clamp(v); return v * v * (3 - 2 * v); };
  const mix = (a, b, t) => a + (b - a) * t;
  function rnd(i, k) {
    let x = (Math.imul(i, 2654435761) + Math.imul(k, 40503) + 17) >>> 0;
    x ^= x >>> 16; x = Math.imul(x, 0x7feb352d) >>> 0; x ^= x >>> 15; x = Math.imul(x, 0x846ca68b) >>> 0; x ^= x >>> 16;
    return (x >>> 0) / 4294967295;
  }
  function b64i16(s) {
    const b = atob(s), u = new Uint8Array(b.length);
    for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
    return new Int16Array(u.buffer);
  }
  function disc() {   // a round point sprite with a soft rim, drawn once
    const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d");
    const g = x.createRadialGradient(32, 32, 4, 32, 32, 30); g.addColorStop(0, "#fff"); g.addColorStop(0.7, "#fff"); g.addColorStop(1, "rgba(255,255,255,0)");
    x.fillStyle = g; x.beginPath(); x.arc(32, 32, 31, 0, 6.2832); x.fill();
    const t = new T3.CanvasTexture(c); t.colorSpace = T3.SRGBColorSpace; return t;
  }

  /* ---------------------------------------------------------------- the stage every scene shares */
  function stage(cid, o) {
    const cv = document.getElementById(cid + "-gl");
    const R = new T3.WebGLRenderer({ canvas: cv, antialias: true, alpha: true, preserveDrawingBuffer: true });
    R.setPixelRatio(1); R.setSize(1920, 1080, false);
    R.shadowMap.enabled = true; R.shadowMap.type = T3.PCFShadowMap;
    R.toneMapping = T3.ACESFilmicToneMapping; R.toneMappingExposure = o.exposure || (o.dark ? 1.3 : 1.0);
    const sc = new T3.Scene(), cam = new T3.PerspectiveCamera(o.fov || 25, 16 / 9, 0.1, 300);
    cam.setViewOffset(1920, 1080, -(o.shift || 0), -(o.rise || 0), 1920, 1080);   // the model stands right of the text
    sc.add(new T3.HemisphereLight(o.dark ? 0xdfe8ff : 0xffffff, o.dark ? 0x1a1f2b : 0xc8d4e2, o.dark ? 1.15 : 1.45));
    const d = new T3.DirectionalLight(0xffffff, o.dark ? 3.0 : 2.3), s = o.span || 10;
    d.position.set(...(o.sun || [7, 13, 9])); d.castShadow = true; d.shadow.mapSize.set(2048, 2048); d.shadow.radius = 4; d.shadow.bias = -0.0004; d.shadow.normalBias = 0.03;
    Object.assign(d.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: 0.5, far: 80 }); sc.add(d);
    if (o.dark) { const rim = new T3.DirectionalLight(new T3.Color(o.accent), 1.5); rim.position.set(-9, 5, -7); sc.add(rim); }
    const fl = new T3.Mesh(new T3.PlaneGeometry(200, 200), new T3.ShadowMaterial({ opacity: o.dark ? 0.42 : 0.17 }));
    fl.rotation.x = -PI / 2; fl.position.y = o.floor || 0; fl.receiveShadow = true; sc.add(fl);
    if (o.dark && o.grid !== false) { const g = new T3.GridHelper(80, 80, 0x3a4663, 0x262e44); g.position.y = (o.floor || 0) + 0.004; g.material.transparent = true; g.material.opacity = 0.55; sc.add(g); }
    const root = new T3.Group(); sc.add(root);
    return { R, sc, cam, root, cid, ov: document.getElementById(cid + "-ov") };
  }
  /* how far a camera of vertical field `fov` stands so that a model hx wide and hy high (half sizes) fills the part of the
     frame the text leaves it: fw, fh are that part's half width and half height as fractions of the frame's */
  const dist = (hx, hy, fov, fw, fh) => { const t = Math.tan(fov * PI / 360); return Math.max(hx / (t * 16 / 9 * fw), hy / (t * fh)); };

  /* ---------------------------------------------------------------- labels pinned to points of the model */
  const V = new T3.Vector3();
  function labels(S, defs) {
    const NS = "http://www.w3.org/2000/svg";
    return defs.map((d, i) => {
      const line = document.createElementNS(NS, "line"), dot = document.createElementNS(NS, "circle");
      line.setAttribute("class", "ld"); dot.setAttribute("class", "dt"); dot.setAttribute("r", "7");
      S.ov.appendChild(line); S.ov.appendChild(dot);
      const el = document.getElementById(`${S.cid}-lb${i}`);
      return Object.assign({ el, line, dot, w: el.offsetWidth, h: el.offsetHeight, v: new T3.Vector3() }, d);
    });
  }
  /* where a label stands: dx, dy from its point's place on the screen, kept inside box = [left, top, right, bottom] */
  function place(lb, cam, box, dy) {
    V.copy(lb.v).project(cam);
    const x = (V.x + 1) * 960, y = (1 - V.y) * 540;
    const lx = lb.mid ? x - lb.w / 2 : lb.dx < 0 ? x + lb.dx - lb.w : x + lb.dx, ly = y + dy - lb.h / 2;
    return [x, y, Math.min(box[2] - lb.w, Math.max(box[0], lx)), Math.min(box[3] - lb.h, Math.max(box[1], ly))];
  }
  function pin(lbs, cam, box) {
    lbs.forEach((lb) => {
      const [x, y, lx, ly] = place(lb, cam, box, lb.dy);
      lb.el.style.transform = `translate(${lx.toFixed(1)}px,${ly.toFixed(1)}px)`;
      const ex = Math.min(lx + lb.w - 26, Math.max(lx + 26, x)), ey = ly + (y < ly ? 0 : lb.h);
      for (const [k, v] of [["x1", x], ["y1", y], ["x2", ex], ["y2", ey]]) lb.line.setAttribute(k, v.toFixed(1));
      lb.dot.setAttribute("cx", x.toFixed(1)); lb.dot.setAttribute("cy", y.toFixed(1));
    });
  }
  /* labels that would cover one another move apart once: further out on their own side, and to the other side where the
     box's edge stops them. poses are functions that each put the camera somewhere on its way; a label's place must be
     free in all of them. The distance is kept for the whole scene, so no label jumps while the camera moves */
  function settle(lbs, cam, box, poses) {
    const done = poses.map(() => []);
    const hit = (q, lb, ds) => ds.some((d) => q[2] < d[0] + d[2] + 14 && d[0] < q[2] + lb.w + 14 && q[3] < d[1] + d[3] + 10 && d[1] < q[3] + lb.h + 10);
    lbs.forEach((lb) => {
      const step = (lb.dy < 0 ? -1 : 1) * (lb.h + 12), tries = [0, 1, 2, 3, -1, -2, 4, -3].map((k) => lb.dy + k * step);
      const at = (dy) => poses.map((pose) => { pose(); return place(lb, cam, box, dy); });
      lb.dy = tries.find((dy) => !at(dy).some((q, i) => hit(q, lb, done[i]))) ?? lb.dy;
      at(lb.dy).forEach((q, i) => done[i].push([q[2], q[3], lb.w, lb.h]));
    });
  }
  const show = (tl, lb, t) => tl.fromTo([lb.el, lb.line, lb.dot], { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, t);

  /* ---------------------------------------------------------------- the kit of parts (template L) */
  function mats(accent) {
    const M = (c, r, m, o) => new T3.MeshStandardMaterial(Object.assign({ color: c, roughness: r === undefined ? 0.55 : r, metalness: m === undefined ? 0.2 : m }, o || {}));
    const a = new T3.Color(accent), a2 = a.clone().lerp(new T3.Color(0xffffff), 0.45);
    return { steel: M(0x5b6882), light: M(0xaab6ca, 0.45, 0.3), pale: M(0xe8edf4, 0.5, 0.12), dark: M(0x23272f, 0.8, 0.05), acc: M(a, 0.45, 0.15), acc2: M(a2, 0.5, 0.1),
             tan: M(0xd0a56c, 0.95, 0), green: M(0x3aa868, 0.8, 0), soil: M(0x8a6748, 0.95, 0), glass: M(0xd8ecf5, 0.15, 0, { transparent: true, opacity: 0.42, depthWrite: false }),
             hot: new T3.MeshBasicMaterial({ color: 0xff8a3c }), cold: new T3.MeshBasicMaterial({ color: 0x6fc3ff }), lit: new T3.MeshBasicMaterial({ color: a2 }) };
  }
  const bx = (g, w, h, d, m, x, y, z, rz) => { const o = new T3.Mesh(new T3.BoxGeometry(w, h, d), m); o.position.set(x, y, z || 0); if (rz) o.rotation.z = rz; g.add(o); return o; };
  const cy = (g, rt, rb, h, m, x, y, z, ax, seg) => { const o = new T3.Mesh(new T3.CylinderGeometry(rt, rb, h, seg || 24), m); if (ax === "x") o.rotation.z = PI / 2; if (ax === "z") o.rotation.x = PI / 2; o.position.set(x, y, z || 0); g.add(o); return o; };
  const ball = (g, r, m, x, y, z, sx, sy, sz) => { const o = new T3.Mesh(new T3.SphereGeometry(r, 20, 14), m); o.position.set(x, y, z || 0); o.scale.set(sx || 1, sy || 1, sz || 1); g.add(o); return o; };
  const legs = (g, m, w, d, h) => { for (const x of [-w, w]) for (const z of [-d, d]) bx(g, 0.07, h, 0.07, m, x, h / 2, z); };
  /* each part stands on y = 0 inside a box about 1.1 wide, 1.2 high and 1.0 deep. `turn`: what turns while the film runs */
  const KIT = {
    box(g, M, i) {
      const h = [0.92, 1.1, 0.78][i % 3];
      bx(g, 0.96, 0.08, 0.86, M.steel, 0, 0.04); bx(g, 0.9, h, 0.8, M.pale, 0, 0.08 + h / 2); bx(g, 0.92, 0.07, 0.82, M.acc, 0, 0.08 + h - 0.12);
      bx(g, 0.5, h * 0.5, 0.02, M.light, -0.12, 0.1 + h * 0.36, 0.41); bx(g, 0.16, 0.16, 0.02, M.dark, 0.3, 0.08 + h * 0.5, 0.41);
      if (i % 3 === 1) cy(g, 0.09, 0.09, 0.3, M.steel, 0.25, 0.08 + h + 0.15, -0.2); if (i % 3 === 2) bx(g, 0.3, 0.3, 0.3, M.light, 0.18, 0.08 + h + 0.15, 0);
    },
    tank(g, M) {
      legs(g, M.steel, 0.28, 0.28, 0.22); cy(g, 0.42, 0.42, 0.72, M.pale, 0, 0.58); ball(g, 0.42, M.pale, 0, 0.94, 0, 1, 0.42, 1); ball(g, 0.42, M.pale, 0, 0.22, 0, 1, 0.3, 1);
      cy(g, 0.435, 0.435, 0.07, M.acc, 0, 0.62); cy(g, 0.06, 0.06, 0.22, M.steel, 0, 1.2); bx(g, 0.16, 0.1, 0.02, M.dark, 0, 0.42, 0.425);
    },
    hopper(g, M) {
      legs(g, M.steel, 0.36, 0.3, 0.5); bx(g, 0.86, 0.06, 0.74, M.steel, 0, 0.5); cy(g, 0.5, 0.13, 0.5, M.pale, 0, 0.82, 0, "", 4).rotation.y = PI / 4;
      cy(g, 0.52, 0.52, 0.06, M.acc, 0, 1.09, 0, "", 4).rotation.y = PI / 4; bx(g, 0.24, 0.3, 0.24, M.light, 0, 0.36);
    },
    conveyor(g, M) {
      legs(g, M.steel, 0.44, 0.24, 0.5); bx(g, 1.08, 0.09, 0.6, M.light, 0, 0.56);
      for (let k = 0; k < 7; k++) bx(g, 0.06, 0.05, 0.56, M.pale, -0.45 + k * 0.15, 0.62);
      for (const z of [-0.32, 0.32]) bx(g, 1.1, 0.16, 0.04, M.acc, 0, 0.6, z); for (const x of [-0.54, 0.54]) cy(g, 0.09, 0.09, 0.62, M.steel, x, 0.56, 0, "z", 14);
    },
    wheel(g, M) { for (const z of [-0.36, 0.36]) { cy(g, 0.42, 0.42, 0.22, M.dark, 0, 0.42, z, "z", 28); cy(g, 0.18, 0.18, 0.24, M.pale, 0, 0.42, z, "z", 16); } cy(g, 0.06, 0.06, 0.9, M.steel, 0, 0.42, 0, "z", 10); },
    blade(g, M) { bx(g, 0.95, 0.07, 0.9, M.acc, 0, 0.36, 0, -0.36); for (const z of [-0.47, 0.47]) cy(g, 0.3, 0.3, 0.04, M.acc2, 0.06, 0.44, z, "z"); bx(g, 0.1, 0.5, 0.8, M.steel, -0.38, 0.6); },
    motor(g, M) {
      bx(g, 0.8, 0.1, 0.56, M.steel, 0, 0.05); cy(g, 0.3, 0.3, 0.62, M.light, -0.04, 0.44, 0, "x"); for (let k = 0; k < 5; k++) cy(g, 0.33, 0.33, 0.03, M.steel, -0.26 + k * 0.11, 0.44, 0, "x");
      cy(g, 0.31, 0.31, 0.08, M.acc, 0.31, 0.44, 0, "x"); g.userData.turn = cy(g, 0.07, 0.07, 0.3, M.pale, 0.5, 0.44, 0, "x", 6); g.userData.axis = "x"; bx(g, 0.22, 0.14, 0.22, M.dark, -0.04, 0.8);
    },
    pipe(g, M) {
      cy(g, 0.12, 0.12, 0.9, M.light, -0.3, 0.45); cy(g, 0.12, 0.12, 0.7, M.light, 0.05, 0.9, 0, "x"); ball(g, 0.14, M.steel, -0.3, 0.9); cy(g, 0.15, 0.15, 0.06, M.steel, 0.4, 0.9, 0, "x");
      cy(g, 0.15, 0.15, 0.06, M.steel, -0.3, 0.03); cy(g, 0.04, 0.04, 0.24, M.steel, 0, 1.02); g.userData.turn = cy(g, 0.16, 0.16, 0.04, M.acc, 0, 1.15, 0, "", 8); g.userData.axis = "y";
    },
    fan(g, M) {
      bx(g, 0.5, 0.08, 0.4, M.steel, 0, 0.04); bx(g, 0.08, 0.5, 0.08, M.steel, 0, 0.3, -0.1); const r = new T3.Mesh(new T3.TorusGeometry(0.44, 0.04, 8, 32), M.light); r.position.set(0, 0.7, 0); g.add(r);
      const h = new T3.Group(); h.position.set(0, 0.7, 0); g.add(h); for (let k = 0; k < 4; k++) { const b = bx(h, 0.36, 0.14, 0.02, M.acc, 0.2 * Math.cos(k * PI / 2), 0.2 * Math.sin(k * PI / 2), 0, k * PI / 2); b.rotation.x = 0.4; }
      cy(h, 0.07, 0.07, 0.1, M.pale, 0, 0, 0, "z"); g.userData.turn = h; g.userData.axis = "z";
    },
    tray(g, M) {
      legs(g, M.steel, 0.4, 0.3, 0.4); bx(g, 1.0, 0.06, 0.78, M.light, 0, 0.43); for (const z of [-0.38, 0.38]) bx(g, 1.0, 0.14, 0.04, M.pale, 0, 0.5, z); for (const x of [-0.49, 0.49]) bx(g, 0.04, 0.14, 0.78, M.pale, x, 0.5);
      for (let k = 0; k < 8; k++) ball(g, 0.1, M.acc2, -0.33 + (k % 4) * 0.22, 0.55, k < 4 ? -0.17 : 0.17);
    },
    drum(g, M) {
      for (const x of [-0.36, 0.36]) { bx(g, 0.1, 0.42, 0.7, M.steel, x, 0.21); } const d = new T3.Group(); d.position.set(0, 0.62, 0); g.add(d);
      cy(d, 0.4, 0.4, 0.9, M.pale, 0, 0, 0, "x", 28); for (const x of [-0.3, 0.3]) cy(d, 0.415, 0.415, 0.07, M.acc, x, 0, 0, "x", 28); for (let k = 0; k < 6; k++) bx(d, 0.86, 0.03, 0.05, M.light, 0, 0.4 * Math.cos(k * PI / 3), 0.4 * Math.sin(k * PI / 3));
      g.userData.turn = d; g.userData.axis = "x";
    },
    press(g, M) {
      bx(g, 0.9, 0.14, 0.7, M.steel, 0, 0.07); for (const x of [-0.36, 0.36]) cy(g, 0.05, 0.05, 1.0, M.light, x, 0.6); bx(g, 0.9, 0.14, 0.5, M.steel, 0, 1.12); cy(g, 0.09, 0.09, 0.4, M.pale, 0, 0.88);
      bx(g, 0.66, 0.08, 0.5, M.acc, 0, 0.64); bx(g, 0.6, 0.12, 0.46, M.tan, 0, 0.2);
    },
    oven(g, M) {
      bx(g, 0.96, 0.08, 0.86, M.steel, 0, 0.04); bx(g, 0.9, 0.9, 0.8, M.pale, 0, 0.53); bx(g, 0.56, 0.4, 0.02, M.dark, -0.08, 0.58, 0.405); bx(g, 0.5, 0.05, 0.02, M.hot, -0.08, 0.44, 0.415); bx(g, 0.5, 0.05, 0.02, M.hot, -0.08, 0.56, 0.415);
      bx(g, 0.1, 0.4, 0.02, M.acc, 0.32, 0.58, 0.405); cy(g, 0.08, 0.08, 0.3, M.steel, 0.26, 1.13, -0.2);
    },
    chiller(g, M) {
      bx(g, 0.96, 0.08, 0.86, M.steel, 0, 0.04); bx(g, 0.9, 1.0, 0.8, M.pale, 0, 0.58); bx(g, 0.02, 0.86, 0.74, M.light, 0, 0.58, 0.39).rotation.y = PI / 2;
      for (let k = 0; k < 3; k++) bx(g, 0.6, 0.04, 0.02, M.cold, 0, 0.36 + k * 0.2, 0.405); bx(g, 0.06, 0.3, 0.03, M.acc, 0.36, 0.6, 0.41);
    },
    mixer(g, M) {
      legs(g, M.steel, 0.28, 0.28, 0.2); cy(g, 0.44, 0.36, 0.7, M.pale, 0, 0.55, 0, "", 28); cy(g, 0.455, 0.455, 0.06, M.acc, 0, 0.9); bx(g, 0.12, 0.12, 1.0, M.steel, 0, 1.2, 0);
      bx(g, 0.2, 0.2, 0.2, M.dark, 0, 1.2, 0); const s = new T3.Group(); s.position.set(0, 0.6, 0); g.add(s); cy(s, 0.03, 0.03, 1.1, M.steel, 0, 0.25); bx(s, 0.5, 0.1, 0.03, M.light, 0, -0.1); bx(s, 0.03, 0.1, 0.5, M.light, 0, 0.1);
      g.userData.turn = s; g.userData.axis = "y";
    },
    nozzle(g, M) {
      cy(g, 0.05, 0.05, 1.0, M.steel, -0.4, 0.5); cy(g, 0.05, 0.05, 1.0, M.light, 0, 0.98, 0, "x"); bx(g, 0.3, 0.3, 0.3, M.pale, -0.4, 0.15);
      for (let k = 0; k < 3; k++) { cy(g, 0.03, 0.06, 0.12, M.acc, -0.15 + k * 0.28, 0.9); cy(g, 0.02, 0.2, 0.62, M.glass, -0.15 + k * 0.28, 0.52, 0, "", 14); }
    },
    sensor(g, M) {
      cy(g, 0.2, 0.24, 0.06, M.steel, 0, 0.03); cy(g, 0.04, 0.04, 0.9, M.light, 0, 0.5); bx(g, 0.4, 0.24, 0.26, M.pale, 0.06, 1.0, 0, -0.3); cy(g, 0.09, 0.09, 0.1, M.dark, 0.27, 0.93, 0, "x").rotation.z = PI / 2 - 0.3;
      bx(g, 0.06, 0.06, 0.06, M.lit, -0.08, 1.14, 0); cy(g, 0.02, 0.36, 0.74, M.glass, 0.52, 0.56, 0, "", 14).rotation.z = 0.5;
    },
    jar(g, M) { bx(g, 0.9, 0.06, 0.6, M.steel, 0, 0.03); for (let k = 0; k < 3; k++) { const x = -0.3 + k * 0.3, h = [0.5, 0.66, 0.44][k]; cy(g, 0.12, 0.12, h, M.acc2, x, 0.06 + h / 2); cy(g, 0.125, 0.125, 0.3 * h, M.glass, x, 0.06 + h * 0.95); cy(g, 0.07, 0.07, 0.1, M.dark, x, 0.06 + h * 1.15); } },
    plant(g, M, i) {
      cy(g, 0.3, 0.22, 0.34, M.tan, 0, 0.17); cy(g, 0.28, 0.28, 0.03, M.soil, 0, 0.34); cy(g, 0.03, 0.04, 0.5, M.green, 0, 0.6, 0, "", 6);
      for (let k = 0; k < 7; k++) { const a = k * 0.9 + rnd(k, i) * 0.6, t = 0.5 + 0.5 * rnd(k, i + 1), l = ball(g, 0.3, M.green, Math.cos(a) * 0.26 * t, 0.5 + 0.5 * t, Math.sin(a) * 0.26 * t, 1, 0.22, 0.5); l.rotation.set(0, -a, 0.5 + 0.5 * t); }
    },
    pile(g, M) { cy(g, 0.02, 0.5, 0.5, M.tan, 0, 0.25, 0, "", 14); for (let k = 0; k < 9; k++) ball(g, 0.07, M.acc2, 0.42 * Math.cos(k * 0.7) * (0.5 + 0.5 * rnd(k, 3)), 0.05 + 0.3 * rnd(k, 4), 0.42 * Math.sin(k * 0.7) * (0.5 + 0.5 * rnd(k, 5))); bx(g, 1.0, 0.04, 0.9, M.steel, 0, 0.02); },
    bag(g, M) { ball(g, 0.4, M.tan, -0.1, 0.42, 0, 0.9, 1.1, 0.8); cy(g, 0.1, 0.16, 0.14, M.tan, -0.1, 0.9); cy(g, 0.12, 0.12, 0.04, M.acc, -0.1, 0.84); ball(g, 0.28, M.tan, 0.34, 0.26, 0.2, 1.1, 0.85, 0.8); },
    flask(g, M) {
      bx(g, 0.9, 0.06, 0.6, M.steel, 0, 0.03); cy(g, 0.08, 0.3, 0.46, M.glass, -0.2, 0.29); cy(g, 0.15, 0.29, 0.22, M.acc2, -0.2, 0.17); cy(g, 0.08, 0.08, 0.2, M.glass, -0.2, 0.62);
      for (let k = 0; k < 3; k++) { cy(g, 0.05, 0.05, 0.4, M.glass, 0.2 + k * 0.13, 0.3); cy(g, 0.045, 0.045, 0.2, M.acc, 0.2 + k * 0.13, 0.2); } bx(g, 0.5, 0.04, 0.16, M.light, 0.33, 0.44);
    },
    screen(g, M) {
      bx(g, 0.5, 0.05, 0.34, M.steel, 0, 0.03); bx(g, 0.08, 0.34, 0.06, M.steel, 0, 0.2, -0.08); bx(g, 1.0, 0.62, 0.06, M.dark, 0, 0.68, -0.08); bx(g, 0.92, 0.54, 0.01, M.lit, 0, 0.68, -0.045);
      for (let k = 0; k < 4; k++) bx(g, 0.12, 0.1 + 0.09 * ((k * 5) % 4), 0.01, M.acc, -0.3 + k * 0.2, 0.5 + 0.045 * ((k * 5) % 4), -0.038); bx(g, 0.6, 0.03, 0.2, M.light, 0, 0.06, 0.28);
    },
    frame(g, M) {
      for (const x of [-0.5, 0.5]) for (const z of [-0.4, 0.4]) bx(g, 0.07, 1.0, 0.07, M.steel, x, 0.5, z);
      for (const y of [0.12, 0.97]) { for (const z of [-0.4, 0.4]) bx(g, 1.07, 0.07, 0.07, M.steel, 0, y, z); for (const x of [-0.5, 0.5]) bx(g, 0.07, 0.07, 0.87, M.steel, x, y, 0); } bx(g, 1.0, 0.05, 0.8, M.acc, 0, 0.14);
    },
    cover(g, M) { const o = new T3.Mesh(new T3.CylinderGeometry(0.5, 0.5, 1.0, 24, 1, true, 0, PI), M.glass); o.material = M.glass.clone(); o.material.side = T3.DoubleSide; o.rotation.set(0, 0, PI / 2); o.rotation.x = -PI / 2; o.position.set(0, 0.1, 0); g.add(o); for (const x of [-0.5, 0, 0.5]) { const r = new T3.Mesh(new T3.TorusGeometry(0.5, 0.025, 6, 24, PI), M.acc); r.rotation.y = PI / 2; r.position.set(x, 0.1, 0); g.add(r); } bx(g, 1.06, 0.08, 1.06, M.steel, 0, 0.05); },
    brush(g, M) { for (const z of [-0.46, 0.46]) bx(g, 0.1, 0.7, 0.06, M.steel, 0, 0.35, z); const d = new T3.Group(); d.position.set(0, 0.6, 0); g.add(d); cy(d, 0.12, 0.12, 0.86, M.steel, 0, 0, 0, "z", 12); for (let k = 0; k < 28; k++) { const a = k * 2.4; bx(d, 0.03, 0.5, 0.05, M.acc, 0.2 * Math.cos(a), 0.2 * Math.sin(a), -0.38 + (k % 14) * 0.058, a - PI / 2); } g.userData.turn = d; g.userData.axis = "z"; },
    cutter(g, M) { bx(g, 0.9, 0.08, 0.6, M.steel, 0, 0.04); bx(g, 0.1, 0.6, 0.1, M.steel, -0.2, 0.38, -0.2); const d = new T3.Group(); d.position.set(0.05, 0.62, 0); g.add(d); cy(d, 0.4, 0.4, 0.03, M.light, 0, 0, 0, "z", 10); cy(d, 0.12, 0.12, 0.06, M.acc, 0, 0, 0, "z", 12); const c = new T3.Mesh(new T3.CylinderGeometry(0.46, 0.46, 0.14, 20, 1, true, 0, PI), M.acc); c.material = M.acc.clone(); c.material.side = T3.DoubleSide; c.rotation.x = PI / 2; c.rotation.y = PI / 2; c.position.set(0.05, 0.62, 0); g.add(c); g.userData.turn = d; g.userData.axis = "z"; },
  };
  function part(kind, M, i) {
    const g = new T3.Group(); (KIT[kind] || KIT.box)(g, M, i);
    g.traverse((o) => { if (o.isMesh) { o.castShadow = !o.material.transparent; o.receiveShadow = true; } });
    return g;
  }
  const turnAll = (us, t) => us.forEach((u) => { const d = u.g.userData; if (d.turn) d.turn.rotation[d.axis] = t * 2.2; });

  /* ---------------------------------------------------------------- L: the machine comes apart into its parts
     spec: { mode: "hero" | "steps" | "end", dur, dark, accent, shift, rise, layout: "line" | "figure", units: [{ k, x, y }], T: [..], box } */
  function exploded(tl, cid, o) {
    let S; try { S = stage(cid, Object.assign({ fov: 25 }, o)); } catch (e) { console.warn("S3D: no WebGL, the model is left out", e); return false; }
    const M = mats(o.accent), n = o.units.length, fig = o.layout === "figure", us = [];
    let cx = 0, cyy = 0, figW = 0, figH = 0;
    if (fig) {   // where the drawing has them: x across, y up, a little depth by turns
      // the drawing's layout, drawn to the size at which neighbouring parts just touch (never wider than the stage)
      const bxs = o.units.map((u) => u.x * 5.4), bys = o.units.map((u) => (1 - u.y) * 3.2); let near = 9;
      for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) near = Math.min(near, Math.hypot(bxs[i] - bxs[j], bys[i] - bys[j]));
      const sx = Math.max(...bxs) - Math.min(...bxs), sy = Math.max(...bys) - Math.min(...bys), f = Math.min(1.15 / Math.max(0.05, near), 5.6 / Math.max(0.1, sx), 2.6 / Math.max(0.1, sy));
      const s = Math.min(1, Math.max(0.55, near * f / 1.0)), mx = (Math.max(...bxs) + Math.min(...bxs)) / 2, my = Math.min(...bys);
      figW = sx * f; figH = sy * f;
      o.units.forEach((u, i) => us.push({ a: new T3.Vector3((bxs[i] - mx) * f, (bys[i] - my) * f + 0.3, ((i % 3) - 1) * 0.28), s }));
      us.forEach((u) => { cx += u.a.x / n; cyy += u.a.y / n; });
      us.forEach((u, i) => { const dx = u.a.x - cx, dy = u.a.y - cyy, l = Math.hypot(dx, dy) || 1; u.b = new T3.Vector3(u.a.x + dx / l * 0.6 + dx * 0.25, u.a.y + Math.max(0, dy / l) * 0.6 + dy * 0.25 + 0.2, u.a.z + ((i % 2) * 2 - 1) * 0.7); });
    } else {
      o.units.forEach((u, i) => { const k = i - (n - 1) / 2; us.push({ a: new T3.Vector3(k * 1.22, 0.12, 0), b: new T3.Vector3(k * 1.62, 0.12 + (i % 2 ? 0.8 : 0.1), (i % 2 ? -0.5 : 0.4)), s: 1 }); });
    }
    us.forEach((u, i) => { u.g = part(o.units[i].k, M, i); u.g.scale.setScalar(u.s); S.root.add(u.g); u.h = 0;
      u.ring = new T3.Mesh(new T3.RingGeometry(0.62, 0.72, 40), new T3.MeshBasicMaterial({ color: o.accent, transparent: true, opacity: 0, side: T3.DoubleSide, depthWrite: false })); u.ring.rotation.x = -PI / 2; S.root.add(u.ring); });
    // what holds the parts together: a bed under a line, a chassis behind a drawing's layout
    const bed = new T3.Group(); S.root.add(bed);
    if (fig) { const x0 = Math.min(...us.map((u) => u.a.x)) - 0.6, x1 = Math.max(...us.map((u) => u.a.x)) + 0.6, w = x1 - x0, mx = (x0 + x1) / 2;
      for (const z of [-0.75, 0.75]) bx(bed, w, 0.1, 0.1, M.steel, mx, 0.18, z); for (let k = 0; k < 4; k++) bx(bed, 0.1, 0.1, 1.5, M.steel, x0 + 0.1 + k * (w - 0.2) / 3, 0.18, 0);
      for (const x of [x0 + 0.5, x1 - 0.5]) for (const z of [-0.75, 0.75]) cy(bed, 0.2, 0.2, 0.14, M.dark, x, 0.2, z * 1.12, "z", 18); }
    else { bx(bed, n * 1.22 + 0.3, 0.12, 1.1, M.steel, 0, 0.06); for (const z of [-0.5, 0.5]) bx(bed, n * 1.22 + 0.3, 0.05, 0.05, M.acc, 0, 0.13, z); }
    bed.traverse((m) => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; } });
    const tok = new T3.Mesh(new T3.SphereGeometry(0.13, 18, 12), new T3.MeshBasicMaterial({ color: new T3.Color(o.accent).lerp(new T3.Color(0xffffff), 0.35) })); tok.visible = false; S.root.add(tok);
    const hero = o.mode !== "steps", top = fig ? figH + 1.5 : 1.5;
    const hx = fig ? figW / 2 + 0.75 + (hero ? 0 : 1.0) : (hero ? n * 0.6 + 0.2 : n * 0.8 + 0.3), hy = top / 2 + (hero ? 0.3 : 0.75);
    const D = dist(hx, hy, 25, o.fw || 0.56, o.fh || 0.62), look = new T3.Vector3(fig ? cx * 0.5 : 0, top * 0.42 + (hero ? 0 : 0.2), 0);
    const lbs = hero ? [] : labels(S, us.map((u, i) => { const up = fig ? us[i].a.y >= cyy : i % 2 === 1; return { dx: fig ? (us[i].a.x >= cx ? 46 : -46) : (i % 2 ? 24 : -24), dy: up ? -(fig ? 84 : 96) : (fig ? 84 : 132) }; }));
    const st = { az: 0, ex: 0, pop: 0, tok: 0, tk: 0 }, P = new T3.Vector3();
    const top3 = (i, v) => v.copy(us[i].g.position).add(P.set(0, 1.25 * us[i].s, 0));
    const draw = () => {
      const t = tl.time();
      S.cam.position.set(look.x + Math.sin(st.az) * D * 0.93, look.y + D * 0.3, Math.cos(st.az) * D * 0.95); S.cam.lookAt(look);
      S.root.scale.setScalar(0.92 + 0.08 * st.pop);
      us.forEach((u, i) => { u.g.position.lerpVectors(u.a, u.b, smooth(st.ex * 1.35 - i * 0.35 / n)); u.g.position.y += 0.2 * u.h; u.g.scale.setScalar(u.s * (1 + 0.07 * u.h));
        u.ring.position.set(u.g.position.x, 0.02, u.g.position.z); u.ring.material.opacity = 0.9 * u.h; u.ring.scale.setScalar(u.s * (0.85 + 0.25 * u.h)); });
      bed.position.y = (fig ? -0.25 : -0.55) * smooth(st.ex);
      if (st.tk > 0) { const i0 = Math.floor(Math.min(n - 1, st.tok)), i1 = Math.min(n - 1, i0 + 1), f = st.tok - i0, A = new T3.Vector3(), B = new T3.Vector3(); top3(i0, A); top3(i1, B);
        tok.position.lerpVectors(A, B, smooth(f)); tok.position.y += 0.45 * Math.sin(PI * f) + 0.12; tok.visible = true; tok.scale.setScalar(st.tk); } else tok.visible = false;
      turnAll(us, t); S.root.updateMatrixWorld(true); S.R.render(S.sc, S.cam);
      lbs.forEach((l, i) => { top3(i, l.v).multiplyScalar(S.root.scale.x); l.v.y -= (fig ? 0.6 : 0.2) * us[i].s; }); pin(lbs, S.cam, o.box);
    };
    const a0 = fig ? 0.18 : 0.3, a1 = fig ? 0.6 : 0.62;
    if (lbs.length) { st.ex = 1; st.pop = 1; settle(lbs, S.cam, o.box, [(a0 + a1) / 2, a1].map((a) => () => { st.az = a; draw(); })); st.ex = 0; st.pop = 0; }
    tl.fromTo(st, { az: a0 }, { az: a1, duration: o.dur - 0.1, ease: "sine.inOut" }, 0.05);
    tl.fromTo(st, { pop: 0 }, { pop: 1, duration: 1.2, ease: "expo.out" }, 0.1);
    if (hero) { tl.to(st, { ex: 0.3, duration: 1.3, ease: "power2.inOut" }, o.dur * 0.38); tl.to(st, { ex: 0, duration: 1.3, ease: "power2.inOut" }, o.dur * 0.38 + 1.5); }
    else {
      tl.to(st, { ex: 1, duration: 1.7, ease: "power2.inOut" }, 0.5);
      o.T.forEach((t, i) => { show(tl, lbs[i], t); tl.to(us[i], { h: 1, duration: 0.4, ease: "back.out(2)" }, t);
        if (i + 1 < n) tl.to(us[i], { h: 0, duration: 0.4, ease: "power2.inOut" }, o.T[i + 1] - 0.1);
        if (!fig) { if (i === 0) tl.to(st, { tk: 1, duration: 0.3 }, t); else tl.to(st, { tok: i, duration: Math.min(0.9, o.T[i] - o.T[i - 1] - 0.1), ease: "power1.inOut" }, t - Math.min(0.7, (o.T[i] - o.T[i - 1]) * 0.6)); } });
      tl.to(us[n - 1], { h: 0, duration: 0.4 }, o.dur - 1.0);
    }
    tl.eventCallback("onUpdate", draw); draw(); return true;
  }

  /* ---------------------------------------------------------------- M: a vessel cut open, and what flows through it
     spec: { mode, dur, dark, accent, shift, rise, zones: [{ k }], T, box }; the particles' ways are in window.__S3D_FLOW */
  const ZONE = {
    grain(g, M, w, h, i) { bx(g, w, h * 0.8, 1.2, M.soil, 0, h * 0.4, -0.62); const cols = [0x77573b, 0x9c7a58, 0x6a4c33, 0xa98a66];
      for (let k = 0; k < 46; k++) { const r = 0.03 + 0.04 * rnd(k, i), o = new T3.Mesh(new T3.CircleGeometry(r, 7), new T3.MeshBasicMaterial({ color: cols[k % 4] })); o.position.set((rnd(k, i + 1) - 0.5) * (w - 0.16), 0.06 + rnd(k, i + 2) * (h * 0.8 - 0.14), 0.006); g.add(o); } },
    carbon(g, M, w, h, i) { bx(g, w, h * 0.8, 1.2, M.dark, 0, h * 0.4, -0.62); const cols = [0x1c2028, 0x3d4552, 0x566072];
      for (let k = 0; k < 50; k++) { const r = 0.025 + 0.03 * rnd(k, i), o = new T3.Mesh(new T3.CircleGeometry(r, 6), new T3.MeshBasicMaterial({ color: cols[k % 3] })); o.position.set((rnd(k, i + 1) - 0.5) * (w - 0.14), 0.05 + rnd(k, i + 2) * (h * 0.8 - 0.12), 0.006); g.add(o); } },
    liquid(g, M, w, h, i) { const m = new T3.MeshStandardMaterial({ color: 0x6fc0e8, transparent: true, opacity: 0.5, roughness: 0.2, depthWrite: false }); bx(g, w, h * 0.78, 1.2, m, 0, h * 0.39, -0.62).castShadow = false;
      const f = new T3.Mesh(new T3.PlaneGeometry(w, h * 0.78), new T3.MeshBasicMaterial({ color: 0x9fd8f2, transparent: true, opacity: 0.55, depthWrite: false })); f.position.set(0, h * 0.39, 0.004); g.add(f);
      bx(g, w, 0.03, 0.02, new T3.MeshBasicMaterial({ color: 0xffffff }), 0, h * 0.78, 0.008);
      g.userData.bub = []; for (let k = 0; k < 9; k++) { const o = new T3.Mesh(new T3.RingGeometry(0.025, 0.045, 14), new T3.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85 })); o.userData = { x: (rnd(k, i) - 0.5) * (w - 0.3), p: rnd(k, i + 3), v: 0.25 + 0.3 * rnd(k, i + 5) }; g.add(o); g.userData.bub.push(o); } g.userData.top = h * 0.78; },
    filter(g, M, w, h) { for (let k = 0; k < 3; k++) { const y = h * (0.28 + k * 0.22); bx(g, w, 0.07, 1.2, M.light, 0, y, -0.62); for (let j = 0; j < 9; j++) bx(g, 0.05, 0.09, 0.02, M.acc, -w / 2 + (j + 0.5) * w / 9, y, 0.006); } },
    heat(g, M, w, h) { for (let k = 0; k < 6; k++) { const x = (k % 3 - 1) * w * 0.28, y = h * (k < 3 ? 0.36 : 0.62); cy(g, 0.085, 0.085, 1.2, M.hot, x + (k < 3 ? 0 : w * 0.14) - w * 0.07, y, -0.62, "z", 14); const o = new T3.Mesh(new T3.CircleGeometry(0.15, 18), new T3.MeshBasicMaterial({ color: 0xff8a3c, transparent: true, opacity: 0.3 })); o.position.set(x + (k < 3 ? 0 : w * 0.14) - w * 0.07, y, 0.004); g.add(o); } },
    cool(g, M, w, h) { for (let k = 0; k < 6; k++) { const x = (k % 3 - 1) * w * 0.28, y = h * (k < 3 ? 0.36 : 0.62); cy(g, 0.085, 0.085, 1.2, M.cold, x + (k < 3 ? 0 : w * 0.14) - w * 0.07, y, -0.62, "z", 14); const o = new T3.Mesh(new T3.CircleGeometry(0.15, 18), new T3.MeshBasicMaterial({ color: 0x6fc3ff, transparent: true, opacity: 0.3 })); o.position.set(x + (k < 3 ? 0 : w * 0.14) - w * 0.07, y, 0.004); g.add(o); } },
    mix(g, M, w, h) { const s = new T3.Group(); s.position.set(0, h * 0.5, -0.62); g.add(s); cy(s, 0.04, 0.04, h * 0.84, M.steel, 0, 0.06); for (let k = 0; k < 3; k++) { const b = bx(s, w * 0.62, 0.12, 0.04, M.acc, 0, -h * 0.26 + k * h * 0.24); b.rotation.y = k * PI / 3; } g.userData.turn = s; },
    light(g, M, w, h) { bx(g, w * 0.8, 0.08, 0.5, M.steel, 0, h - 0.1, -0.62); bx(g, w * 0.7, 0.04, 0.4, M.lit, 0, h - 0.16, -0.62); const m = new T3.MeshBasicMaterial({ color: new T3.Color(M.lit.color), transparent: true, opacity: 0.16, depthWrite: false, side: T3.DoubleSide });
      const o = new T3.Mesh(new T3.PlaneGeometry(w * 0.86, h - 0.3), m); o.position.set(0, (h - 0.3) / 2 + 0.06, 0.004); g.add(o); },
    plant(g, M, w, h, i) { bx(g, w, h * 0.42, 1.2, M.soil, 0, h * 0.21, -0.62); for (let k = 0; k < 3; k++) { const x = (k - 1) * w * 0.3, p = new T3.Group(); p.position.set(x, h * 0.42, -0.5); g.add(p); cy(p, 0.025, 0.035, 0.5, M.green, 0, 0.25, 0, "", 6);
        for (let j = 0; j < 5; j++) { const a = j * 1.26 + i, l = ball(p, 0.22, M.green, Math.cos(a) * 0.14, 0.3 + 0.08 * j, Math.sin(a) * 0.14, 1, 0.22, 0.5); l.rotation.set(0, -a, 0.6); } } },
    fan(g, M, w, h) { const f = new T3.Group(); f.position.set(0, h * 0.5, -0.5); g.add(f); const r = new T3.Mesh(new T3.TorusGeometry(w * 0.34, 0.04, 8, 32), M.light); f.add(r);
      const s = new T3.Group(); f.add(s); for (let k = 0; k < 4; k++) { const b = bx(s, w * 0.3, 0.13, 0.02, M.acc, w * 0.16 * Math.cos(k * PI / 2), w * 0.16 * Math.sin(k * PI / 2), 0, k * PI / 2); b.rotation.x = 0.4; } cy(s, 0.07, 0.07, 0.1, M.pale, 0, 0, 0, "z"); g.userData.turn = s; g.userData.axis = "z"; },
    tube(g, M, w, h) { for (let k = 0; k < 3; k++) { const y = h * (0.3 + k * 0.2); cy(g, 0.1, 0.1, w, M.light, 0, y, -0.4 - k * 0.25, "x", 14); for (const x of [-w * 0.3, w * 0.3]) cy(g, 0.125, 0.125, 0.06, M.acc, x, y, -0.4 - k * 0.25, "x", 14); } },
    open() {},
  };
  function cutaway(tl, cid, o) {
    let S; try { S = stage(cid, Object.assign({ fov: 22, grid: false }, o)); } catch (e) { console.warn("S3D: no WebGL, the model is left out", e); return false; }
    const M = mats(o.accent), n = o.zones.length, W = 1.5, G = 0.09, H = 2.5, Y0 = 0.3, L = n * W + (n + 1) * G, X0 = -L / 2, gap = 0.5;
    const shell = new T3.MeshStandardMaterial({ color: o.dark ? 0xdfe5ee : 0xf4f7f9, roughness: 0.6 }), root = S.root;
    const add = (m) => { m.castShadow = m.receiveShadow = true; return m; };
    add(bx(root, L, G, 1.3, shell, 0, Y0 + G / 2, -0.65)); add(bx(root, L, G, 1.3, shell, 0, Y0 + H - G / 2, -0.65)); add(bx(root, L, H, G, shell, 0, Y0 + H / 2, -1.3 + G / 2));
    for (const x of [X0 + 0.3, -X0 - 0.3]) for (const z of [-0.2, -1.1]) add(bx(root, 0.12, Y0, 0.12, M.steel, x, Y0 / 2, z));
    const cxs = [], inner = H - 2 * G, ys = [Y0 + G, Y0 + H - G];
    for (let j = 0; j <= n; j++) {   // walls; the ones between chambers leave a way through, low and high by turns
      const x = X0 + G / 2 + j * (W + G), end = j === 0 || j === n, low = j % 2 === 1;
      const open = end ? (j === 0 ? "top" : (n % 2 ? "low" : "top")) : (low ? "low" : "top");
      const h = inner - gap, y = open === "low" ? ys[0] + gap + h / 2 : ys[0] + h / 2;
      add(bx(root, G, h, 1.3 - G, shell, x, y, -0.65 - G / 2)); const e = new T3.Mesh(new T3.PlaneGeometry(G, h), new T3.MeshBasicMaterial({ color: o.accent })); e.position.set(x, y, 0.004); root.add(e);
      if (j < n) cxs.push(x + G / 2 + W / 2);
    }
    for (const y of [Y0 + G / 2, Y0 + H - G / 2]) { const e = new T3.Mesh(new T3.PlaneGeometry(L, G), new T3.MeshBasicMaterial({ color: o.accent })); e.position.set(0, y, 0.004); root.add(e); }
    const zs = o.zones.map((z, i) => { const g = new T3.Group(); g.position.set(cxs[i], ys[0], 0); root.add(g); (ZONE[z.k] || ZONE.open)(g, M, W, inner - gap * 0.2, i);
      g.traverse((m) => { if (m.isMesh && m.material.isMeshStandardMaterial && !m.material.transparent) { m.castShadow = m.receiveShadow = true; } });
      for (let k = 0; k < 3; k++) { const ch = new T3.Group(), dn = i % 2 === 0, cm = new T3.MeshBasicMaterial({ color: o.accent, transparent: true, opacity: 0.34 }); ch.position.set(cxs[i], Y0 + H * (0.3 + 0.2 * k), -1.3 + G + 0.01); root.add(ch);
        for (const sg of [-1, 1]) { const p = new T3.Mesh(new T3.PlaneGeometry(0.34, 0.07), cm); p.position.x = sg * 0.11; p.rotation.z = sg * (dn ? 0.7 : -0.7); ch.add(p); } }
      const fr = new T3.Group(); fr.position.set(cxs[i], Y0 + H / 2, 0.012); root.add(fr); const fm = new T3.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0 });
      for (const [w, h, x, y] of [[W + 0.02, 0.06, 0, inner / 2], [W + 0.02, 0.06, 0, -inner / 2], [0.06, inner, -W / 2, 0], [0.06, inner, W / 2, 0]]) { const p = new T3.Mesh(new T3.PlaneGeometry(w, h), fm); p.position.set(x, y, 0); fr.add(p); }
      return { g, fm, h: 0 }; });
    // the way through: in at the top left, down the first chamber, under the wall, up the next, ... and out at the right
    const yT = ys[1] - gap / 2, yB = ys[0] + gap / 2, pts = [[X0 - 0.9, Y0 + H + 0.75, 0.1], [X0 - 0.35, yT + 0.1, 0.12], [X0 + G, yT, 0.13]];
    for (let i = 0; i < n; i++) { const dn = i % 2 === 0, a = dn ? yT : yB, b = dn ? yB : yT; pts.push([cxs[i] - W * 0.22, a, 0.2], [cxs[i], (a + b) / 2, W * 0.4], [cxs[i] + W * 0.22, b, 0.2]); }
    const yE = n % 2 ? yB : yT, XE = -X0;
    pts.push([XE + 0.05, yE, 0.13]); if (n % 2) pts.push([XE + 0.45, yE, 0.12], [XE + 0.5, Y0 + H * 0.5, 0.12]); pts.push([XE + 0.5, Y0 + H + 0.2, 0.12], [XE + 0.75, Y0 + H + 1.1, 0.55]);
    const curve = new T3.CatmullRomCurve3(pts.map((p) => new T3.Vector3(p[0], p[1], 0)), false, "centripetal"), NS = 400, cp = curve.getSpacedPoints(NS), wd = [];
    { const lens = [0]; for (let i = 1; i < pts.length; i++) lens.push(lens[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
      for (let k = 0; k <= NS; k++) { const d = k / NS * lens[lens.length - 1]; let i = 1; while (i < lens.length - 1 && lens[i] < d) i++; wd.push(mix(pts[i - 1][2], pts[i][2], clamp((d - lens[i - 1]) / (lens[i] - lens[i - 1] || 1)))); } }
    // the pipes outside the shell, on the cut plane
    const pipe = (a, b) => { const w = Math.abs(b[0] - a[0]) + 0.26, h = Math.abs(b[1] - a[1]) + 0.26; for (const [m, k, z] of [[new T3.MeshBasicMaterial({ color: o.accent }), 0.08, 0.002], [new T3.MeshBasicMaterial({ color: o.dark ? 0x26324a : 0xd6f0ec }), 0, 0.003]]) { const p = new T3.Mesh(new T3.PlaneGeometry(w + k, h + k), m); p.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z); root.add(p); } };
    pipe([X0 - 0.35, yT], [X0 - 0.02, yT]); pipe([X0 - 0.35, yT], [X0 - 0.35, Y0 + H + 0.35]);
    if (n % 2) { pipe([XE + 0.02, yB], [XE + 0.5, yB]); pipe([XE + 0.5, yB], [XE + 0.5, Y0 + H + 0.35]); } else { pipe([XE + 0.02, yT], [XE + 0.5, yT]); pipe([XE + 0.5, yT], [XE + 0.5, Y0 + H + 0.35]); }
    // the front half, which sinks to open the section
    const fm = new T3.MeshStandardMaterial({ color: shell.color, roughness: 0.6, transparent: true }), front = new T3.Group(); root.add(front);
    const f1 = bx(front, L, H, 1.3, fm, 0, Y0 + H / 2, 0.65); f1.castShadow = true; const fb = new T3.MeshStandardMaterial({ color: o.accent, roughness: 0.5, transparent: true }); bx(front, L + 0.01, 0.16, 1.31, fb, 0, Y0 + H * 0.74, 0.65);
    // the particles
    const A = window.__S3D_FLOW, Dd = b64i16(A.data), NP = A.n, K = A.k, LIFE = 4.5 + 1.3 * n, pos = new Float32Array(NP * 3), col = new Float32Array(NP * 4), pg = new T3.BufferGeometry();
    pg.setAttribute("position", new T3.BufferAttribute(pos, 3)); pg.setAttribute("color", new T3.BufferAttribute(col, 4));
    const ptm = new T3.PointsMaterial({ size: 0.21, map: disc(), vertexColors: true, transparent: true, depthTest: false, depthWrite: false }), ptsO = new T3.Points(pg, ptm); ptsO.renderOrder = 10; ptsO.frustumCulled = false; root.add(ptsO);
    const c0 = new T3.Color(o.raw || "#e8a23a"), c1 = new T3.Color(o.clean || "#18c9b0"), s0 = (W * 0.5 + 1.2) / (L + 3), s1 = 1 - s0;
    const hero = o.mode !== "steps", D = dist(L / 2 + 0.7, H / 2 + 0.9, 22, o.fw || 0.58, o.fh || 0.6), look = new T3.Vector3(0, Y0 + H / 2 + 0.25, -0.3);
    const lbs = hero ? [] : labels(S, zs.map((z, i) => ({ mid: true, dx: 0, dy: (i % 2 ? 1 : -1) * (i % 4 < 2 ? 120 : 190), up: i % 2 === 0 })));
    lbs.forEach((l, i) => l.v.set(cxs[i], l.up ? Y0 + H : Y0, 0));
    const st = { open: 0, flow: 0, sway: 0 };
    const draw = () => {
      const t = tl.time();
      S.cam.position.set(look.x + D * 0.2 * st.sway + D * 0.1, look.y + D * 0.2, D * 0.96); S.cam.lookAt(look);
      front.position.y = -(H + Y0 + 0.4) * st.open; fm.opacity = fb.opacity = 1 - clamp(st.open * 1.5 - 0.35); front.visible = st.open < 0.99;
      zs.forEach((z) => { z.fm.opacity = 0.95 * z.h; const d = z.g.userData; if (d.turn) d.turn.rotation[d.axis || "y"] = t * 2.4;
        if (d.bub) d.bub.forEach((b) => { const p = (b.userData.p + t * b.userData.v * 0.3) % 1; b.position.set(b.userData.x + 0.04 * Math.sin(t * 2 + b.userData.p * 20), 0.08 + p * (d.top - 0.16), 0.01); b.material.opacity = 0.85 * clamp(p * 6) * clamp((1 - p) * 6); }); });
      for (let i = 0; i < NP; i++) {
        const u = (t / LIFE + rnd(i, 11)) % 1, f = u * (K - 1), k0 = Math.floor(f), k1 = Math.min(K - 1, k0 + 1), w = f - k0, a = (i * K + k0) * 3, b = (i * K + k1) * 3;
        const s = clamp(mix(Dd[a], Dd[b], w) / A.scale), la = mix(Dd[a + 1], Dd[b + 1], w) / A.scale, q = s * NS, q0 = Math.min(NS - 1, Math.floor(q)), qf = q - q0, p0 = cp[q0], p1 = cp[q0 + 1];
        const tx = p1.x - p0.x, ty = p1.y - p0.y, tn = Math.hypot(tx, ty) || 1, wv = mix(wd[q0], wd[q0 + 1], qf) * la;
        pos[i * 3] = mix(p0.x, p1.x, qf) - ty / tn * wv; pos[i * 3 + 1] = mix(p0.y, p1.y, qf) + tx / tn * wv; pos[i * 3 + 2] = 0.03;
        const c = smooth((s - s0) / (s1 - s0));
        col[i * 4] = mix(c0.r, c1.r, c); col[i * 4 + 1] = mix(c0.g, c1.g, c); col[i * 4 + 2] = mix(c0.b, c1.b, c); col[i * 4 + 3] = st.flow * clamp(u * 16) * clamp((1 - u) * 10);
      }
      pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
      root.updateMatrixWorld(true); S.R.render(S.sc, S.cam); pin(lbs, S.cam, o.box);
    };
    if (lbs.length) settle(lbs, S.cam, o.box, [draw]);
    tl.fromTo(st, { sway: -1 }, { sway: 1, duration: o.dur - 0.1, ease: "sine.inOut" }, 0.05);
    const t0 = o.mode === "hero" ? Math.min(2.6, o.dur * 0.4) : o.mode === "end" ? 0.3 : 0.6;
    tl.fromTo(st, { open: 0 }, { open: 1, duration: 1.4, ease: "power3.inOut" }, t0); tl.fromTo(st, { flow: 0 }, { flow: 1, duration: 0.9, ease: "power1.out" }, t0 + 0.9);
    if (!hero) o.T.forEach((t, i) => { show(tl, lbs[i], t); tl.to(zs[i], { h: 1, duration: 0.35, ease: "power2.out" }, t); if (i + 1 < n) tl.to(zs[i], { h: 0, duration: 0.35 }, o.T[i + 1] - 0.05); else tl.to(zs[i], { h: 0, duration: 0.4 }, o.dur - 0.9); });
    tl.eventCallback("onUpdate", draw); draw(); return true;
  }

  /* ---------------------------------------------------------------- N: the place as a miniature, the steps as stops on it
     spec: { mode, dur, dark, accent, shift, rise, setting, winter, n, T, box }; the props are in window.__S3D_PROPS (Blender) */
  function baked(o, accent) {
    const n = o.p.length, P = new Float32Array(n), N = new Float32Array(n), C = new Float32Array(n), a = new T3.Color(accent);
    for (let i = 0; i < n; i++) { P[i] = o.p[i] / 1000; N[i] = o.n[i] / 127; C[i] = lin(o.c[i]); }
    if (o.m) for (let v = 0; v < n / 3; v++) if (o.m[v]) { C[v * 3] *= a.r * 1.15; C[v * 3 + 1] *= a.g * 1.15; C[v * 3 + 2] *= a.b * 1.15; }   // the marked faces take the film's colour; their bake is the shade alone
    const g = new T3.BufferGeometry(); g.setAttribute("position", new T3.BufferAttribute(P, 3)); g.setAttribute("normal", new T3.BufferAttribute(N, 3)); g.setAttribute("color", new T3.BufferAttribute(C, 3));
    return g;
  }
  /* [prop, x, z, turn (quarter turns ×), size]; stops: where the steps happen, in order, as [x, z, height of the pin] */
  const SITES = {
    greenhouse: { ground: 0x9cc48a, path: 0xd9cfae, props: [["greenhouse", -1.2, -0.6, 0, 1], ["tank", 4.6, -2.6, 0, 1], ["shed", -5.6, -3.0, 0, 1], ["crates", 4.4, 1.2, 0, 1], ["truck", 2.2, 3.3, 1, 1], ["tree", -6.0, 2.6, 0, 1.1], ["tree", 6.2, 3.2, 0, 0.9], ["tree", 6.0, -0.4, 0, 0.8], ["machine", -4.9, 0.6, 0, 1]],
      stops: [[-4.9, 0.6, 1.5], [-1.2, -0.6, 2.4], [4.6, -2.6, 2.4], [4.4, 1.2, 1.2], [2.2, 3.3, 1.5], [-5.6, -3.0, 1.9]] },
    field: { ground: 0x9cc48a, path: 0xd9cfae, props: [["beds", -1.8, -0.9, 0, 1], ["beds", -1.8, 2.3, 0, 1], ["tractor", 2.9, 0.7, 1, 1], ["shed", 5.0, -2.9, 0, 1], ["crates", 5.0, 2.4, 0, 1], ["tree", -6.2, -3.2, 0, 1.1], ["tree", 6.3, 0.0, 0, 0.9], ["tree", -6.3, 3.4, 0, 0.8], ["machine", 2.4, -2.9, 0, 1]],
      stops: [[2.4, -2.9, 1.5], [-1.8, -0.9, 1.1], [-1.8, 2.3, 1.1], [2.9, 0.7, 1.6], [5.0, 2.4, 1.2], [5.0, -2.9, 1.9]] },
    orchard: { ground: 0x9cc48a, path: 0xd9cfae, props: [["fruit", -4.6, -2.6, 0, 1], ["fruit", -2.3, -2.6, 0, 1], ["fruit", 0, -2.6, 0, 1], ["fruit", -4.6, 0.0, 0, 1], ["fruit", -2.3, 0.0, 0, 1], ["fruit", 0, 0.0, 0, 1], ["shed", 4.8, -2.6, 0, 1], ["crates", 3.0, 0.6, 0, 1], ["tractor", -1.0, 3.0, 1, 1], ["machine", 4.6, 2.6, 0, 1]],
      stops: [[-4.6, -2.6, 2.0], [-2.3, 0.0, 2.0], [3.0, 0.6, 1.2], [4.6, 2.6, 1.5], [4.8, -2.6, 1.9], [-1.0, 3.0, 1.6]] },
    barn: { ground: 0xa9c98f, path: 0xd9cfae, props: [["barn", -2.2, -1.6, 0, 1], ["silo", 2.3, -2.8, 0, 1], ["fence", -1.6, 2.6, 0, 1], ["cow", -3.0, 2.5, 0, 1], ["cow", -0.6, 2.9, 2, 1], ["cow", -1.7, 1.7, 1, 0.9], ["tractor", 4.7, 0.9, 1, 1], ["tree", 6.2, -2.9, 0, 1.0], ["tree", -6.3, 0.3, 0, 0.9], ["machine", 2.9, 2.9, 0, 1]],
      stops: [[2.3, -2.8, 3.1], [2.9, 2.9, 1.5], [-2.2, -1.6, 2.6], [-1.6, 2.6, 1.3], [4.7, 0.9, 1.6], [-5.0, -3.0, 1.0]] },
    plant: { ground: 0xc3cad3, path: 0xe5e8ec, props: [["factory", -2.4, -1.5, 0, 1], ["tank", 2.1, -2.8, 0, 1], ["tank", 3.6, -2.8, 0, 0.85], ["silo", 5.4, -2.6, 0, 0.9], ["warehouse", 3.9, 1.6, 0, 0.85], ["truck", -0.2, 3.2, 1, 1], ["crates", -4.6, 2.7, 0, 1], ["machine", -5.6, 0.6, 0, 1], ["tree", 6.4, 3.4, 0, 0.8]],
      stops: [[-4.6, 2.7, 1.2], [-5.6, 0.6, 1.5], [-2.4, -1.5, 2.9], [2.8, -2.8, 2.5], [3.9, 1.6, 2.1], [-0.2, 3.2, 1.5]] },
    lab: { ground: 0xc3cad3, path: 0xe5e8ec, props: [["lab", -2.0, -1.6, 0, 1], ["greenhouse", 3.7, -2.0, 0, 0.55], ["tank", -5.6, -2.6, 0, 0.8], ["crates", 4.6, 1.6, 0, 1], ["machine", 1.2, 2.0, 0, 1], ["truck", -3.2, 3.2, 1, 1], ["tree", 6.3, 3.3, 0, 0.9], ["tree", -6.3, 1.0, 0, 1.0]],
      stops: [[4.6, 1.6, 1.2], [3.7, -2.0, 1.6], [-2.0, -1.6, 2.6], [1.2, 2.0, 1.5], [-5.6, -2.6, 2.0], [-3.2, 3.2, 1.5]] },
    depot: { ground: 0xc3cad3, path: 0xe5e8ec, props: [["warehouse", -2.2, -1.7, 0, 1.1], ["silo", 3.0, -2.8, 0, 1], ["truck", 1.4, 2.4, 1, 1], ["truck", -3.2, 3.2, 1, 1], ["crates", 4.6, 0.6, 0, 1], ["crates", 5.4, 2.6, 1, 1], ["machine", 2.4, 0.0, 0, 1], ["tree", -6.3, 0.6, 0, 1.0], ["tree", 6.4, -2.9, 0, 0.8]],
      stops: [[-3.2, 3.2, 1.5], [-2.2, -1.7, 2.6], [2.4, 0.0, 1.5], [3.0, -2.8, 3.1], [4.6, 0.6, 1.2], [1.4, 2.4, 1.5]] },
  };
  function diorama(tl, cid, o) {
    let S; try { S = stage(cid, Object.assign({ fov: 22, grid: false, span: 12, sun: [-9, 15, 8], floor: -0.5, exposure: 1.02 }, o)); } catch (e) { console.warn("S3D: no WebGL, the model is left out", e); return false; }
    const site = SITES[o.setting] || SITES.plant, G = window.__S3D_PROPS, root = S.root, geo = {};
    const mat = new T3.MeshStandardMaterial({ vertexColors: true, roughness: 0.9 }), glass = new T3.MeshStandardMaterial({ color: 0xe2f4fb, transparent: true, opacity: 0.3, side: T3.DoubleSide, depthWrite: false, roughness: 0.3 });
    const gc = new T3.Color(o.winter ? 0xf2f6fa : site.ground), base = new T3.Mesh(new T3.BoxGeometry(14.2, 0.5, 8.8), new T3.MeshStandardMaterial({ color: gc, roughness: 1 })); base.position.y = -0.25; base.receiveShadow = base.castShadow = true; root.add(base);
    const rim = new T3.Mesh(new T3.BoxGeometry(14.22, 0.3, 8.82), new T3.MeshStandardMaterial({ color: o.dark ? 0x5c6a85 : 0x8795ad, roughness: 1 })); rim.position.y = -0.36; root.add(rim);
    const stops = site.stops.slice(0, Math.max(2, o.n || 0)), pm = new T3.MeshStandardMaterial({ color: o.winter ? 0xdde5ee : site.path, roughness: 1 });
    for (let i = 0; i + 1 < stops.length; i++) { const a = stops[i], b = stops[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]), p = new T3.Mesh(new T3.BoxGeometry(l, 0.02, 0.36), pm); p.position.set((a[0] + b[0]) / 2, 0.012, (a[1] + b[1]) / 2); p.rotation.y = -Math.atan2(b[1] - a[1], b[0] - a[0]); p.receiveShadow = true; root.add(p); }
    site.props.forEach(([name, x, z, q, s]) => { for (const part of [name, name + ".glass"]) { const d = G[part]; if (!d) continue; geo[part] = geo[part] || baked(d, o.accent);
        const m = new T3.Mesh(geo[part], part.endsWith(".glass") ? glass : mat); m.position.set(x, 0, z); m.rotation.y = q * PI / 2; m.scale.setScalar(s); m.castShadow = !part.endsWith(".glass"); m.receiveShadow = true; if (part.endsWith(".glass")) m.renderOrder = 2; root.add(m); } });
    const rings = stops.map((p) => { const r = new T3.Mesh(new T3.RingGeometry(0.55, 0.68, 40), new T3.MeshBasicMaterial({ color: o.accent, transparent: true, opacity: 0, side: T3.DoubleSide, depthWrite: false })); r.rotation.x = -PI / 2; r.position.set(p[0], 0.04, p[1]); root.add(r); return { r, h: 0 }; });
    const tok = new T3.Mesh(new T3.SphereGeometry(0.2, 20, 14), new T3.MeshBasicMaterial({ color: new T3.Color(o.accent).lerp(new T3.Color(0xffffff), 0.3) })); root.add(tok);
    let fg = null, fp = null; const NF = 380;
    if (o.winter) { fp = new Float32Array(NF * 3); fg = new T3.BufferGeometry(); fg.setAttribute("position", new T3.BufferAttribute(fp, 3)); const f = new T3.Points(fg, new T3.PointsMaterial({ size: 0.11, color: 0xffffff, map: disc(), transparent: true, opacity: 0.95, depthWrite: false })); f.frustumCulled = false; root.add(f); }
    const hero = o.mode !== "steps", D = dist(7.6, 4.4, 22, o.fw || 0.56, o.fh || 0.62), look = new T3.Vector3(0, 0.8, 0), L2 = new T3.Vector3();
    const lbs = hero ? [] : labels(S, stops.map((p, i) => ({ dx: 0.01, dy: -110 - (i % 2) * 56 })));
    lbs.forEach((l, i) => { l.dx = i % 2 ? 30 : -30; l.v.set(stops[i][0], stops[i][2], stops[i][1]); });
    const st = { az: 0, tok: 0, fx: 0, fz: 0 };
    const draw = () => {
      const t = tl.time();
      L2.set(look.x + st.fx * 0.3, look.y, look.z + st.fz * 0.3);
      S.cam.position.set(L2.x + Math.sin(st.az) * D * 0.86, D * 0.44, L2.z + Math.cos(st.az) * D * 0.86); S.cam.lookAt(L2);
      const m = stops.length, q = hero ? (t * 0.45) % m : st.tok, i0 = Math.floor(Math.min(m - 1, q)) % m, i1 = hero ? (i0 + 1) % m : Math.min(m - 1, i0 + 1), f = q - Math.floor(Math.min(m - 1, q)), e = smooth(f);
      tok.position.set(mix(stops[i0][0], stops[i1][0], e), 0.3 + 0.5 * Math.sin(PI * e), mix(stops[i0][1], stops[i1][1], e));
      rings.forEach((r, i) => { const p = hero ? clamp(1 - Math.abs(((q - i + m + 0.5) % m) - 0.5) * 2.2) : r.h; r.r.material.opacity = 0.9 * p; r.r.scale.setScalar(0.8 + 0.5 * p); });
      if (fp) { for (let i = 0; i < NF; i++) { const sp = 0.9 + 0.8 * rnd(i, 21), y = 9 - ((t * sp + 9 * rnd(i, 22)) % 9); fp[i * 3] = -8 + 16 * rnd(i, 23) + 0.3 * Math.sin(t * 0.8 + i); fp[i * 3 + 1] = y; fp[i * 3 + 2] = -5.5 + 11 * rnd(i, 24) + 0.2 * Math.cos(t * 0.6 + i * 1.7); } fg.attributes.position.needsUpdate = true; }
      root.updateMatrixWorld(true); S.R.render(S.sc, S.cam); pin(lbs, S.cam, o.box);
    };
    if (lbs.length) settle(lbs, S.cam, o.box, [0.56, 0.7, 0.84].map((a) => () => { st.az = a; draw(); }));
    tl.fromTo(st, { az: 0.44 }, { az: 0.84, duration: o.dur - 0.1, ease: "sine.inOut" }, 0.05);
    if (!hero) o.T.forEach((t, i) => { show(tl, lbs[i], t); tl.to(rings[i], { h: 1, duration: 0.4, ease: "power2.out" }, t); tl.to(st, { fx: stops[i][0], fz: stops[i][1], duration: 1.0, ease: "power2.inOut" }, Math.max(0, t - 0.5));
      if (i) tl.to(st, { tok: i, duration: Math.min(1.0, o.T[i] - o.T[i - 1] - 0.05), ease: "none" }, t - Math.min(0.9, (o.T[i] - o.T[i - 1]) * 0.7));
      if (i + 1 < stops.length) tl.to(rings[i], { h: 0.25, duration: 0.4 }, o.T[i + 1]); });
    tl.eventCallback("onUpdate", draw); draw(); return true;
  }
  return { exploded, cutaway, diorama, rnd, clamp, smooth, KIT, ZONE, SITES };
})();

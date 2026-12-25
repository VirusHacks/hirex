/* Reused from the gen-ed film (same author; engine originally from the Aura film). */
/* Edify architecture in real 3D (engine reused from the Aura film; Edify kinds added: screen, db, agents, gem, rack, block).
 * Aura architecture in real 3D (Three.js), in the style of the repo's isometric diagrams.
 * Arch3D.create(host, spec) -> render(t). render is a pure function of scene time t (seconds),
 * so HyperFrames can seek any frame in any order. Global THREE comes from assets/vendor/three.min.js.
 */
(function () {
  const T = THREE;
  const clamp01 = (x) => Math.max(0, Math.min(1, x));
  const E = {
    outBack: (x) => { const c1 = 1.5, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
    inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
    out: (x) => 1 - Math.pow(1 - x, 3),
  };
  const lerp = (a, b, k) => a + (b - a) * k;
  const lerp3 = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];

  function M(color, o) {
    o = o || {};
    return new T.MeshStandardMaterial({ color, roughness: o.r != null ? o.r : 0.5, metalness: o.m || 0.05,
      emissive: new T.Color(o.e || color), emissiveIntensity: o.ei || 0, transparent: !!o.op, opacity: o.op || 1, map: o.map || null });
  }
  function mesh(geo, mat, x, y, z) {
    const m = new T.Mesh(geo, mat); m.position.set(x || 0, y || 0, z || 0); m.castShadow = true; m.receiveShadow = true; return m;
  }
  function canvasTex(w, h, draw) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t;
  }
  const loader = new T.TextureLoader();
  const pending = [];
  function imgTex(src) {
    const tex = loader.load(src); tex.colorSpace = T.SRGBColorSpace;
    pending.push(new Promise((res) => { const i = new Image(); i.onload = res; i.onerror = res; i.src = src; }));
    return tex;
  }
  const lambdaTex = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#ed7100'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#ffffff'; g.lineWidth = 22; g.lineCap = 'round'; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(78, 52); g.lineTo(110, 52); g.lineTo(184, 204); g.moveTo(132, 112); g.lineTo(80, 204); g.stroke();
  });
  const chartTex = canvasTex(512, 320, (g, w, h) => {
    g.fillStyle = '#141a2e'; g.fillRect(0, 0, w, h);
    g.strokeStyle = 'rgba(255,255,255,0.12)'; g.lineWidth = 2;
    for (let i = 1; i < 5; i++) { g.beginPath(); g.moveTo(0, i * h / 5); g.lineTo(w, i * h / 5); g.stroke(); }
    g.strokeStyle = '#ff4f9a'; g.lineWidth = 8; g.beginPath();
    const ys = [0.62, 0.55, 0.6, 0.42, 0.48, 0.3, 0.36, 0.25, 0.33, 0.22];
    ys.forEach((y, i) => { const x = 20 + i * (w - 40) / (ys.length - 1); i ? g.lineTo(x, y * h) : g.moveTo(x, y * h); }); g.stroke();
    g.fillStyle = '#3fd07a'; g.beginPath(); g.arc(w - 40, 40, 14, 0, Math.PI * 2); g.fill();
  });

  // ---------- object builders: each returns { g, h, flash: [materials], update(t) } ----------
  const B = {
    lambda(o) {
      const g = new T.Group(), s = o.s || 1.9; const side = M('#ed7100', { r: 0.42 });
      const top = M('#ffffff', { map: lambdaTex, r: 0.5 });
      const mats = [side, side, top, side, side, side];
      const cube = new T.Mesh(new T.BoxGeometry(s, s, s), mats); cube.position.y = s / 2; cube.castShadow = cube.receiveShadow = true; g.add(cube);
      const edges = new T.LineSegments(new T.EdgesGeometry(cube.geometry), new T.LineBasicMaterial({ color: '#ffb36b' })); edges.position.y = s / 2; g.add(edges);
      return { g, h: s, flash: [side], spin: cube, update(t, act) { cube.rotation.y = act * Math.PI * 0.5; edges.rotation.y = cube.rotation.y; } };
    },
    lambdas(o) {
      const g = new T.Group(); const side = M('#ed7100', { r: 0.42 }); const top = M('#ffffff', { map: lambdaTex });
      [[-1.3, 0], [0, -0.2], [1.3, 0]].forEach(([x, z], i) => { const s = i === 1 ? 1.5 : 1.25; const c = new T.Mesh(new T.BoxGeometry(s, s, s), [side, side, top, side, side, side]); c.position.set(x, s / 2, z); c.castShadow = c.receiveShadow = true; g.add(c); });
      return { g, h: 1.5, flash: [side] };
    },
    ddb(o) {
      const g = new T.Group(); const m1 = M('#3b48cc', { r: 0.35 }), m2 = M('#6f7cf2', { r: 0.35 });
      for (let i = 0; i < 3; i++) { g.add(mesh(new T.CylinderGeometry(1.05, 1.05, 0.52, 48), m1, 0, 0.26 + i * 0.66)); g.add(mesh(new T.CylinderGeometry(1.06, 1.06, 0.08, 48), m2, 0, 0.56 + i * 0.66)); }
      return { g, h: 2.0, flash: [m1, m2] };
    },
    s3(o) {
      const g = new T.Group(); const m = M('#3f8624', { r: 0.45 }), rim = M('#7ac143');
      g.add(mesh(new T.CylinderGeometry(1.1, 0.78, 1.7, 48), m, 0, 0.85)); const tr = mesh(new T.TorusGeometry(1.08, 0.09, 12, 48), rim, 0, 1.7); tr.rotation.x = Math.PI / 2; g.add(tr);
      return { g, h: 1.75, flash: [m] };
    },
    eventbridge(o) {
      const g = new T.Group(); const m = M('#e7157b', { r: 0.4 }), w = M('#ffffff');
      g.add(mesh(new T.CylinderGeometry(1.15, 1.25, 0.55, 48), m, 0, 0.28));
      const ring = mesh(new T.TorusGeometry(1.55, 0.06, 10, 64), M('#ff6fb0', { e: '#ff6fb0', ei: 0.4 }), 0, 0.3); ring.rotation.x = Math.PI / 2; g.add(ring);
      const hand = mesh(new T.BoxGeometry(0.12, 0.08, 0.85), w, 0, 0.6); hand.geometry.translate(0, 0, -0.38); g.add(hand);
      const hub = mesh(new T.CylinderGeometry(0.16, 0.16, 0.1, 16), w, 0, 0.6); g.add(hub);
      return { g, h: 0.6, flash: [m], update(t) { if (o.clock) hand.rotation.y = -t * 1.6; ring.rotation.z = t * 0.4; } };
    },
    apigw(o) {
      const g = new T.Group(); const m = M('#8c4fff', { r: 0.4 });
      g.add(mesh(new T.BoxGeometry(0.5, 2.0, 1.3), m, -0.95, 1.0)); g.add(mesh(new T.BoxGeometry(0.5, 2.0, 1.3), m, 0.95, 1.0)); g.add(mesh(new T.BoxGeometry(2.4, 0.5, 1.3), m, 0, 2.25));
      return { g, h: 2.5, flash: [m] };
    },
    cognito(o) {
      const g = new T.Group(); const m = M('#dd344c', { r: 0.4 }), w = M('#ffffff');
      const sh = new T.Shape(); sh.moveTo(0, 1.9); sh.lineTo(0.95, 1.55); sh.lineTo(0.9, 0.7); sh.quadraticCurveTo(0.75, 0.15, 0, -0.1); sh.quadraticCurveTo(-0.75, 0.15, -0.9, 0.7); sh.lineTo(-0.95, 1.55); sh.lineTo(0, 1.9);
      const sg = new T.ExtrudeGeometry(sh, { depth: 0.45, bevelEnabled: true, bevelSize: 0.06, bevelThickness: 0.06, bevelSegments: 2 }); sg.translate(0, 0.15, -0.22);
      g.add(mesh(sg, m)); g.add(mesh(new T.TorusGeometry(0.28, 0.08, 10, 24), w, 0, 1.15, 0.3)); g.add(mesh(new T.BoxGeometry(0.12, 0.55, 0.1), w, 0, 0.66, 0.3));
      g.rotation.y = -0.5; return { g, h: 2.1, flash: [m] };
    },
    location(o) {
      const g = new T.Group(); const m = M('#01a88d', { r: 0.35 }), w = M('#ffffff');
      const c = mesh(new T.ConeGeometry(0.62, 1.3, 40), m, 0, 0.95); c.rotation.x = Math.PI; g.add(c); g.add(mesh(new T.SphereGeometry(0.66, 40, 24), m, 0, 1.75)); g.add(mesh(new T.SphereGeometry(0.26, 20, 12), w, 0, 1.78, 0.45));
      const ring = mesh(new T.TorusGeometry(0.9, 0.06, 8, 48), M('#5fe0c6', { e: '#5fe0c6', ei: 0.3 }), 0, 0.05); ring.rotation.x = Math.PI / 2; g.add(ring);
      return { g, h: 2.45, flash: [m], update(t) { g.children[1].position.y = 1.75 + Math.sin(t * 2.2) * 0.08; } };
    },
    sqs(o) {
      const g = new T.Group(); const ms = [M('#e7157b', { r: 0.4 }), M('#f0539c', { r: 0.4 }), M('#f78bbd', { r: 0.4 })];
      ms.forEach((m, i) => g.add(mesh(new T.BoxGeometry(1.9, 0.36, 1.2), m, 0, 0.2 + i * 0.5)));
      return { g, h: 1.4, flash: ms, update(t) { g.children.forEach((c, i) => { c.position.x = Math.sin(t * 1.5 + i) * 0.08; }); } };
    },
    appsync(o) {
      const g = new T.Group(); const m = M('#a23ee8', { r: 0.4 });
      g.add(mesh(new T.CylinderGeometry(1.15, 1.15, 0.8, 6), m, 0, 0.4)); g.add(mesh(new T.CylinderGeometry(0.55, 0.55, 0.9, 6), M('#e9d6ff'), 0, 0.45));
      return { g, h: 0.9, flash: [m] };
    },
    cloudwatch(o) {
      const g = new T.Group(); const m = M('#e7157b', { r: 0.4 });
      g.add(mesh(new T.BoxGeometry(2.6, 1.7, 0.2), m, 0, 1.75)); const scr = mesh(new T.PlaneGeometry(2.35, 1.45), new T.MeshBasicMaterial({ map: chartTex }), 0, 1.75, 0.11); g.add(scr);
      g.add(mesh(new T.CylinderGeometry(0.1, 0.1, 0.9, 12), m, 0, 0.45)); g.add(mesh(new T.CylinderGeometry(0.5, 0.6, 0.12, 24), m, 0, 0.06));
      g.rotation.y = o.ry || 0; return { g, h: 2.6, flash: [m] };
    },
    monitor(o) {
      const g = new T.Group(); const frame = M('#1c2233', { r: 0.35 });
      g.add(mesh(new T.BoxGeometry(4.3, 2.6, 0.18), frame, 0, 2.15)); g.add(mesh(new T.PlaneGeometry(4.05, 2.28), new T.MeshBasicMaterial({ map: imgTex(o.img) }), 0, 2.15, 0.1));
      g.add(mesh(new T.BoxGeometry(0.22, 0.9, 0.22), frame, 0, 0.45)); g.add(mesh(new T.BoxGeometry(1.4, 0.1, 0.8), frame, 0, 0.05));
      g.rotation.y = o.ry || 0; return { g, h: 3.5, flash: [frame] };
    },
    watch(o) {
      const g = new T.Group(); const body = M('#2a3142', { r: 0.3, m: 0.3 }), strap = M('#3b4357', { r: 0.6 });
      g.add(mesh(new T.BoxGeometry(1.25, 1.5, 0.4), body, 0, 1.45)); g.add(mesh(new T.PlaneGeometry(1.08, 1.3), new T.MeshBasicMaterial({ map: imgTex(o.img) }), 0, 1.45, 0.21));
      g.add(mesh(new T.BoxGeometry(0.95, 0.75, 0.22), strap, 0, 2.5, -0.05)); g.add(mesh(new T.BoxGeometry(0.95, 0.75, 0.22), strap, 0, 0.4, -0.05));
      const crown = mesh(new T.CylinderGeometry(0.1, 0.1, 0.18, 16), body, 0.7, 1.75); crown.rotation.z = Math.PI / 2; g.add(crown);
      g.rotation.y = o.ry || 0; return { g, h: 2.9, flash: [body] };
    },
    station(o) {
      const g = new T.Group(); const c = o.c || '#e0474c'; const pole = M('#c9cbe0'), head = M(c, { e: c, ei: 0.35 });
      g.add(mesh(new T.BoxGeometry(0.7, 0.35, 0.7), M('#ffffff'), 0, 0.18)); g.add(mesh(new T.CylinderGeometry(0.07, 0.07, 1.8, 12), pole, 0, 1.2)); g.add(mesh(new T.SphereGeometry(0.3, 24, 16), head, 0, 2.15));
      return { g, h: 2.5, flash: [head] };
    },
    cloud(o) {
      const g = new T.Group(); const m = M('#9db6ff', { r: 0.8, op: 0.95 }), m2 = M('#7fe0d0', { r: 0.8, op: 0.95 });
      [[0, 0, 0, 1.2, m], [1.2, -0.2, 0.2, 0.9, m], [-1.15, -0.25, 0.1, 0.85, m], [0.4, 0.55, -0.2, 0.8, m2], [-0.5, 0.35, 0.4, 0.7, m2]].forEach(([x, y, z, r, mm]) => g.add(mesh(new T.SphereGeometry(r, 32, 20), mm, x, y + 1.3, z)));
      return { g, h: 2.6, flash: [m, m2], update(t) { g.children.forEach((c, i) => { c.position.y += Math.sin(t * 1.3 + i) * 0.0; }); g.position.y += Math.sin(t * 1.1) * 0.15; } };
    },
    satellite(o) {
      const g = new T.Group(); const body = M('#d9dce8', { m: 0.4, r: 0.35 }), pan = M('#2f5fd6', { r: 0.3, m: 0.2 });
      const sat = new T.Group(); sat.add(mesh(new T.BoxGeometry(0.9, 0.9, 1.3), body)); sat.add(mesh(new T.BoxGeometry(2.2, 0.06, 0.9), pan, -1.6, 0, 0)); sat.add(mesh(new T.BoxGeometry(2.2, 0.06, 0.9), pan, 1.6, 0, 0));
      sat.add(mesh(new T.ConeGeometry(0.3, 0.5, 20), body, 0, -0.65, 0)); sat.position.y = 1.0; g.add(sat);
      return { g, h: 1.6, flash: [body], update(t) { sat.rotation.y = 0.3 + Math.sin(t * 0.6) * 0.25; sat.rotation.z = Math.sin(t * 0.8) * 0.08; } };
    },
    fire(o) {
      const g = new T.Group(); const m = M('#ff8a1f', { e: '#ff6a00', ei: 0.9, r: 0.6 }), m2 = M('#ffd34d', { e: '#ffb000', ei: 1.0 });
      [[0, 0, 1], [0.7, 0.3, 0.7], [-0.6, 0.4, 0.75]].forEach(([x, z, s], i) => { const f = mesh(new T.ConeGeometry(0.35 * s, 1.2 * s, 18), i ? m2 : m, x, 0.6 * s, z); g.add(f); });
      return { g, h: 1.3, flash: [m], update(t) { g.children.forEach((c, i) => { c.scale.y = 1 + Math.sin(t * 9 + i * 2) * 0.12; }); } };
    },
    hexmap(o) {
      const g = new T.Group(); const tiles = [];
      (o.cells || []).forEach(([x, z, aqi, c], i) => { const h = 0.25 + aqi / 230; const m = M(c, { r: 0.5, e: c, ei: 0.08 }); const t = mesh(new T.CylinderGeometry(0.62, 0.62, 1, 6), m, x, 0, z); t.userData = { h, i }; g.add(t); tiles.push(t); });
      return { g, h: 3.6, flash: tiles.map((t) => t.material), update(t, act, p) {
        tiles.forEach((tile) => { const k = E.out(clamp01((p * 1.6) - tile.userData.i * 0.05)); const h = Math.max(0.02, tile.userData.h * k); tile.scale.y = h; tile.position.y = h / 2; }); } };
    },
    plate(o) {
      const g = new T.Group(); const m = M(o.c || '#ffffff', { r: 0.9, e: o.c || '#ffffff', ei: o.ei != null ? o.ei : 0.42 });
      const b = new T.Mesh(new T.BoxGeometry(o.w, o.hh || 0.35, o.d), m); b.position.y = -(o.hh || 0.35) / 2; b.receiveShadow = true; g.add(b);
      const e = new T.LineSegments(new T.EdgesGeometry(b.geometry), new T.LineBasicMaterial({ color: o.edge || '#b9b1ee' })); e.position.copy(b.position); g.add(e);
      return { g, h: 0.1, flash: [m], plate: true };
    },

    // ---- Edify kinds ----
    screen(o) {
      const g = new T.Group(); const ink = M('#0a0a0a', { r: 0.5 }); const sh = M(o.c || '#2563eb', { r: 0.6 });
      const w = o.w || 4.0, h = o.h || 2.25;
      g.add(mesh(new T.BoxGeometry(w + 0.3, h + 0.3, 0.12), sh, 0.22, h / 2 + 0.38, -0.12));
      g.add(mesh(new T.BoxGeometry(w + 0.2, h + 0.2, 0.16), ink, 0, h / 2 + 0.5));
      g.add(mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: imgTex(o.img) }), 0, h / 2 + 0.5, 0.09));
      g.rotation.x = o.rx != null ? o.rx : -0.5; g.rotation.y = o.ry || 0; return { g, h: h + 0.8, flash: [ink, sh] };
    },
    db(o) {
      const g = new T.Group(); const m1 = M(o.c || '#0a0a0a', { r: 0.4 }), m2 = M(o.c2 || '#2563eb', { r: 0.35, e: o.c2 || '#2563eb', ei: 0.15 });
      for (let i = 0; i < 3; i++) { g.add(mesh(new T.CylinderGeometry(1.25, 1.25, 0.6, 48), m1, 0, 0.3 + i * 0.78)); g.add(mesh(new T.CylinderGeometry(1.27, 1.27, 0.1, 48), m2, 0, 0.65 + i * 0.78)); }
      return { g, h: 2.4, flash: [m1, m2] };
    },
    agents(o) {
      const g = new T.Group(); const cols = o.cols || ['#2563eb', '#16a34a', '#facc15', '#ef4444', '#8b5cf6']; const ms = cols.map((c) => M(c, { r: 0.45, e: c, ei: 0.08 }));
      const hub = M('#0a0a0a', { r: 0.4 });
      g.add(mesh(new T.BoxGeometry(1.0, 1.0, 1.0), hub, -3.6, 0.5, 0)); g.add(mesh(new T.BoxGeometry(1.0, 1.0, 1.0), hub, 3.6, 0.5, 0));
      const lanes = ms.map((m, i) => { const z = (i - 2) * 1.05; const b = mesh(new T.BoxGeometry(0.8, 0.8, 0.8), m, 0, 0.4, z); g.add(b); return b; });
      return { g, h: 1.2, flash: ms, update(t) { const sp = o.lane || []; lanes.forEach((b, i) => { const d = sp[i]; if (!d) return; const k = clamp01((t - d[0]) / Math.max(0.01, d[1] - d[0])); b.position.x = -2.6 + 5.2 * E.inOut(k); b.rotation.y = k * Math.PI; }); } };
    },
    gem(o) {
      const g = new T.Group(); const m = M(o.c || '#2563eb', { r: 0.25, m: 0.1, e: o.c || '#2563eb', ei: 0.2 });
      const s = mesh(new T.OctahedronGeometry(1.15, 0), m, 0, 1.4); s.scale.set(0.8, 1.25, 0.8); g.add(s);
      g.add(mesh(new T.CylinderGeometry(1.3, 1.45, 0.25, 6), M('#0a0a0a', { r: 0.5 }), 0, 0.12));
      return { g, h: 2.8, flash: [m], update(t) { s.rotation.y = t * 0.6; } };
    },
    rack(o) {
      const g = new T.Group(); const base = M('#0a0a0a', { r: 0.5 }); const n = o.n || 34; const cols = 7; const on = M('#facc15', { r: 0.4, e: '#facc15', ei: 0.25 }), off = M('#ffffff', { r: 0.6 });
      g.add(mesh(new T.BoxGeometry(4.6, 0.3, 3.4), base, 0, 0.15));
      const cells = []; for (let i = 0; i < n; i++) { const x = (i % cols - (cols - 1) / 2) * 0.62, z = (Math.floor(i / cols) - 2) * 0.62; const c = mesh(new T.BoxGeometry(0.46, 0.3, 0.46), i === (o.hot || 6) ? on : off, x, 0.45, z); g.add(c); cells.push(c); }
      return { g, h: 0.9, flash: [on], update(t) { cells.forEach((c, i) => { c.position.y = 0.45 + Math.max(0, Math.sin(t * 3 - i * 0.35)) * 0.06; }); } };
    },
    block(o) {
      const g = new T.Group(); const c = o.c || '#ffffff';
      const tex = canvasTex(512, 160, (x, w, h) => { x.fillStyle = c; x.fillRect(0, 0, w, h); x.fillStyle = o.tc || '#0a0a0a'; x.font = '800 64px Inter, Helvetica, Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(o.text || '', w / 2, h / 2 + 4); });
      const side = M(c, { r: 0.6 }); const top = M('#ffffff', { map: tex, r: 0.6 });
      const b = new T.Mesh(new T.BoxGeometry(o.w || 3.2, 0.55, 1.0), [side, side, top, side, side, side]); b.position.y = 0.28; b.castShadow = b.receiveShadow = true; g.add(b);
      { const ed = new T.LineSegments(new T.EdgesGeometry(b.geometry), new T.LineBasicMaterial({ color: '#0a0a0a' })); ed.position.copy(b.position); g.add(ed); }
      return { g, h: 0.6, flash: [side] };
    },
    anchor(o) { return { g: new T.Group(), h: 0, flash: [] }; },
  };

  window.Arch3D = {
    create(host, spec) {
      const W = 1920, H = 1080;
      const renderer = new T.WebGLRenderer({ canvas: host.querySelector('canvas'), antialias: true, alpha: true, preserveDrawingBuffer: true });
      renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap;
      renderer.outputColorSpace = T.SRGBColorSpace; renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
      const scene = new T.Scene();
      const cam = new T.PerspectiveCamera(spec.fov || 30, W / H, 0.5, 600);
      scene.add(new T.HemisphereLight('#ffffff', '#cfc8f0', 1.25));
      const key = new T.DirectionalLight('#fff6ea', 2.1); key.position.set(-18, 34, 22); key.castShadow = true;
      key.shadow.mapSize.set(2048, 2048); const sc = key.shadow.camera; sc.left = -45; sc.right = 45; sc.top = 35; sc.bottom = -35; sc.near = 1; sc.far = 120; key.shadow.bias = -0.0004; key.shadow.radius = 4;
      key.target.position.set(spec.center ? spec.center[0] : 0, 0, spec.center ? spec.center[2] : 0); scene.add(key); scene.add(key.target);
      const rim = new T.DirectionalLight('#b9c8ff', 0.6); rim.position.set(25, 14, -30); scene.add(rim);
      const ground = new T.Mesh(new T.PlaneGeometry(400, 400), new T.ShadowMaterial({ opacity: 0.16 })); ground.rotation.x = -Math.PI / 2; ground.position.y = spec.groundY != null ? spec.groundY : -0.36; ground.receiveShadow = true; scene.add(ground);

      const labelsEl = host.querySelector('.l3wrap');
      const objs = {};
      (spec.objects || []).forEach((o) => {
        const b = B[o.kind](o); b.o = o; b.g.position.set(o.p[0], o.p[1] || 0, o.p[2]); b.base = b.g.position.clone(); scene.add(b.g); objs[o.id] = b;
        if (o.label) {
          const d = document.createElement('div'); d.className = 'l3' + (o.label.small ? ' sm' : '') + (o.label.plain ? ' plain' : '');
          d.innerHTML = (o.label.icon ? `<img src="${o.label.icon}">` : (o.label.dot ? `<i style="background:${o.label.dot}"></i>` : '')) + `<div><div class="n">${o.label.name}</div>${o.label.sub ? `<div class="s">${o.label.sub}</div>` : ''}</div>`;
          labelsEl.appendChild(d); b.lab = d;
        }
      });
      const pipes = (spec.pipes || []).map((p) => {
        const a = objs[p.a], b = objs[p.b];
        const pa = new T.Vector3(a.o.p[0], (a.o.p[1] || 0) + (p.ya != null ? p.ya : a.h * 0.45), a.o.p[2]);
        const pb = new T.Vector3(b.o.p[0], (b.o.p[1] || 0) + (p.yb != null ? p.yb : b.h * 0.45), b.o.p[2]);
        const pts = [pa];
        (p.via || []).forEach((v) => pts.push(new T.Vector3(v[0], v[1], v[2])));
        if (!p.via) { const m = pa.clone().lerp(pb, 0.5); m.y = Math.max(pa.y, pb.y) + (p.lift != null ? p.lift : 1.2); pts.push(m); }
        pts.push(pb);
        const curve = new T.CatmullRomCurve3(pts, false, 'centripetal');
        const segs = 120, rad = 8;
        const geo = new T.TubeGeometry(curve, segs, p.r || 0.09, rad, false);
        const tube = new T.Mesh(geo, M(p.c || '#6d5ef5', { e: p.c || '#6d5ef5', ei: 0.35, r: 0.4 })); tube.castShadow = true; scene.add(tube);
        const n = p.n || 4; const pk = [];
        for (let i = 0; i < n; i++) { const s = new T.Mesh(new T.SphereGeometry(p.pr || 0.22, 18, 12), new T.MeshStandardMaterial({ color: '#ffffff', emissive: new T.Color(p.c || '#6d5ef5'), emissiveIntensity: 1.6 })); scene.add(s); pk.push(s); }
        return { p, curve, tube, pk, total: segs * rad * 6, segs, rad };
      });
      const waves = (spec.waves || []).map((w) => { const r = new T.Mesh(new T.RingGeometry(0.9, 1.05, 64), new T.MeshBasicMaterial({ color: w.c || '#2ccbf2', transparent: true, opacity: 0, side: T.DoubleSide })); r.rotation.x = -Math.PI / 2; scene.add(r); return { w, r }; });
      const v = new T.Vector3();
      const tanV = Math.tan((spec.fov || 30) * Math.PI / 360), tanH = tanV * W / H;
      const EXT = { screen: 2.3, db: 1.3, agents: 4.2, gem: 1.2, rack: 2.4, block: 1.7, lambdas: 2.1, monitor: 2.3, watch: 0.9, cloud: 2.0, satellite: 2.8, eventbridge: 1.6, ddb: 1.1, s3: 1.2, sqs: 1.0, apigw: 1.3, appsync: 1.2, location: 1.0, cognito: 1.0, lambda: 1.1, station: 0.45, hexmap: 3.3, cloudwatch: 1.4, fire: 1.0, anchor: 1.5 };
      function pointsOf(id) {
        const b = objs[id], o = b.o, P = [];
        if (b.plate) { const hw = o.w / 2, hd = o.d / 2; [[-hw, -hd], [hw, -hd], [-hw, hd], [hw, hd]].forEach(([x, z]) => P.push([o.p[0] + x, o.p[1] || 0, o.p[2] + z])); }
        else { const sc = o.scale || 1; const X = (EXT[o.kind] || 1.2) * sc; const y0 = o.p[1] || 0, top = y0 + b.h * sc + (o.label ? 1.9 : 0.4);
          [[-X, -X], [X, -X], [-X, X], [X, X]].forEach(([x, z]) => { P.push([o.p[0] + x, y0, o.p[2] + z]); P.push([o.p[0] + x, top, o.p[2] + z]); }); }
        return P;
      }
      (spec.cams || []).forEach((K) => {
        if (!K.frame) return;
        const P = [].concat(...K.frame.map(pointsOf));
        const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]; P.forEach((p) => p.forEach((x, i) => { mn[i] = Math.min(mn[i], x); mx[i] = Math.max(mx[i], x); }));
        const c = new T.Vector3((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2);
        const dir = new T.Vector3(...(K.dir || [-0.3, 0.6, 0.75])).normalize();
        const right = new T.Vector3().crossVectors(new T.Vector3(0, 1, 0), dir).normalize(); const up = new T.Vector3().crossVectors(dir, right).normalize();
        let d = 0; P.forEach((p) => { const q = new T.Vector3(...p).sub(c); const depth = q.dot(dir); d = Math.max(d, depth + Math.abs(q.dot(right)) / tanH, depth + Math.abs(q.dot(up)) / tanV); });
        d *= K.pad || 1.1;
        const tgt = c.clone().addScaledVector(up, -(K.shift != null ? K.shift : 0.16) * d * tanV);
        const pos = tgt.clone().addScaledVector(dir, d);
        K.pos = [pos.x, pos.y, pos.z]; K.tgt = [tgt.x, tgt.y, tgt.z];
      });
      function camAt(t) {
        const K = spec.cams; let i = 0; while (i + 1 < K.length && K[i + 1].t <= t) i++;
        let pos = K[i].pos, tgt = K[i].tgt;
        if (i > 0) { const k = E.inOut(clamp01((t - K[i].t) / (K[i].d || 1))); pos = lerp3(K[i - 1].pos, K[i].pos, k); tgt = lerp3(K[i - 1].tgt, K[i].tgt, k); }
        const ang = (spec.drift != null ? spec.drift : 0.008) * t; const dx = pos[0] - tgt[0], dz = pos[2] - tgt[2];
        const ca = Math.cos(ang), sa = Math.sin(ang);
        cam.position.set(tgt[0] + dx * ca - dz * sa, pos[1], tgt[2] + dx * sa + dz * ca); cam.lookAt(tgt[0], tgt[1], tgt[2]);
      }
      let last = 0;
      function render(t) {
        last = t; camAt(t); cam.updateMatrixWorld();
        Object.values(objs).forEach((b) => {
          const o = b.o, p = clamp01((t - o.t0) / (o.dur || 0.65));
          b.g.visible = p > 0;
          let s = b.plate ? 1 : Math.max(0.001, E.outBack(p)); let act = 0;
          (o.flash || []).forEach((f) => { const d = t - f; if (d >= 0 && d < 0.7) act = Math.max(act, Math.sin(Math.PI * d / 0.7)); });
          b.flash.forEach((m) => { m.emissiveIntensity = (m.userData.ei0 != null ? m.userData.ei0 : (m.userData.ei0 = m.emissiveIntensity)) + act * 0.55; });
          b.g.scale.setScalar(s * (1 + act * 0.1) * (o.scale || 1));
          b.g.position.set(b.base.x, b.base.y + (1 - E.out(p)) * (b.plate ? -3 : 3), b.base.z);
          if (b.update) b.update(t, act, clamp01((t - o.t0) / 1.2));
          if (b.lab) {
            const L = o.label; v.set(b.g.position.x + (L.dx || 0), b.g.position.y + b.h * (o.scale || 1) + (L.dy != null ? L.dy : 0.55), b.g.position.z + (L.dz || 0)).project(cam);
            const lt = L.t0 != null ? L.t0 : o.t0 + 0.25; let op = clamp01((t - lt) / 0.35); if (L.t1 != null) op *= 1 - clamp01((t - L.t1) / 0.3);
            if (v.z > 1) op = 0;
            b.lab.style.opacity = op.toFixed(3);
            b.lab.style.transform = `translate(${((v.x + 1) / 2 * W).toFixed(1)}px, ${((1 - v.y) / 2 * H).toFixed(1)}px) translate(-50%, -100%) scale(${(0.9 + 0.1 * E.out(op)).toFixed(3)})`;
          }
        });
        pipes.forEach((P) => {
          const p = P.p, k = clamp01((t - p.t0) / (p.d || 0.8));
          P.tube.visible = k > 0; P.tube.geometry.setDrawRange(0, Math.floor(P.segs * E.inOut(k)) * P.rad * 6);
          const t1 = p.t0 + (p.d || 0.8); const n = P.pk.length;
          P.pk.forEach((s, i) => {
            if (t < t1 || (p.until != null && t > p.until)) { s.visible = false; return; }
            const u = (((t - t1) * (p.sp || 0.55) + i / n) % 1 + 1) % 1; P.curve.getPointAt(u, s.position);
            s.visible = true; s.scale.setScalar(0.25 + 0.75 * Math.sin(Math.PI * u));
          });
        });
        waves.forEach(({ w, r }) => { const d = (t - w.t) / 1.1; if (d < 0 || d > 1) { r.visible = false; return; } r.visible = true; r.position.set(w.p[0], (w.p[1] || 0) + 0.05, w.p[2]); r.scale.setScalar(1 + d * (w.s || 3)); r.material.opacity = 0.75 * (1 - d); });
        renderer.render(scene, cam);
      }
      window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
      window.__hf.buildReady['arch3d-' + (spec.id || 'x')] = Promise.all(pending).then(() => new Promise((r) => setTimeout(() => { render(last); r(); }, 50)));
      return render;
    },
  };
})();

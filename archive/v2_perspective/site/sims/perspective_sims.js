// perspective_sims.js — Three live interactive simulations embedded in the Open Perspective page.
// Uses the exact UMD simulation engine from K2-thru-K5/sim.js (window.PushTFrustrationSim)
// and real Chipmunk2D recordings from K2_pymunk_port/replays.json.
(function () {
  'use strict';

  function drawBoxes(ctx, boxes, cx, cy, th, xf, fill, stroke, lineWidth, dashed) {
    const ct = Math.cos(th), st = Math.sin(th);
    ctx.save();
    if (dashed) ctx.setLineDash([5, 4]);
    for (let i = 0; i < boxes.length; i++) {
      const b = boxes[i];
      const corners = [
        [b.cx - b.hx, b.cy - b.hy],
        [b.cx + b.hx, b.cy - b.hy],
        [b.cx + b.hx, b.cy + b.hy],
        [b.cx - b.hx, b.cy + b.hy],
      ];
      ctx.beginPath();
      for (let k = 0; k < 4; k++) {
        const lx = corners[k][0], ly = corners[k][1];
        const p = xf(cx + ct * lx - st * ly, cy + st * lx + ct * ly);
        if (k === 0) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]);
      }
      ctx.closePath();
      if (fill) { ctx.fillStyle = fill; ctx.fill(); }
      if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lineWidth || 1.5; ctx.stroke(); }
    }
    ctx.restore();
  }

  function drawArena(canvas, Sim, world, agent, titleText) {
    const ctx = canvas.getContext('2d');
    const W = canvas.width, H = canvas.height;
    const d = devicePixelRatio || 1;
    ctx.clearRect(0, 0, W, H);

    // Subtle dark slate lab canvas so pads, touch cells, and trails pop in both light & dark modes
    ctx.fillStyle = '#11161f';
    ctx.fillRect(0, 0, W, H);

    const pad = 14 * d;
    const scale = Math.min((W - 2 * pad) / (2 * Sim.ARENA_X), (H - 2 * pad) / (2 * Sim.ARENA_Y));
    const mx = W / 2, my = H / 2 + 4 * d;
    const xf = (wx, wy) => [mx + wx * scale, my - wy * scale];

    // Arena frame
    const tl = xf(-Sim.ARENA_X, Sim.ARENA_Y), br = xf(Sim.ARENA_X, -Sim.ARENA_Y);
    ctx.fillStyle = '#161d29';
    ctx.fillRect(tl[0], tl[1], br[0] - tl[0], br[1] - tl[1]);
    ctx.strokeStyle = world.gustActive ? '#ef7d63' : '#2d3a4e';
    ctx.lineWidth = (world.gustActive ? 2.5 : 1.2) * d;
    ctx.strokeRect(tl[0], tl[1], br[0] - tl[0], br[1] - tl[1]);

    const boxes = world.shape.boxes;

    // Blue & Green pads (highlight active reward pad subtly with solid outline)
    const greenActive = world.rewardPad === 'green';
    drawBoxes(ctx, boxes, world.bluePad.x, world.bluePad.y, world.bluePad.th, xf,
      greenActive ? 'rgba(90,155,230,0.14)' : 'rgba(90,155,230,0.28)',
      greenActive ? 'rgba(106,168,232,0.45)' : 'rgba(106,168,232,0.92)',
      (greenActive ? 1.2 : 2.0) * d, greenActive);

    drawBoxes(ctx, boxes, world.greenPad.x, world.greenPad.y, world.greenPad.th, xf,
      greenActive ? 'rgba(88,184,176,0.26)' : 'rgba(88,184,176,0.13)',
      greenActive ? 'rgba(88,184,176,0.95)' : 'rgba(88,184,176,0.42)',
      (greenActive ? 2.0 : 1.2) * d, !greenActive);

    // Reward flash ring
    if (world.rewardFlash > 0) {
      const gp = xf(world.gx, world.gy);
      ctx.beginPath();
      ctx.arc(gp[0], gp[1], (0.34 + (1 - world.rewardFlash) * 0.25) * scale, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(121,196,135,${(world.rewardFlash * 0.85).toFixed(2)})`;
      ctx.lineWidth = 2.5 * d;
      ctx.stroke();
    }

    // Pusher trail
    const tr = world.pusherTrail;
    if (tr && tr.length > 1) {
      ctx.beginPath();
      for (let i = 0; i < tr.length; i++) {
        const p = xf(tr[i].x, tr[i].y);
        if (i === 0) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]);
      }
      ctx.strokeStyle = 'rgba(239,160,96,0.42)';
      ctx.lineWidth = 1.8 * d;
      ctx.stroke();
    }

    // Object body (tinted by physics regime)
    const rColors = {
      normal: ['rgba(186,214,242,0.25)', '#a8cbf0'],
      heavy_stem: ['rgba(236,192,116,0.28)', '#e8b861'],
      heavy_bar: ['rgba(238,148,108,0.28)', '#ef946c'],
      ice: ['rgba(146,226,246,0.26)', '#86def5'],
      swapped: ['rgba(196,158,242,0.28)', '#c49ef2'],
    };
    const rc = rColors[world.regime.id] || rColors.normal;
    drawBoxes(ctx, boxes, world.tx, world.ty, world.theta, xf, rc[0], rc[1], 1.8 * d, false);

    // Agent's touch cells subtly projected onto the object
    const ct = Math.cos(world.theta), st = Math.sin(world.theta);
    const cr = Math.max(1.8 * d, 0.024 * scale);
    for (let i = 0; i < agent.bumpGrid.length; i++) {
      const v = agent.bumpGrid[i];
      if (v <= 0.28) continue;
      const gx = i % Sim.GRID_N, gy = Math.floor(i / Sim.GRID_N);
      const loc = Sim.cellToLoc(gx, gy);
      const p = xf(world.tx + ct * loc.lx - st * loc.ly, world.ty + st * loc.lx + ct * loc.ly);
      ctx.fillStyle = `rgba(88,184,176,${Math.min(0.62, v * 0.65).toFixed(2)})`;
      ctx.beginPath();
      ctx.arc(p[0], p[1], cr, 0, Math.PI * 2);
      ctx.fill();
    }

    // Pusher disc
    const pp = xf(world.px, world.py);
    ctx.beginPath();
    ctx.arc(pp[0], pp[1], Sim.R_PUSH * scale, 0, Math.PI * 2);
    ctx.fillStyle = agent.estInContact ? '#f0866b' : '#c2452d';
    ctx.fill();
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 1.6 * d;
    ctx.stroke();

    // Top overlay label
    ctx.font = `600 ${10.5 * d}px system-ui, sans-serif`;
    ctx.fillStyle = 'rgba(232,230,225,0.92)';
    const hdr = titleText || `${world.shapeId} · Ch.${world.chapter} · ${world.regime.name}`;
    ctx.fillText(hdr, tl[0] + 7 * d, tl[1] + 14 * d);

    // Goal count badge top-right
    const gTxt = `Goals ${world.goalsScored} · IoU ${(world.iou * 100).toFixed(0)}%`;
    const gw = ctx.measureText(gTxt).width;
    ctx.fillStyle = '#79c487';
    ctx.fillText(gTxt, br[0] - gw - 7 * d, tl[1] + 14 * d);
  }

  function drawTouchMap(canvas, Sim, world, agent) {
    const ctx = canvas.getContext('2d');
    const W = canvas.width, H = canvas.height;
    const d = devicePixelRatio || 1;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#11161f';
    ctx.fillRect(0, 0, W, H);

    const pad = 16 * d;
    const span = 1.16; // local meters [-0.58, 0.58]
    const scale = Math.min(W - 2 * pad, H - 2 * pad) / span;
    const mx = W / 2, my = H / 2 + 6 * d;
    const xf = (lx, ly) => [mx + lx * scale, my - ly * scale];

    // Crosshairs
    ctx.strokeStyle = 'rgba(255,255,255,0.08)';
    ctx.lineWidth = 1 * d;
    ctx.beginPath();
    ctx.moveTo(pad, my); ctx.lineTo(W - pad, my);
    ctx.moveTo(mx, pad); ctx.lineTo(mx, H - pad);
    ctx.stroke();

    // Ghost ground-truth outline (faint dashed reference so reader can judge map accuracy)
    drawBoxes(ctx, world.shape.boxes, 0, 0, 0, xf, null, 'rgba(255,255,255,0.18)', 1.1 * d, true);

    // Agent's private bumpGrid cells
    const cellPx = Sim.GRID_CELL * scale * 0.92;
    let solidCount = 0;
    for (let i = 0; i < agent.bumpGrid.length; i++) {
      const v = agent.bumpGrid[i];
      if (v <= 0.16) continue;
      solidCount++;
      const gx = i % Sim.GRID_N, gy = Math.floor(i / Sim.GRID_N);
      const loc = Sim.cellToLoc(gx, gy);
      const p = xf(loc.lx, loc.ly);
      ctx.fillStyle = `rgba(88,184,176,${Math.min(0.92, 0.22 + v * 0.72).toFixed(2)})`;
      ctx.fillRect(p[0] - cellPx / 2, p[1] - cellPx / 2, cellPx, cellPx);
    }

    // Dijkstra planned circling path (local frame)
    if (agent.plannedPath && agent.plannedPath.length > 1) {
      ctx.beginPath();
      for (let i = 0; i < agent.plannedPath.length; i++) {
        const p = xf(agent.plannedPath[i][0], agent.plannedPath[i][1]);
        if (i === 0) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]);
      }
      ctx.strokeStyle = 'rgba(228,180,87,0.75)';
      ctx.lineWidth = 1.6 * d;
      ctx.stroke();
    }

    // Learned affordances (STM amber, LTM green)
    let ltmCount = 0;
    for (let i = 0; i < agent.affordances.length; i++) {
      const a = agent.affordances[i];
      const isLtm = (a.strength || 0) >= 0.72;
      if (isLtm) ltmCount++;
      const p = xf(a.rx, a.ry);
      ctx.beginPath();
      ctx.arc(p[0], p[1], (isLtm ? 4.4 : 3.2) * d, 0, Math.PI * 2);
      ctx.fillStyle = isLtm ? '#79c487' : '#e4b457';
      ctx.fill();
      ctx.strokeStyle = '#11161f';
      ctx.lineWidth = 1 * d;
      ctx.stroke();
    }

    // Current pusher in local object frame
    const dx = world.px - world.tx, dy = world.py - world.ty;
    const ct = Math.cos(world.theta), st = Math.sin(world.theta);
    const plx = ct * dx + st * dy, ply = -st * dx + ct * dy;
    const pp = xf(plx, ply);
    ctx.beginPath();
    ctx.arc(pp[0], pp[1], 5 * d, 0, Math.PI * 2);
    ctx.fillStyle = '#ef7d63';
    ctx.fill();
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 1.3 * d;
    ctx.stroke();

    // Header
    ctx.font = `600 ${11 * d}px system-ui, sans-serif`;
    ctx.fillStyle = 'rgba(232,230,225,0.92)';
    ctx.fillText(`Touch Map (${solidCount} cells · ${ltmCount}/${agent.affordances.length} LTM)`, 10 * d, 16 * d);
  }

  // =========================================================================
  // SIM 1: Blank-Slate Coaching & Zero-Edit Unseen Shapes (K1 & K3)
  // =========================================================================
  function mountSimCoaching() {
    const root = document.getElementById('sim-coaching');
    if (!root || !window.PushTFrustrationSim) return;
    const Sim = window.PushTFrustrationSim;

    root.append(NB.legend([
      ['dot', '#c2452d', 'Pusher'],
      ['bar', '#58b8b0', 'Touch cells / Green pad'],
      ['dot', '#79c487', 'LTM push spot'],
      ['dot', '#e4b457', 'STM spot / Dijkstra path'],
      ['dash', '#6aa8e8', 'Blue distractor pad'],
    ]));

    const views = NB.el('div', { class: 'sim-views even' });
    const cArena = NB.el('canvas', { class: 'sim-world' });
    const cMap = NB.el('canvas', { class: 'sim-world' });
    views.append(cArena, cMap);
    root.append(views);

    const readout = NB.el('div', { class: 'sim-readout' }, 'Initializing...');
    root.append(readout);

    const panel = NB.el('div', { class: 'sim-panel' });
    root.append(panel);

    let seed = 5001, shapeId = 'T', chMode = 'auto', speed = 2, paused = false;
    let world, agent;

    function reset(blank) {
      const startCh = chMode === 'auto' ? 1 : parseInt(chMode, 10);
      world = Sim.createWorld(seed, { shapeId, startChapter: startCh, curriculumEnabled: chMode === 'auto', regimeIdx: 0 });
      if (blank || !agent) {
        agent = Sim.createAgent({ oracleGoal: false, enableFrustration: true, coastingBoundedJolt: true });
      }
    }

    NB.select(panel, {
      label: 'Object shape',
      value: 'T',
      options: [
        ['T', 'T-Block (reference)'],
        ['L', 'L-Block (unseen elbow)'],
        ['C', 'C-Bracket (unseen concave)'],
        ['U', 'U-Fork (unseen fork)'],
        ['I', 'I-Beam (unseen dogbone)'],
      ],
      onInput: v => { shapeId = v; reset(true); },
    });

    NB.select(panel, {
      label: 'Coaching',
      value: 'auto',
      options: [
        ['auto', 'Auto Textbook (Ch.1 → Ch.5)'],
        ['1', 'Ch.1 · 1-Tap Shaping'],
        ['2', 'Ch.2 · Slide & Sight'],
        ['3', 'Ch.3 · Spin & Pivot'],
        ['4', 'Ch.4 · Weak-Spot Drills'],
        ['5', 'Ch.5 · Physics Switches'],
      ],
      onInput: v => { chMode = v; if (v === 'auto') { world.curriculumEnabled = true; Sim.setChapter(world, 1); } else { world.curriculumEnabled = false; Sim.setChapter(world, parseInt(v, 10)); } },
    });

    NB.slider(panel, {
      label: 'Sim speed',
      min: 1, max: 6, step: 1, value: 2,
      fmt: v => `${v}×`,
      onInput: v => { speed = v; },
    });

    const btnRow = NB.el('div', { class: 'ctl-buttons' });
    NB.button(btnRow, 'Blank Slate Reset', () => reset(true)).className = 'primary';
    NB.button(btnRow, 'Swap Reward Pad', () => Sim.flipRewardPad(world));
    NB.button(btnRow, 'New Seed', () => { seed += 19; reset(true); });
    const pauseBtn = NB.button(btnRow, 'Pause', () => { paused = !paused; pauseBtn.textContent = paused ? 'Resume' : 'Pause'; });
    panel.append(btnRow);

    reset(true);
    let raf = 0;

    function tick() {
      raf = requestAnimationFrame(tick);
      if (!paused) {
        for (let k = 0; k < speed; k++) Sim.stepEpisode(world, agent, Sim.DT);
      }
      drawArena(cArena, Sim, world, agent);
      drawTouchMap(cMap, Sim, world, agent);
      const gm = agent.goalModel;
      readout.textContent =
        `seed=${seed} | t=${world.time.toFixed(1)}s | shape=${world.shapeId} | Ch.${world.chapter} (${world.drillLabel}) | ` +
        `pad=${world.rewardPad} (goalConf=${(gm.confidence * 100).toFixed(0)}%) | cards=${agent.slots.length} | skills=${agent.skills.length} | ` +
        `goals=${world.goalsScored} (full=${world.fullGoalsScored})`;
    }

    function fitAll() { NB.fit(cArena); NB.fit(cMap); }
    addEventListener('resize', fitAll);
    NB.whenVisible(root, () => { fitAll(); if (!raf) tick(); }, () => { cancelAnimationFrame(raf); raf = 0; });
  }

  // =========================================================================
  // SIM 2: Multi-Slot Physics Memory vs. Single-Slot Fast RLS (K5)
  // =========================================================================
  function mountSimMemory() {
    const root = document.getElementById('sim-memory');
    if (!root || !window.PushTFrustrationSim) return;
    const Sim = window.PushTFrustrationSim;

    root.append(NB.legend([
      ['line', '#2b6fb3', 'Left: Multi-Slot Physics Bank (Full)'],
      ['line', '#c2452d', 'Right: Selected Ablation Rival'],
      ['bar', '#e4b457', 'Regime switch / Surprise'],
    ]));

    const views = NB.el('div', { class: 'sim-views even' });
    const cLeft = NB.el('canvas', { class: 'sim-world' });
    const cRight = NB.el('canvas', { class: 'sim-world' });
    views.append(cLeft, cRight);
    root.append(views);

    const cStrip = NB.el('canvas', { class: 'sim-strip' });
    root.append(cStrip);
    const strip = new NB.StripChart(cStrip, [
      { name: 'Left (Full Bank) goals', color: '#2b6fb3', max: 12, fmt: v => v.toFixed(0) },
      { name: 'Right (Rival) goals', color: '#c2452d', max: 12, fmt: v => v.toFixed(0) },
    ], 180);

    const readout = NB.el('div', { class: 'sim-readout' }, 'Initializing...');
    root.append(readout);

    const panel = NB.el('div', { class: 'sim-panel' });
    root.append(panel);

    let seed = 5001, rivalKey = 'single_rls', regimeMode = 'cycle', speed = 3, paused = false;
    let wL, aL, wR, aR, nextSwitchT = 45, cycleStep = 0;
    const cycleOrder = [0, 1, 2, 3]; // Normal -> Heavy Stem -> Heavy Bar -> Casters+Ice

    const RIVAL_META = {
      single_rls: { label: 'Single-Slot Fast RLS', opts: { enableMultiSlot: false } },
      no_bf: { label: 'w/o Boredom + Focus', opts: { enableBoredom: false, enableFocus: false } },
      no_frust: { label: 'w/o Frustration (Demo 09 eq.)', opts: { enableFrustration: false } },
      no_skills: { label: 'w/o Procedural Skills', opts: { enableSkills: false } },
    };

    function reset() {
      cycleStep = 0;
      nextSwitchT = 45;
      const r0 = regimeMode === 'cycle' ? 0 : parseInt(regimeMode, 10);
      wL = Sim.createWorld(seed, { shapeId: 'T', curriculumEnabled: false, regimeIdx: r0 });
      wR = Sim.createWorld(seed, { shapeId: 'T', curriculumEnabled: false, regimeIdx: r0 });
      aL = Sim.createAgent({ oracleGoal: true, enableFrustration: true, coastingBoundedJolt: true });
      aR = Sim.createAgent(Object.assign({ oracleGoal: true, enableFrustration: true, coastingBoundedJolt: true }, RIVAL_META[rivalKey].opts));
      strip.clear();
      strip.series[1].name = `Right (${RIVAL_META[rivalKey].label}) goals`;
    }

    NB.select(panel, {
      label: 'Right rival',
      value: 'single_rls',
      options: [
        ['single_rls', 'Single-Slot Fast RLS (K5: 0.83 vs 6.97)'],
        ['no_bf', 'w/o Boredom + Focus (K5: 2.13 vs 6.97)'],
        ['no_frust', 'w/o Frustration / Demo 09 (K4: 7.83 vs 6.97)'],
        ['no_skills', 'w/o Procedural Skills (K5: 6.27 vs 6.97)'],
      ],
      onInput: v => { rivalKey = v; reset(); },
    });

    NB.select(panel, {
      label: 'Physics',
      value: 'cycle',
      options: [
        ['cycle', 'Auto 4-Regime Cycle (every 45 s)'],
        ['0', 'Normal Block'],
        ['1', 'Weighted Tip (Heavy Stem)'],
        ['2', 'Weighted Base (Heavy Bar)'],
        ['3', 'Casters + Ice'],
      ],
      onInput: v => {
        regimeMode = v;
        if (v !== 'cycle') {
          const ri = parseInt(v, 10);
          Sim.setRegime(wL, ri); Sim.setRegime(wR, ri);
        }
      },
    });

    NB.slider(panel, {
      label: 'Sim speed',
      min: 1, max: 8, step: 1, value: 3,
      fmt: v => `${v}×`,
      onInput: v => { speed = v; },
    });

    const btnRow = NB.el('div', { class: 'ctl-buttons' });
    NB.button(btnRow, 'Next Regime Now', () => {
      cycleStep = (cycleStep + 1) % cycleOrder.length;
      const ri = cycleOrder[cycleStep];
      Sim.setRegime(wL, ri); Sim.setRegime(wR, ri);
      nextSwitchT = wL.time + 45;
    }).className = 'primary';
    NB.button(btnRow, 'Trigger Gust (Both)', () => { Sim.triggerGust(wL); Sim.triggerGust(wR); });
    NB.button(btnRow, 'Reset', () => reset());
    NB.button(btnRow, 'New Seed', () => { seed += 19; reset(); });
    const pauseBtn = NB.button(btnRow, 'Pause', () => { paused = !paused; pauseBtn.textContent = paused ? 'Resume' : 'Pause'; });
    panel.append(btnRow);

    reset();
    let raf = 0, frameCount = 0;

    function tick() {
      raf = requestAnimationFrame(tick);
      if (!paused) {
        for (let k = 0; k < speed; k++) {
          Sim.stepEpisode(wL, aL, Sim.DT);
          Sim.stepEpisode(wR, aR, Sim.DT);
          if (regimeMode === 'cycle' && wL.time >= nextSwitchT) {
            cycleStep = (cycleStep + 1) % cycleOrder.length;
            const ri = cycleOrder[cycleStep];
            Sim.setRegime(wL, ri); Sim.setRegime(wR, ri);
            nextSwitchT += 45;
          }
        }
        frameCount++;
        if (frameCount % 6 === 0) {
          strip.push(wL.time, [wL.goalsScored, wR.goalsScored]);
        }
      }
      drawArena(cLeft, Sim, wL, aL, `Full Bank (${aL.slots.length} cards) · ${wL.regime.name}`);
      drawArena(cRight, Sim, wR, aR, `${RIVAL_META[rivalKey].label} (${aR.slots.length} card${aR.slots.length === 1 ? '' : 's'})`);
      strip.draw();
      readout.textContent =
        `seed=${seed} | t=${wL.time.toFixed(1)}s | regime=${wL.regime.name} | ` +
        `Full Bank: ${wL.goalsScored} goals (${aL.slots.length} cards) vs. ${RIVAL_META[rivalKey].label}: ${wR.goalsScored} goals`;
    }

    function fitAll() { NB.fit(cLeft); NB.fit(cRight); NB.fit(cStrip); }
    addEventListener('resize', fitAll);
    NB.whenVisible(root, () => { fitAll(); if (!raf) tick(); }, () => { cancelAnimationFrame(raf); raf = 0; });
  }

  // =========================================================================
  // SIM 3: K2 Native Chipmunk2D PushT-v0 Replay Viewer (0 Wrench Sensor)
  // =========================================================================
  function mountSimPymunk() {
    const root = document.getElementById('sim-pymunk');
    if (!root) return;

    root.append(NB.legend([
      ['dot', '#c2452d', 'Kinematic Pusher (R=15 px)'],
      ['bar', '#58b8b0', 'Target T (>95% Shapely overlap)'],
      ['bar', '#6aa8e8', 'T-Block (Chipmunk2D 7.0.3)'],
      ['dot', '#e4b457', 'Learned touch cells & 48 affordances'],
    ]));

    const views = NB.el('div', { class: 'sim-views even' });
    const cArena = NB.el('canvas', { class: 'sim-square' });
    const cMind = NB.el('canvas', { class: 'sim-square' });
    views.append(cArena, cMind);
    root.append(views);

    const readout = NB.el('div', { class: 'sim-readout' }, 'Loading real Chipmunk2D recordings (K2_pymunk_port/replays.json)...');
    root.append(readout);

    const panel = NB.el('div', { class: 'sim-panel' });
    root.append(panel);

    const TEE_V1 = [[-60, 30], [60, 30], [60, 0], [-60, 0]];
    const TEE_V2 = [[-15, 30], [-15, 120], [15, 120], [15, 30]];

    function drawTee(ctx, x, y, ang, sc, ox, oy, fill, stroke, lw, dashed) {
      const ca = Math.cos(ang), sa = Math.sin(ang);
      ctx.save();
      if (dashed) ctx.setLineDash([5, 4]);
      for (const poly of [TEE_V1, TEE_V2]) {
        ctx.beginPath();
        for (let i = 0; i < poly.length; i++) {
          const lx = poly[i][0], ly = poly[i][1];
          const wx = x + ca * lx - sa * ly;
          const wy = y + sa * lx + ca * ly;
          const px = ox + wx * sc, py = oy + wy * sc;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.closePath();
        if (fill) { ctx.fillStyle = fill; ctx.fill(); }
        if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
      }
      ctx.restore();
    }

    let data = null, track = 'stationary_replays', epIdx = 0, frameFloat = 0, speed = 1.0, paused = false;
    let epSelect = null, raf = 0, loaded = false;

    function curList() { return (data && data[track]) ? data[track] : []; }
    function curEp() { const l = curList(); return l[Math.min(epIdx, l.length - 1)] || null; }

    function populateEpisodes() {
      if (!epSelect) return;
      const sel = epSelect;
      sel.innerHTML = '';
      const list = curList();
      list.forEach((ep, i) => {
        const opt = document.createElement('option');
        opt.value = String(i);
        const tag = ep.success ? '✓' : '·';
        opt.textContent = `${tag} ${ep.label || ('Ep ' + (i + 1))} (max ${(ep.max_cov * 100).toFixed(1)}%, ${ep.steps} steps)`;
        sel.append(opt);
      });
      epIdx = 0;
      frameFloat = 0;
    }

    function drawFrame() {
      const ep = curEp();
      if (!ep || !ep.frames || !ep.frames.length) return;
      const fIdx = Math.min(ep.frames.length - 1, Math.floor(frameFloat));
      const f = ep.frames[fIdx]; // [ax, ay, bx, by, ba, cov, ...]
      const d = devicePixelRatio || 1;

      // Left: Chipmunk2D 512x512 arena
      const ctx = cArena.getContext('2d');
      const W = cArena.width, H = cArena.height;
      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = '#11161f';
      ctx.fillRect(0, 0, W, H);
      const pad = 12 * d;
      const sc = Math.min(W - 2 * pad, H - 2 * pad) / 512;
      const ox = (W - 512 * sc) / 2, oy = (H - 512 * sc) / 2;

      ctx.fillStyle = '#161d29';
      ctx.fillRect(ox, oy, 512 * sc, 512 * sc);
      ctx.strokeStyle = '#2d3a4e';
      ctx.lineWidth = 1.2 * d;
      ctx.strokeRect(ox, oy, 512 * sc, 512 * sc);

      // Goal T at [256, 256, pi/4]
      drawTee(ctx, 256, 256, Math.PI / 4, sc, ox, oy, 'rgba(88,184,176,0.22)', 'rgba(88,184,176,0.9)', 1.8 * d, false);

      // Trail
      const t0 = Math.max(0, fIdx - 40);
      if (fIdx > t0) {
        ctx.beginPath();
        for (let k = t0; k <= fIdx; k++) {
          const fk = ep.frames[k];
          const px = ox + fk[0] * sc, py = oy + fk[1] * sc;
          if (k === t0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.strokeStyle = 'rgba(239,160,96,0.5)';
        ctx.lineWidth = 1.8 * d;
        ctx.stroke();
      }

      // Live T-block
      drawTee(ctx, f[2], f[3], f[4], sc, ox, oy, 'rgba(106,168,232,0.28)', '#8db4e6', 1.8 * d, false);

      // Pusher
      ctx.beginPath();
      ctx.arc(ox + f[0] * sc, oy + f[1] * sc, 15 * sc, 0, Math.PI * 2);
      ctx.fillStyle = '#c2452d';
      ctx.fill();
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 1.5 * d;
      ctx.stroke();

      // Overlay
      ctx.font = `600 ${11 * d}px system-ui, sans-serif`;
      ctx.fillStyle = '#e8e6e1';
      ctx.fillText(`Chipmunk2D 7.0.3 · step ${fIdx + 1}/${ep.frames.length}`, ox + 8 * d, oy + 16 * d);
      const covTxt = `Shapely cov: ${(f[5] * 100).toFixed(1)}%`;
      const cw = ctx.measureText(covTxt).width;
      ctx.fillStyle = f[5] >= 0.95 ? '#79c487' : '#e4b457';
      ctx.fillText(covTxt, ox + 512 * sc - cw - 8 * d, oy + 16 * d);

      // Right: Agent's private local touch map + affordances
      const mctx = cMind.getContext('2d');
      const MW = cMind.width, MH = cMind.height;
      mctx.clearRect(0, 0, MW, MH);
      mctx.fillStyle = '#11161f';
      mctx.fillRect(0, 0, MW, MH);
      const msc = Math.min(MW, MH) / 360;
      const mcx = MW / 2, mcy = MH / 2 - 22 * msc;

      mctx.strokeStyle = 'rgba(255,255,255,0.08)';
      mctx.lineWidth = 1 * d;
      mctx.beginPath();
      mctx.moveTo(0, mcy); mctx.lineTo(MW, mcy);
      mctx.moveTo(mcx, 0); mctx.lineTo(mcx, MH);
      mctx.stroke();

      // Reference outline (hidden from agent)
      drawTee(mctx, 0, 0, 0, msc, mcx, mcy, null, 'rgba(255,255,255,0.20)', 1.1 * d, true);

      const mind = ep.mind_end || {};
      const cells = mind.cells || data.learned_solid_cells || [];
      const affs = mind.affs || data.learned_affordances || [];

      for (let i = 0; i < cells.length; i++) {
        const c = cells[i];
        const px = mcx + c[0] * msc, py = mcy + c[1] * msc;
        const cs = 10 * msc;
        mctx.fillStyle = `rgba(88,184,176,${Math.min(0.85, 0.25 + (c[2] || 0.5) * 0.65).toFixed(2)})`;
        mctx.fillRect(px - cs / 2, py - cs / 2, cs, cs);
      }
      for (let i = 0; i < affs.length; i++) {
        const a = affs[i];
        const px = mcx + a[0] * msc, py = mcy + a[1] * msc;
        mctx.beginPath();
        mctx.arc(px, py, 3.3 * d, 0, Math.PI * 2);
        mctx.fillStyle = '#e4b457';
        mctx.fill();
      }

      // Pusher in local T frame
      const dx = f[0] - f[2], dy = f[1] - f[3];
      const ca = Math.cos(-f[4]), sa = Math.sin(-f[4]);
      const plx = ca * dx - sa * dy, ply = sa * dx + ca * dy;
      mctx.beginPath();
      mctx.arc(mcx + plx * msc, mcy + ply * msc, 5 * d, 0, Math.PI * 2);
      mctx.fillStyle = '#ef7d63';
      mctx.fill();
      mctx.strokeStyle = '#fff';
      mctx.lineWidth = 1.2 * d;
      mctx.stroke();

      mctx.font = `600 ${11 * d}px system-ui, sans-serif`;
      mctx.fillStyle = '#e8e6e1';
      mctx.fillText(`Learned Touch Map (${cells.length} cells · ${affs.length} affordances)`, 10 * d, 16 * d);

      readout.textContent =
        `${ep.label || 'Episode'} (seed=${ep.seed}) | step=${fIdx + 1}/${ep.frames.length} | ` +
        `cov=${(f[5] * 100).toFixed(1)}% (max ${(ep.max_cov * 100).toFixed(1)}%) | ` +
        `result=${ep.success ? 'PASS (>95%)' : 'below 95%'} | 5D state only (0 wrench sensor)`;
    }

    NB.select(panel, {
      label: 'Track',
      value: 'stationary_replays',
      options: [
        ['blank_slate_replays', 'Blank-Slate Learning Arc (Train Ep 1→15)'],
        ['stationary_replays', 'Held-Out Stationary PushT-v0 (88% >95%)'],
        ['shifted_replays', 'Live Shifted CoG (0,45)→(0,85) (45% >95%)'],
      ],
      onInput: v => { track = v; populateEpisodes(); },
    });

    const epWrap = NB.el('label', { class: 'ctl' }, NB.el('span', { class: 'ctl-name' }, 'Episode'));
    epSelect = NB.el('select');
    epSelect.addEventListener('change', () => { epIdx = parseInt(epSelect.value, 10) || 0; frameFloat = 0; });
    epWrap.append(epSelect);
    panel.append(epWrap);

    NB.slider(panel, {
      label: 'Playback',
      min: 0.25, max: 3, step: 0.25, value: 1,
      fmt: v => `${v.toFixed(2)}×`,
      onInput: v => { speed = v; },
    });

    const btnRow = NB.el('div', { class: 'ctl-buttons' });
    const playBtn = NB.button(btnRow, 'Pause', () => { paused = !paused; playBtn.textContent = paused ? 'Play' : 'Pause'; });
    playBtn.className = 'primary';
    NB.button(btnRow, 'Restart Episode', () => { frameFloat = 0; });
    panel.append(btnRow);

    function tick() {
      raf = requestAnimationFrame(tick);
      if (!data) return;
      const ep = curEp();
      if (ep && !paused) {
        frameFloat += 0.28 * speed; // ~17 Hz playback of 10 Hz physics steps
        if (frameFloat >= ep.frames.length + 18) frameFloat = 0;
      }
      drawFrame();
    }

    function ensureLoaded() {
      if (loaded) return;
      loaded = true;
      fetch('../../K2_pymunk_port/replays.json')
        .then(r => r.json())
        .then(j => { data = j; populateEpisodes(); drawFrame(); })
        .catch(err => { readout.textContent = 'Could not load K2_pymunk_port/replays.json (' + err.message + '). Open full viewer at K2_pymunk_port/.'; });
    }

    function fitAll() { NB.fit(cArena); NB.fit(cMind); }
    addEventListener('resize', fitAll);
    NB.whenVisible(root, () => { fitAll(); ensureLoaded(); if (!raf) tick(); }, () => { cancelAnimationFrame(raf); raf = 0; });
  }

  addEventListener('DOMContentLoaded', () => {
    mountSimCoaching();
    mountSimMemory();
    mountSimPymunk();
  });
})();

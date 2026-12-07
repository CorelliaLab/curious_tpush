#!/usr/bin/env node
/**
 * Searches real zero-oracle runs of K2-thru-K5/sim.js for three standout behavioral moments
 * to render as crisp looping GIFs (plus GIF 2 comes directly from K2_pymunk_port/replays.json):
 *   1. gif_sweep_circle: Large sweeping concave circling maneuver + follow-through push
 *   2. gif_touch_sculpt: Blank-slate unseen U-Fork sculpting its own local touch map from 0 cells
 *   3. gif_gust_recover: Live dynamics shift (Heavy Bar) + wind gust recovery & card spawn
 *
 * Writes /tmp/curious_gif_moments.json.
 */
'use strict';

const fs = require('fs');
const Sim = require('../K2-thru-K5/sim.js');

function pack(w, a, tr, includeCells) {
  const f = {
    t: +w.time.toFixed(2),
    px: +w.px.toFixed(3), py: +w.py.toFixed(3),
    tx: +w.tx.toFixed(3), ty: +w.ty.toFixed(3), th: +w.theta.toFixed(3),
    gp: [+w.greenPad.x.toFixed(3), +w.greenPad.y.toFixed(3), +w.greenPad.th.toFixed(3)],
    bp: [+w.bluePad.x.toFixed(3), +w.bluePad.y.toFixed(3), +w.bluePad.th.toFixed(3)],
    pad: w.rewardPad === 'green' ? 0 : 1,
    ch: w.chapter,
    reg: w.regime.name,
    regId: w.regime.id,
    iou: +w.iou.toFixed(3),
    goals: w.goalsScored,
    slots: a.slots.length,
    surp: +(a.surprise || 0).toFixed(2),
    focus: +(a.focus || 0).toFixed(2),
    ic: a.estInContact ? 1 : 0,
    rf: +(w.rewardFlash || 0).toFixed(2),
    gust: w.gustActive ? 1 : 0,
    tr: tr.slice(),
    path: (a.plannedPath || []).map(p => [+p[0].toFixed(3), +p[1].toFixed(3)]),
  };
  if (includeCells) {
    const cells = [];
    for (let i = 0; i < a.bumpGrid.length; i++) {
      const v = a.bumpGrid[i];
      if (v > 0.22) {
        const loc = Sim.cellToLoc(i % Sim.GRID_N, Math.floor(i / Sim.GRID_N));
        cells.push([+loc.lx.toFixed(3), +loc.ly.toFixed(3), +v.toFixed(2)]);
      }
    }
    f.cells = cells;
    f.affs = a.affordances.map(af => [+af.rx.toFixed(3), +af.ry.toFixed(3), (af.strength || 0) >= 0.72 ? 1 : 0]);
  }
  return f;
}

function pushTr(tr, w, maxL) {
  tr.push([+w.px.toFixed(3), +w.py.toFixed(3)]);
  if (tr.length > maxL) tr.shift();
}

// ---------- 1. Large sweeping concave circling around T-block + push to goal ----------
console.log('Finding standout sweeping circling maneuver...');
const w1 = Sim.createWorld(5001, { shapeId: 'T', startChapter: 3, curriculumEnabled: false, regimeIdx: 0 });
const a1 = Sim.createAgent({ oracleGoal: true, enableFrustration: false });
const all1 = [];
const tr1 = [];
for (let step = 0; step < 60 * 95; step++) {
  Sim.stepEpisode(w1, a1, Sim.DT);
  if (step % 2 === 0) pushTr(tr1, w1, 60);
  if (step % 4 === 0) all1.push(pack(w1, a1, tr1, false));
}
// Score 6-second windows (90 sampled frames) for: big sweeping pusher arc (high path length + angle sweep around object) AND goal scored or high IoU improvement!
const win = 96; // 6.4 s real-time -> ~4.8 s at 20 fps (1.33x smooth!)
let bestIdx = 150, bestScore = -1;
for (let i = 120; i < all1.length - win; i += 6) {
  let pathLen = 0, plannedTicks = 0, goalDelta = all1[i + win - 1].goals - all1[i].goals;
  let maxIou = 0;
  let angSweep = 0;
  let prevAng = Math.atan2(all1[i].py - all1[i].ty, all1[i].px - all1[i].tx);
  for (let k = i + 1; k < i + win; k++) {
    pathLen += Math.hypot(all1[k].px - all1[k - 1].px, all1[k].py - all1[k - 1].py);
    if (all1[k].path.length >= 4) plannedTicks++;
    if (all1[k].iou > maxIou) maxIou = all1[k].iou;
    const ang = Math.atan2(all1[k].py - all1[k].ty, all1[k].px - all1[k].tx);
    let da = ang - prevAng;
    while (da > Math.PI) da -= 2 * Math.PI;
    while (da < -Math.PI) da += 2 * Math.PI;
    angSweep += Math.abs(da);
    prevAng = ang;
  }
  const sc = angSweep * 2.5 + pathLen * 1.4 + plannedTicks * 0.12 + (goalDelta > 0 ? 12.0 : maxIou * 4.0);
  if (sc > bestScore) { bestScore = sc; bestIdx = i; }
}
const sweepFrames = all1.slice(bestIdx, bestIdx + win);
console.log(`  Sweep clip: t=${sweepFrames[0].t}s..${sweepFrames[sweepFrames.length - 1].t}s (${sweepFrames.length} frames, score=${bestScore.toFixed(1)}, goals=${sweepFrames[0].goals}->${sweepFrames[sweepFrames.length - 1].goals})`);

// ---------- 2. Blank-slate unseen U-Fork sculpting its own touch silhouette ----------
console.log('Recording blank-slate unseen U-Fork touch sculpting...');
const w2 = Sim.createWorld(5020, { shapeId: 'U', startChapter: 1, curriculumEnabled: true, regimeIdx: 0 });
const a2 = Sim.createAgent({ oracleGoal: false, enableFrustration: false });
const sculptFrames = [];
const tr2 = [];
// 54 seconds -> ~110 frames (plays in 5.5 s @ 20 fps)
for (let step = 0; step < 60 * 54; step++) {
  Sim.stepEpisode(w2, a2, Sim.DT);
  if (step % 3 === 0) pushTr(tr2, w2, 42);
  if (step % 30 === 0) sculptFrames.push(pack(w2, a2, tr2, true));
}
console.log(`  U-Fork sculpt clip: ${sculptFrames.length} frames, cells 0 -> ${sculptFrames[sculptFrames.length - 1].cells.length}, goals=${w2.goalsScored}`);

// ---------- 3. Sudden dynamics shift (Heavy Bar) + wind gust recovery & new card spawn ----------
console.log('Recording sudden dynamics shift + gust recovery...');
const w3 = Sim.createWorld(5001, { shapeId: 'T', curriculumEnabled: false, regimeIdx: 0 });
const a3 = Sim.createAgent({ oracleGoal: true, enableMultiSlot: true, enableFrustration: false });
const tr3 = [];
// Warm up on Normal for 32 s so Card 1 matures and freezes
for (let step = 0; step < 60 * 32; step++) {
  Sim.stepEpisode(w3, a3, Sim.DT);
  if (step % 2 === 0) pushTr(tr3, w3, 50);
}
const recoverFrames = [];
for (let step = 0; step < 60 * 24; step++) {
  if (step === 60 * 3) {
    Sim.setRegime(w3, 2); // Weighted Base (Heavy Bar)
    Sim.triggerGust(w3);  // Plus a real external gust!
  }
  Sim.stepEpisode(w3, a3, Sim.DT);
  if (step % 2 === 0) pushTr(tr3, w3, 50);
  if (step % 12 === 0) recoverFrames.push(pack(w3, a3, tr3, false));
}
console.log(`  Shift+Gust clip: ${recoverFrames.length} frames, slots ${recoverFrames[0].slots} -> ${recoverFrames[recoverFrames.length - 1].slots}, goals ${recoverFrames[0].goals} -> ${recoverFrames[recoverFrames.length - 1].goals}`);

fs.writeFileSync('/tmp/curious_gif_moments.json', JSON.stringify({
  arenaX: Sim.ARENA_X,
  arenaY: Sim.ARENA_Y,
  rPush: Sim.R_PUSH,
  gridCell: Sim.GRID_CELL,
  sweep: { boxes: w1.shape.boxes, frames: sweepFrames },
  sculpt: { boxes: w2.shape.boxes, frames: sculptFrames },
  recover: { boxes: w3.shape.boxes, frames: recoverFrames },
}));
console.log('Wrote /tmp/curious_gif_moments.json');

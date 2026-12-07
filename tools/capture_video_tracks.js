#!/usr/bin/env node
/**
 * Records smooth, high-density real simulation trajectories from K2-thru-K5/sim.js
 * for the Disney-Research-style narrated highlight video (tools/render_video.py):
 *   - Track A: Blank-slate T-block coaching & touch-map build (seed 5001, 0..108 s)
 *   - Track BL & BU: Zero-edit unseen L-block & U-fork from blank slate
 *   - Track C: Multi-Slot Frozen Physics Bank vs Single-Slot Fast RLS across 4 regimes
 *
 * Captures dense frames + smooth pusher trail histories so curves render fluidly
 * at calm 2x-3x viewing speeds.
 */
'use strict';

const fs = require('fs');
const Sim = require('../K2-thru-K5/sim.js');

function captureFrame(world, agent, trailRing, includeCells) {
  const f = {
    t: +world.time.toFixed(2),
    px: +world.px.toFixed(3), py: +world.py.toFixed(3),
    tx: +world.tx.toFixed(3), ty: +world.ty.toFixed(3), th: +world.theta.toFixed(3),
    gp: [+world.greenPad.x.toFixed(3), +world.greenPad.y.toFixed(3), +world.greenPad.th.toFixed(3)],
    bp: [+world.bluePad.x.toFixed(3), +world.bluePad.y.toFixed(3), +world.bluePad.th.toFixed(3)],
    pad: world.rewardPad === 'green' ? 0 : 1,
    ch: world.chapter,
    reg: world.regime.name,
    regId: world.regime.id,
    iou: +world.iou.toFixed(3),
    goals: world.goalsScored,
    full: world.fullGoalsScored,
    slots: agent.slots.length,
    gconf: +(agent.goalModel ? agent.goalModel.confidence : 0).toFixed(2),
    focus: +(agent.focus || 0).toFixed(2),
    bored: +(agent.boredom || 0).toFixed(2),
    surp: +(agent.surprise || 0).toFixed(2),
    ic: agent.estInContact ? 1 : 0,
    rf: +(world.rewardFlash || 0).toFixed(2),
    gust: world.gustActive ? 1 : 0,
    tr: trailRing.slice(),
  };
  if (includeCells) {
    const cells = [];
    for (let i = 0; i < agent.bumpGrid.length; i++) {
      const v = agent.bumpGrid[i];
      if (v > 0.22) {
        const loc = Sim.cellToLoc(i % Sim.GRID_N, Math.floor(i / Sim.GRID_N));
        cells.push([+loc.lx.toFixed(3), +loc.ly.toFixed(3), +v.toFixed(2)]);
      }
    }
    f.cells = cells;
    f.affs = agent.affordances.map(a => [
      +a.rx.toFixed(3), +a.ry.toFixed(3), (a.strength || 0) >= 0.72 ? 1 : 0
    ]);
    f.path = (agent.plannedPath || []).map(p => [+p[0].toFixed(3), +p[1].toFixed(3)]);
  }
  return f;
}

function pushTrail(ring, w, maxLen) {
  ring.push([+w.px.toFixed(3), +w.py.toFixed(3)]);
  if (ring.length > maxLen) ring.shift();
}

// ---------- Track A: Blank-slate T-block coaching (seed 5001, 0..108 s, ~720 frames) ----------
console.log('Recording Track A (smooth blank-slate coaching)...');
const wA = Sim.createWorld(5001, { shapeId: 'T', startChapter: 1, curriculumEnabled: true, regimeIdx: 0 });
const aA = Sim.createAgent({ oracleGoal: false, enableFrustration: true, coastingBoundedJolt: true });
const trackA = { shapeId: 'T', boxes: wA.shape.boxes, frames: [] };
const trA = [];
for (let step = 0; step < 60 * 108; step++) {
  Sim.stepEpisode(wA, aA, Sim.DT);
  if (step % 3 === 0) pushTrail(trA, wA, 55);
  const t = wA.time;
  const stride = (t < 12) ? 6 : (t < 82 ? 10 : 7);
  if (step % stride === 0) trackA.frames.push(captureFrame(wA, aA, trA, true));
}
console.log(`  Track A: ${trackA.frames.length} frames, Ch=${wA.chapter}, goals=${wA.goalsScored}`);

// ---------- Track B: Zero-edit unseen L-block & U-fork (~480 frames each) ----------
console.log('Recording Track B (smooth unseen L & U)...');
function recUnseen(shapeId, seed, totalSec) {
  const w = Sim.createWorld(seed, { shapeId, startChapter: 1, curriculumEnabled: true, regimeIdx: 0 });
  const a = Sim.createAgent({ oracleGoal: false, enableFrustration: true, coastingBoundedJolt: true });
  const out = { shapeId, boxes: w.shape.boxes, frames: [] };
  const tr = [];
  const stride = Math.max(1, Math.round((60 * totalSec) / 480));
  for (let step = 0; step < 60 * totalSec; step++) {
    Sim.stepEpisode(w, a, Sim.DT);
    if (step % 3 === 0) pushTrail(tr, w, 45);
    if (step % stride === 0) out.frames.push(captureFrame(w, a, tr, true));
  }
  console.log(`  Unseen ${shapeId}: ${out.frames.length} frames, Ch=${w.chapter}, goals=${w.goalsScored}`);
  return out;
}
const trackBL = recUnseen('L', 5001, 130);
const trackBU = recUnseen('U', 5020, 140);

// ---------- Track C: Multi-Slot Bank vs Single-Slot Fast RLS (seed 5001, 160 s, ~600 frames) ----------
console.log('Recording Track C (smooth Multi-Slot vs Single-Slot race)...');
const seedC = 5001;
const wCL = Sim.createWorld(seedC, { shapeId: 'T', curriculumEnabled: false, regimeIdx: 0 });
const wCR = Sim.createWorld(seedC, { shapeId: 'T', curriculumEnabled: false, regimeIdx: 0 });
const aCL = Sim.createAgent({ oracleGoal: true, enableMultiSlot: true });
const aCR = Sim.createAgent({ oracleGoal: true, enableMultiSlot: false });
const trackC = { seed: seedC, boxes: wCL.shape.boxes, left: [], right: [] };
const trCL = [], trCR = [];
const strideC = Math.round((60 * 160) / 600);
for (let step = 0; step < 60 * 160; step++) {
  if (step === 60 * 40) { Sim.setRegime(wCL, 1); Sim.setRegime(wCR, 1); }
  if (step === 60 * 80) { Sim.setRegime(wCL, 2); Sim.setRegime(wCR, 2); }
  if (step === 60 * 120) { Sim.setRegime(wCL, 3); Sim.setRegime(wCR, 3); }
  Sim.stepEpisode(wCL, aCL, Sim.DT);
  Sim.stepEpisode(wCR, aCR, Sim.DT);
  if (step % 3 === 0) { pushTrail(trCL, wCL, 45); pushTrail(trCR, wCR, 45); }
  if (step % strideC === 0) {
    trackC.left.push(captureFrame(wCL, aCL, trCL, false));
    trackC.right.push(captureFrame(wCR, aCR, trCR, false));
  }
}
console.log(`  Track C (seed=${seedC}): ${trackC.left.length} frames | Full=${wCL.goalsScored} (${aCL.slots.length} cards) vs Single-RLS=${wCR.goalsScored}`);

const outPath = process.argv[2] || '/tmp/curious_video_tracks.json';
fs.writeFileSync(outPath, JSON.stringify({
  arenaX: Sim.ARENA_X,
  arenaY: Sim.ARENA_Y,
  rPush: Sim.R_PUSH,
  gridCell: Sim.GRID_CELL,
  trackA,
  trackBL,
  trackBU,
  trackC,
}));
console.log('Wrote', outPath);

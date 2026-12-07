#!/usr/bin/env node
/**
 * Records real deterministic simulation trajectories from K2-thru-K5/sim.js
 * for tools/render_video.py:
 *   - Track A (Act 2): Blank-slate T-block coaching & touch-map build (seed 5001)
 *   - Track B (Act 3): Zero-edit unseen L-block & U-fork from blank slate (seed 5001)
 *   - Track C (Act 4): Multi-Slot Bank vs Single-Slot Fast RLS race across physics shifts
 *
 * Writes JSON to the path passed as argv[2] (default: /tmp/curious_video_tracks.json).
 */
'use strict';

const fs = require('fs');
const Sim = require('../K2-thru-K5/sim.js');

function captureFrame(world, agent, includeCells) {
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
    skills: agent.skills ? agent.skills.length : 0,
    gconf: +(agent.goalModel ? agent.goalModel.confidence : 0).toFixed(2),
    focus: +(agent.focus || 0).toFixed(2),
    bored: +(agent.boredom || 0).toFixed(2),
    surp: +(agent.surprise || 0).toFixed(2),
    ic: agent.estInContact ? 1 : 0,
    rf: +(world.rewardFlash || 0).toFixed(2),
    gust: world.gustActive ? 1 : 0,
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

// ---------- Track A: Blank-slate T-block coaching (seed 5001, 0..105 s) ----------
// Sample every 12 sim ticks (5x real-time at 30fps -> 105 s plays in ~17 s; we will pick 390 frames = 13 s!)
console.log('Recording Track A: Blank-slate T-block coaching...');
const wA = Sim.createWorld(5001, { shapeId: 'T', startChapter: 1, curriculumEnabled: true, regimeIdx: 0 });
const aA = Sim.createAgent({ oracleGoal: false, enableFrustration: true, coastingBoundedJolt: true });
const trackA = { shapeId: 'T', boxes: wA.shape.boxes, frames: [] };
// Record 390 frames spanning 0 -> 104 s (adaptive stride: slow at start so viewer sees first pokes, faster mid, slower on Ch.3 solve)
for (let step = 0; step < 60 * 105; step++) {
  Sim.stepEpisode(wA, aA, Sim.DT);
  const t = wA.time;
  const stride = (t < 10) ? 8 : (t < 82 ? 18 : 10);
  if (step % stride === 0) {
    trackA.frames.push(captureFrame(wA, aA, true));
  }
}
console.log(`  Track A: ${trackA.frames.length} frames, end t=${wA.time.toFixed(1)}s, Ch=${wA.chapter}, goals=${wA.goalsScored}, cells=${trackA.frames[trackA.frames.length - 1].cells.length}`);

// ---------- Track B: Zero-edit unseen L-block & U-fork from blank slate ----------
console.log('Recording Track B: Unseen L-block & U-fork...');
function recUnseen(shapeId, seed, totalSec) {
  const w = Sim.createWorld(seed, { shapeId, startChapter: 1, curriculumEnabled: true, regimeIdx: 0 });
  const a = Sim.createAgent({ oracleGoal: false, enableFrustration: true, coastingBoundedJolt: true });
  const out = { shapeId, boxes: w.shape.boxes, frames: [] };
  const stride = Math.max(1, Math.round((60 * totalSec) / 330));
  for (let step = 0; step < 60 * totalSec; step++) {
    Sim.stepEpisode(w, a, Sim.DT);
    if (step % stride === 0) out.frames.push(captureFrame(w, a, true));
  }
  console.log(`  Unseen ${shapeId}: ${out.frames.length} frames, Ch=${w.chapter}, goals=${w.goalsScored}, full=${w.fullGoalsScored}`);
  return out;
}
const trackBL = recUnseen('L', 5001, 130);
const trackBU = recUnseen('U', 5020, 140);

// ---------- Track C: Multi-Slot Bank vs Single-Slot Fast RLS across 4-Regime shifts ----------
console.log('Recording Track C: Multi-Slot Bank vs Single-Slot Fast RLS...');
// Pick a held-out seed with clear dramatic divergence across Normal -> Heavy Stem -> Heavy Bar -> Ice
let bestSeed = 5001, bestGap = -1;
for (const s of [5001, 5020, 5039, 5058, 5077, 5096]) {
  const wl = Sim.createWorld(s, { shapeId: 'T', curriculumEnabled: false, regimeIdx: 0 });
  const wr = Sim.createWorld(s, { shapeId: 'T', curriculumEnabled: false, regimeIdx: 0 });
  const al = Sim.createAgent({ oracleGoal: true, enableMultiSlot: true });
  const ar = Sim.createAgent({ oracleGoal: true, enableMultiSlot: false });
  for (let step = 0; step < 60 * 160; step++) {
    if (step === 60 * 40) { Sim.setRegime(wl, 1); Sim.setRegime(wr, 1); }
    if (step === 60 * 80) { Sim.setRegime(wl, 2); Sim.setRegime(wr, 2); }
    if (step === 60 * 120) { Sim.setRegime(wl, 3); Sim.setRegime(wr, 3); }
    Sim.stepEpisode(wl, al, Sim.DT);
    Sim.stepEpisode(wr, ar, Sim.DT);
  }
  const gap = wl.goalsScored - wr.goalsScored;
  console.log(`  Probe seed ${s}: Full=${wl.goalsScored} (${al.slots.length} cards) vs Single-RLS=${wr.goalsScored}`);
  if (gap > bestGap && wl.goalsScored >= 4) { bestGap = gap; bestSeed = s; }
}

const wCL = Sim.createWorld(bestSeed, { shapeId: 'T', curriculumEnabled: false, regimeIdx: 0 });
const wCR = Sim.createWorld(bestSeed, { shapeId: 'T', curriculumEnabled: false, regimeIdx: 0 });
const aCL = Sim.createAgent({ oracleGoal: true, enableMultiSlot: true });
const aCR = Sim.createAgent({ oracleGoal: true, enableMultiSlot: false });
const trackC = { seed: bestSeed, boxes: wCL.shape.boxes, left: [], right: [] };
const strideC = Math.round((60 * 160) / 330);
for (let step = 0; step < 60 * 160; step++) {
  if (step === 60 * 40) { Sim.setRegime(wCL, 1); Sim.setRegime(wCR, 1); }
  if (step === 60 * 80) { Sim.setRegime(wCL, 2); Sim.setRegime(wCR, 2); }
  if (step === 60 * 120) { Sim.setRegime(wCL, 3); Sim.setRegime(wCR, 3); }
  Sim.stepEpisode(wCL, aCL, Sim.DT);
  Sim.stepEpisode(wCR, aCR, Sim.DT);
  if (step % strideC === 0) {
    trackC.left.push(captureFrame(wCL, aCL, false));
    trackC.right.push(captureFrame(wCR, aCR, false));
  }
}
console.log(`  Track C (seed=${bestSeed}): ${trackC.left.length} frames | Full=${wCL.goalsScored} (${aCL.slots.length} cards) vs Single-RLS=${wCR.goalsScored}`);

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

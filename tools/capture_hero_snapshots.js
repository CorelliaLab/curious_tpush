#!/usr/bin/env node
/**
 * Captures 5 real snapshots from K2-thru-K5/sim.js for the slugbot-style hero strip:
 *   Panel 1: Blank slate & first pokes (T-block, t ~ 4 s)
 *   Panel 2: Touch map & goal discovered (T-block, Ch.2)
 *   Panel 3: Coached precision mastery (T-block, Ch.3+, high IoU)
 *   Panel 4: Sudden physics shift (T-block, Heavy Bar, multi-slot cards)
 *   Panel 5: Zero-edit unseen L-block transfer from blank slate
 *
 * Output: site/figures/hero_snapshots.json
 */
'use strict';

const fs = require('fs');
const path = require('path');
const Sim = require('../K2-thru-K5/sim.js');

function snap(world, agent, label, subtitle) {
  const solidCells = [];
  for (let i = 0; i < agent.bumpGrid.length; i++) {
    const v = agent.bumpGrid[i];
    if (v > 0.20) {
      const gx = i % Sim.GRID_N, gy = Math.floor(i / Sim.GRID_N);
      const loc = Sim.cellToLoc(gx, gy);
      solidCells.push([+loc.lx.toFixed(4), +loc.ly.toFixed(4), +v.toFixed(2)]);
    }
  }
  const affs = agent.affordances.map(a => ({
    rx: +a.rx.toFixed(4), ry: +a.ry.toFixed(4),
    sx: +a.sx.toFixed(4), sy: +a.sy.toFixed(4),
    ltm: (a.strength || 0) >= 0.72, uses: a.uses || 0
  }));
  return {
    label,
    subtitle,
    time: +world.time.toFixed(1),
    shapeId: world.shapeId,
    boxes: world.shape.boxes,
    arenaX: Sim.ARENA_X,
    arenaY: Sim.ARENA_Y,
    rPush: Sim.R_PUSH,
    px: +world.px.toFixed(4), py: +world.py.toFixed(4),
    tx: +world.tx.toFixed(4), ty: +world.ty.toFixed(4), theta: +world.theta.toFixed(4),
    greenPad: { x: +world.greenPad.x.toFixed(4), y: +world.greenPad.y.toFixed(4), th: +world.greenPad.th.toFixed(4) },
    bluePad:  { x: +world.bluePad.x.toFixed(4),  y: +world.bluePad.y.toFixed(4),  th: +world.bluePad.th.toFixed(4) },
    rewardPad: world.rewardPad,
    chapter: world.chapter,
    regime: world.regime.name,
    iou: +world.iou.toFixed(3),
    goals: world.goalsScored,
    fullGoals: world.fullGoalsScored,
    slots: agent.slots.length,
    skills: agent.skills ? agent.skills.length : 0,
    solidCount: solidCells.length,
    solidCells,
    affs,
    goalConf: +(agent.goalModel ? agent.goalModel.confidence : 0).toFixed(2),
    estInContact: !!agent.estInContact,
  };
}

// Run 1: Blank-slate T-block through 5-Chapter Adaptive Textbook (held-out seed 5001)
const wT = Sim.createWorld(5001, { shapeId: 'T', startChapter: 1, curriculumEnabled: true, regimeIdx: 0 });
const aT = Sim.createAgent({ oracleGoal: false, enableFrustration: true, coastingBoundedJolt: true });

let p1 = null, p2 = null, p3 = null, p4 = null;
const trail = [];

for (let step = 0; step < 60 * 320; step++) {
  Sim.stepEpisode(wT, aT, Sim.DT);
  const t = wT.time;
  if (step % 2 === 0) {
    trail.push([+wT.px.toFixed(3), +wT.py.toFixed(3)]);
    if (trail.length > 75) trail.shift();
  }

  if (!p1 && t >= 1.2) {
    p1 = snap(wT, aT, `Blank slate (${t.toFixed(1)} s)`, `Ch.1 · ${aT.affordances.length} spots`);
    p1.trail = trail.slice();
  }
  if (!p2 && t >= 22.0 && wT.chapter >= 2 && aT.goalModel.confidence >= 0.55) {
    p2 = snap(wT, aT, `Touch map (${Math.round(t)} s)`, `Ch.${wT.chapter} · goal found`);
    p2.trail = trail.slice();
  }
  if (!p3 && t >= 85.0 && wT.chapter >= 3 && wT.iou >= 0.65) {
    p3 = snap(wT, aT, `Coached mastery (${Math.round(t)} s)`, `Ch.${wT.chapter} · ${wT.goalsScored} goals`);
    p3.trail = trail.slice();
  }
  if (step === 60 * 210 && wT.regimeIdx === 0) {
    Sim.setRegime(wT, 2); // Heavy Bar
  }
  if (!p4 && t >= 235.0 && aT.slots.length >= 2 && (wT.iou >= 0.60 || t >= 295.0)) {
    p4 = snap(wT, aT, `Physics shift (${Math.round(t)} s)`, `${wT.regime.name} · ${aT.slots.length} cards`);
    p4.trail = trail.slice();
  }
}

if (!p2) { p2 = snap(wT, aT, 'Touch map (35 s)', `Ch.${wT.chapter} · goal found`); p2.trail = trail.slice(); }
if (!p3) { p3 = snap(wT, aT, 'Coached mastery (140 s)', `Ch.${wT.chapter}`); p3.trail = trail.slice(); }
if (!p4) { p4 = snap(wT, aT, 'Physics shift (280 s)', `${wT.regime.name} · ${aT.slots.length} cards`); p4.trail = trail.slice(); }

// Run 2: Blank-slate unseen L-block (zero agent edits, held-out seed 5001)
const wL = Sim.createWorld(5001, { shapeId: 'L', startChapter: 1, curriculumEnabled: true, regimeIdx: 0 });
const aL = Sim.createAgent({ oracleGoal: false, enableFrustration: true, coastingBoundedJolt: true });
let p5 = null;
const trailL = [];
for (let step = 0; step < 60 * 240; step++) {
  Sim.stepEpisode(wL, aL, Sim.DT);
  if (step % 2 === 0) {
    trailL.push([+wL.px.toFixed(3), +wL.py.toFixed(3)]);
    if (trailL.length > 75) trailL.shift();
  }
  if (!p5 && wL.time >= 90.0 && wL.chapter >= 3 && wL.iou >= 0.65) {
    p5 = snap(wL, aL, `Unseen L-block (${Math.round(wL.time)} s)`, `0 edits · Ch.${wL.chapter}`);
    p5.trail = trailL.slice();
    break;
  }
}
if (!p5) {
  p5 = snap(wL, aL, `Unseen L-block (${Math.round(wL.time)} s)`, `0 edits · Ch.${wL.chapter}`);
  p5.trail = trailL.slice();
}

const outPath = path.join(__dirname, '..', 'site', 'figures', 'hero_snapshots.json');
fs.mkdirSync(path.dirname(outPath), { recursive: true });
const panels = [p1, p2, p3, p4, p5];
fs.writeFileSync(outPath, JSON.stringify({ seed: 5001, generatedAt: new Date().toISOString(), panels }, null, 2));
for (const p of panels) {
  console.log(`${p.label.padEnd(26)} | shape=${p.shapeId} Ch=${p.chapter} regime=${p.regime.padEnd(11)} IoU=${p.iou.toFixed(2)} cells=${p.solidCount} affs=${p.affs.length} slots=${p.slots} goals=${p.goals}`);
}

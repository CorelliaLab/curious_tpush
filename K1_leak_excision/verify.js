#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');

const SimK1 = require('./sim.js');
const Sim10 = require('../demos/10_frustration_cycle_breaker/sim.js');

const DEV_SEEDS = [101, 202, 303, 404, 505, 606, 707, 808];
const FRESH_SEEDS = Array.from({ length: 16 }, (_, i) => 1001 + i * 17);

// ============================================================================
// 1. Static Leak Guard: machine-verify ZERO L1 / L2 / shape-oracle leaks in agent code
// ============================================================================
function runStaticLeakGuard() {
  const src = fs.readFileSync(path.join(__dirname, 'sim.js'), 'utf8');
  const startIdx = src.indexOf('// === AGENT CODE START');
  const endIdx = src.indexOf('// === AGENT CODE END ===');
  if (startIdx < 0 || endIdx <= startIdx) {
    console.error('LEAK GUARD ERROR: missing AGENT CODE START/END markers in K1_leak_excision/sim.js');
    process.exit(1);
  }
  const agentBlock = src.slice(startIdx, endIdx);
  // Strip single-line and block comments so explanatory comments do not false-trigger
  const codeOnly = agentBlock
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/\/\/[^\n]*/g, '');

  const FORBIDDEN = [
    { name: 'computeTIoU (L1)', re: /\bcomputeTIoU\b/ },
    { name: 'computePoseCost (T_KEYPOINTS)', re: /\bcomputePoseCost\b/ },
    { name: 'T_BOXES (shape geometry)', re: /\bT_BOXES\b/ },
    { name: 'T_KEYPOINTS (shape geometry)', re: /\bT_KEYPOINTS\b/ },
    { name: 'T_IOU_POINTS (shape geometry)', re: /\bT_IOU_POINTS\b/ },
    { name: 'pointInTLocal (shape geometry)', re: /\bpointInTLocal\b/ },
    { name: 'world.iou / world.iouThresh (L1)', re: /\bworld\.iou\w*\b/ },
    { name: 'world.blueIou (L1)', re: /\bworld\.blueIou\b/ },
    { name: 'world.gust* (L2)', re: /\bworld\.gust\w*\b/ },
  ];

  const violations = [];
  for (const item of FORBIDDEN) {
    if (item.re.test(codeOnly)) violations.push(item.name);
  }
  if (violations.length > 0) {
    console.error('STATIC LEAK GUARD FAILED! Violations inside agent code:', violations.join(', '));
    process.exit(1);
  }
  console.log('STATIC LEAK GUARD PASSED: 0 occurrences of computeTIoU, computePoseCost, T_BOXES/T_KEYPOINTS/T_IOU_POINTS, pointInTLocal, world.iou*, or world.gust* inside agent code.');
}

// ============================================================================
// 2. Benchmark Suites (identical protocol to demos/10_frustration_cycle_breaker/verify.js)
// ============================================================================
function runSuite1(SimMod, seed, agentOpts) {
  const world = SimMod.createWorld(seed, { regimeIdx: 0, curriculumEnabled: true, startChapter: 1 });
  const agent = SimMod.createAgent(Object.assign({ seed: seed + 1000, oracleGoal: false, enableFocus: true, enableSkills: true }, agentOpts));

  const totalSteps = 400 * 60;
  let fullGoals = 0, ch5Goals = 0, stalls45 = 0, maxStall = 0;
  let goalStart = 0;

  for (let s = 0; s < totalSteps; s++) {
    const prevCh = world.chapter;
    const prevFull = world.iouThresh >= 0.76;
    const obs = SimMod.stepEpisode(world, agent);
    if (obs.scored) {
      if (prevFull) {
        fullGoals++;
        if (prevCh === 5) ch5Goals++;
        const dur = world.time - goalStart;
        if (dur > maxStall) maxStall = dur;
        if (dur > 45) stalls45++;
      }
      goalStart = world.time;
    }
  }
  if (world.iouThresh >= 0.76) {
    const tailDur = world.time - goalStart;
    if (tailDur > maxStall) maxStall = tailDur;
    if (tailDur > 45) stalls45++;
  }

  return {
    fullGoals, ch5Goals, stalls45, maxStall,
    chapter: world.chapter,
    jolts: agent.joltEscapes,
    fRecons: agent.frustRecons,
    compiled: agent.skillsCompiled,
    aborts: agent.skillAborts,
  };
}

function runSuite2(SimMod, seed, agentOpts) {
  const world = SimMod.createWorld(seed, { regimeIdx: 0, curriculumEnabled: false });
  const agent = SimMod.createAgent(Object.assign({ seed: seed + 1000, oracleGoal: true, enableFocus: true, enableSkills: true }, agentOpts));

  const schedule = [0, 2, 1, 3];
  const totalSteps = 360 * 60;
  const phaseGoals = [0, 0, 0, 0];
  let stalls45 = 0, maxStall = 0, goalStart = 0;

  for (let s = 0; s < totalSteps; s++) {
    const pIdx = Math.min(3, Math.floor(s / (90 * 60)));
    if (s % (90 * 60) === 0 && s > 0) {
      SimMod.setRegime(world, schedule[pIdx]);
    }
    const obs = SimMod.stepEpisode(world, agent);
    if (obs.scored) {
      phaseGoals[pIdx]++;
      const dur = world.time - goalStart;
      if (dur > maxStall) maxStall = dur;
      if (dur > 45) stalls45++;
      goalStart = world.time;
    }
  }
  const tailDur = world.time - goalStart;
  if (tailDur > maxStall) maxStall = tailDur;
  if (tailDur > 45) stalls45++;

  return {
    total: phaseGoals.reduce((a, b) => a + b, 0),
    phaseGoals,
    stalls45, maxStall,
    jolts: agent.joltEscapes,
    fRecons: agent.frustRecons,
    aborts: agent.skillAborts,
  };
}

function avg(arr) { return arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0; }
function sd(arr) {
  if (arr.length < 2) return 0;
  const m = avg(arr);
  return Math.sqrt(arr.reduce((a, b) => a + (b - m) * (b - m), 0) / (arr.length - 1));
}

const ARMS = [
  { key: 'demo09', label: 'Demo 09 (baseline, Frust OFF) ', mod: Sim10, opts: { enableFrustration: false } },
  { key: 'demo10', label: 'Demo 10 (leaked snapshot)     ', mod: Sim10, opts: { enableFrustration: true } },
  { key: 'k1a',    label: 'K1a (leak-free, pose proxy)   ', mod: SimK1, opts: { enableFrustration: true, overlapMode: 'pose' } },
  { key: 'k1b',    label: 'K1b (leak-free, touch-grid)   ', mod: SimK1, opts: { enableFrustration: true, overlapMode: 'grid' } },
];

function evaluateSeedSet(title, seeds) {
  console.log('\n============================================================================================');
  console.log(`${title} — Suite 1: 400s Sparse Curriculum Ch.1->Ch.5 (${seeds.length} seeds)`);
  console.log('============================================================================================');
  const s1Summary = {};
  for (const arm of ARMS) {
    const res = seeds.map(seed => runSuite1(arm.mod, seed, arm.opts));
    const fg = avg(res.map(r => r.fullGoals));
    const fgSd = sd(res.map(r => r.fullGoals));
    const ch5 = avg(res.map(r => r.ch5Goals));
    const ch5Sd = sd(res.map(r => r.ch5Goals));
    const st = avg(res.map(r => r.stalls45));
    const am = avg(res.map(r => r.maxStall));
    const wm = Math.max(...res.map(r => r.maxStall));
    const j = avg(res.map(r => r.jolts));
    const c = avg(res.map(r => r.compiled));
    s1Summary[arm.key] = { fg, ch5, st, am, wm, j, c, res };
    console.log(
      `${arm.label} | Full=${fg.toFixed(2)}±${fgSd.toFixed(2)} | Ch5=${ch5.toFixed(2)}±${ch5Sd.toFixed(2)} | Stalls>45s=${st.toFixed(2)} | AvgMax=${am.toFixed(1)}s (Worst ${wm.toFixed(1)}s) | Jolts=${j.toFixed(1)} Comp=${c.toFixed(1)}`
    );
  }

  console.log('\n============================================================================================');
  console.log(`${title} — Suite 2: 360s 4-Regime Stress (N->HS->HB->Ice, ${seeds.length} seeds)`);
  console.log('============================================================================================');
  const s2Summary = {};
  for (const arm of ARMS) {
    const res = seeds.map(seed => runSuite2(arm.mod, seed, arm.opts));
    const tot = avg(res.map(r => r.total));
    const totSd = sd(res.map(r => r.total));
    const p = [0, 1, 2, 3].map(i => avg(res.map(r => r.phaseGoals[i])));
    const st = avg(res.map(r => r.stalls45));
    const am = avg(res.map(r => r.maxStall));
    const wm = Math.max(...res.map(r => r.maxStall));
    const j = avg(res.map(r => r.jolts));
    s2Summary[arm.key] = { tot, p, st, am, wm, j, res };
    console.log(
      `${arm.label} | Total=${tot.toFixed(2)}±${totSd.toFixed(2)} [N=${p[0].toFixed(2)} HS=${p[1].toFixed(2)} HB=${p[2].toFixed(2)} Ice=${p[3].toFixed(2)}] | Stalls=${st.toFixed(2)} | AvgMax=${am.toFixed(1)}s (Worst ${wm.toFixed(1)}s) | Jolts=${j.toFixed(1)}`
    );
  }

  return { s1Summary, s2Summary };
}

runStaticLeakGuard();

const dev = evaluateSeedSet('DEV SEEDS (101..808)', DEV_SEEDS);
const fresh = evaluateSeedSet('FRESH HELD-OUT SEEDS (1001..1256)', FRESH_SEEDS);

console.log('\n============================================================================================');
console.log('K1 KILL CRITERION EVALUATION (Pre-registered in Curious Manipulator Survey Sec. 6.2)');
console.log('  Kill if: (a) Suite 1 Ch.5 goals collapse <= 1.0, OR (b) Suite 2 drops > 20% vs Demo 10');
console.log('============================================================================================');
for (const [label, data] of [['DEV (8 seeds)', dev], ['FRESH (16 seeds)', fresh]]) {
  const d10S2 = data.s2Summary.demo10.tot;
  const s2Floor = d10S2 * 0.80;
  for (const k of ['k1a', 'k1b']) {
    const ch5 = data.s1Summary[k].ch5;
    const s2 = data.s2Summary[k].tot;
    const s2DeltaPct = ((s2 - d10S2) / Math.max(1e-6, d10S2)) * 100;
    const passCh5 = ch5 > 1.0;
    const passS2 = s2 >= s2Floor;
    const verdict = (passCh5 && passS2) ? 'PASS' : 'KILL';
    console.log(
      `  [${verdict}] ${label} ${k.toUpperCase()}: Ch5=${ch5.toFixed(2)} (need >1.00: ${passCh5 ? 'ok' : 'FAIL'}) | Suite2=${s2.toFixed(2)} vs Demo10 ${d10S2.toFixed(2)} (${s2DeltaPct >= 0 ? '+' : ''}${s2DeltaPct.toFixed(1)}%, need >= -20%: ${passS2 ? 'ok' : 'FAIL'})`
    );
  }
}

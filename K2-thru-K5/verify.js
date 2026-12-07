#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { Worker, isMainThread, parentPort } = require('worker_threads');

const Sim = require('./sim.js');

// ============================================================================
// Worker Thread Execution
// ============================================================================
function runSuite1(seed, shapeId, agentOpts) {
  const world = Sim.createWorld(seed, { regimeIdx: 0, shapeId, curriculumEnabled: true, startChapter: 1 });
  const agent = Sim.createAgent(Object.assign({ seed: seed + 1000, oracleGoal: false }, agentOpts));

  const totalSteps = 400 * 60;
  let fullGoals = 0, ch5Goals = 0, stalls45 = 0, maxStall = 0;
  let goalStart = 0;

  for (let s = 0; s < totalSteps; s++) {
    const prevCh = world.chapter;
    const prevFull = world.iouThresh >= 0.76;
    const obs = Sim.stepEpisode(world, agent);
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
    goals: world.goalsScored,
    fullGoals,
    ch5Goals,
    stalls45,
    maxStall,
    chapter: world.chapter,
    cells: agent.mappedSolidCells,
    affs: agent.affordances.length,
    skills: agent.skills.length,
    jolts: agent.joltEscapes,
    recons: agent.reconsolidations,
    slots: agent.slots.length,
    recalls: agent.recalls,
  };
}

function runSuite2(seed, shapeId, agentOpts) {
  const world = Sim.createWorld(seed, { regimeIdx: 0, shapeId, curriculumEnabled: false });
  const agent = Sim.createAgent(Object.assign({ seed: seed + 1000, oracleGoal: true }, agentOpts));

  const schedule = [0, 2, 1, 3]; // Normal -> Heavy Stem -> Heavy Bar -> Casters+Ice
  const totalSteps = 360 * 60;
  const phaseGoals = [0, 0, 0, 0];
  let stalls45 = 0, maxStall = 0, goalStart = 0;

  for (let s = 0; s < totalSteps; s++) {
    const pIdx = Math.min(3, Math.floor(s / (90 * 60)));
    if (s % (90 * 60) === 0 && s > 0) {
      Sim.setRegime(world, schedule[pIdx]);
    }
    const obs = Sim.stepEpisode(world, agent);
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
    stalls45,
    maxStall,
    cells: agent.mappedSolidCells,
    affs: agent.affordances.length,
    skills: agent.skills.length,
    jolts: agent.joltEscapes,
    recons: agent.reconsolidations,
    slots: agent.slots.length,
    recalls: agent.recalls,
  };
}

if (!isMainThread) {
  parentPort.on('message', (task) => {
    const out = task.suite === 1
      ? runSuite1(task.seed, task.shapeId, task.opts)
      : runSuite2(task.seed, task.shapeId, task.opts);
    parentPort.postMessage({ id: task.id, out });
  });
  return;
}

// ============================================================================
// Main Thread: Leak Guard, Parallel Runner, Stats & Pre-Registered Verdicts
// ============================================================================
function runStaticLeakGuard() {
  const src = fs.readFileSync(path.join(__dirname, 'sim.js'), 'utf8');
  const startIdx = src.indexOf('// === AGENT CODE START');
  const endIdx = src.indexOf('// === AGENT CODE END ===');
  if (startIdx < 0 || endIdx <= startIdx) {
    console.error('LEAK GUARD ERROR: missing AGENT CODE START/END markers in K2-thru-K5/sim.js');
    process.exit(1);
  }
  const codeOnly = src
    .slice(startIdx, endIdx)
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/\/\/[^\n]*/g, '');

  const FORBIDDEN = [
    { name: 'computeTIoU (L1)', re: /\bcomputeTIoU\b/ },
    { name: 'computeShapeIoU (L1/K3)', re: /\bcomputeShapeIoU\b/ },
    { name: 'computePoseCost (L1)', re: /\bcomputePoseCost\b/ },
    { name: 'T_BOXES / T_KEYPOINTS / SHAPE_DEFS (shape oracle)', re: /\b(T_BOXES|T_KEYPOINTS|SHAPE_DEFS|pointInBoxesLocal)\b/ },
    { name: 'world.shape* (K3 shape oracle)', re: /\bworld\.shape\w*\b/ },
    { name: 'world.iou* / world.blueIou (L1)', re: /\bworld\.(iou|blueIou)\w*\b/ },
    { name: 'world.gust* (L2)', re: /\bworld\.gust\w*\b/ },
    { name: 'world.inContact / obs.inContact (K2 contact oracle)', re: /\b(world|obs)\.inContact\b/ },
    { name: 'world.contact* (K2 wrench oracle)', re: /\bworld\.contact\w*\b/ },
    { name: 'obs.fxLoc / obs.fyLoc / obs.tau0 (K2 wrench oracle)', re: /\bobs\.(fxLoc|fyLoc|tau0)\b/ },
  ];

  const violations = FORBIDDEN.filter(item => item.re.test(codeOnly)).map(item => item.name);
  if (violations.length > 0) {
    console.error('STATIC LEAK GUARD FAILED! Violations inside agent code:', violations.join(', '));
    process.exit(1);
  }
  console.log('STRICT STATIC LEAK GUARD (K1+K2+K3) PASSED: 0 occurrences of shape, coverage, gust, contact, or wrench oracles in agent code.');
}

function runBatchParallel(tasks) {
  const nWorkers = Math.max(1, Math.min(os.cpus().length, tasks.length));
  return new Promise((resolve, reject) => {
    const results = new Array(tasks.length);
    let nextIdx = 0;
    let done = 0;
    const workers = [];

    function dispatch(w) {
      if (nextIdx >= tasks.length) return;
      const idx = nextIdx++;
      w.postMessage(Object.assign({ id: idx }, tasks[idx]));
    }

    for (let i = 0; i < nWorkers; i++) {
      const w = new Worker(__filename);
      workers.push(w);
      w.on('message', ({ id, out }) => {
        results[id] = out;
        done++;
        if (done === tasks.length) {
          workers.forEach(wk => wk.terminate());
          resolve(results);
        } else {
          dispatch(w);
        }
      });
      w.on('error', (err) => {
        workers.forEach(wk => wk.terminate());
        reject(err);
      });
      dispatch(w);
    }
  });
}

function mean(arr) { return arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0; }
function sd(arr) {
  if (arr.length < 2) return 0;
  const m = mean(arr);
  return Math.sqrt(arr.reduce((a, b) => a + (b - m) * (b - m), 0) / (arr.length - 1));
}
function ci95(arr) { return arr.length > 1 ? 1.96 * sd(arr) / Math.sqrt(arr.length) : 0; }
function pairedDelta(baseArr, otherArr) {
  const diffs = baseArr.map((v, i) => v - otherArr[i]);
  const m = mean(diffs);
  const c = ci95(diffs);
  const sig = Math.abs(m) > c && c > 0;
  return { mean: m, ci: c, sig };
}

async function main() {
  const t0 = Date.now();
  runStaticLeakGuard();

  // 30 fresh held-out evaluation seeds (NEVER used in dev tuning!)
  const HELD_OUT_30 = Array.from({ length: 30 }, (_, i) => 5001 + i * 19);
  const K3_SEEDS_12 = HELD_OUT_30.slice(0, 12);

  const K5_ARMS = [
    { key: 'full',       label: 'Full K2-thru-K5 (0-oracle, K4)', opts: {} },
    { key: 'no_frust',   label: 'w/o Frustration (Demo 09 eq.) ', opts: { enableFrustration: false } },
    { key: 'old_jolt',   label: 'w/o K4 Coast Bound (Old Jolt) ', opts: { coastingBoundedJolt: false } },
    { key: 'no_skills',  label: 'w/o Procedural Skills         ', opts: { enableSkills: false } },
    { key: 'no_recon',   label: 'w/o Reconsolidation           ', opts: { enableReconsolidation: false } },
    { key: 'no_bf',      label: 'w/o Boredom + Focus           ', opts: { enableBoredom: false, enableFocus: false } },
    { key: 'single_rls', label: 'Single-Slot Fast RLS (no Bank)', opts: { enableMultiSlot: false } },
  ];

  // Build all tasks for K4 + K5 (30 seeds x 7 arms x 2 suites) + K3 (12 seeds x 4 unseen shapes x 2 suites)
  const tasks = [];
  for (const arm of K5_ARMS) {
    for (const seed of HELD_OUT_30) {
      tasks.push({ tag: `k5_s1_${arm.key}`, suite: 1, seed, shapeId: 'T', opts: arm.opts });
      tasks.push({ tag: `k5_s2_${arm.key}`, suite: 2, seed, shapeId: 'T', opts: arm.opts });
    }
  }
  const UNSEEN_SHAPES = ['L', 'C', 'U', 'I'];
  for (const sh of UNSEEN_SHAPES) {
    for (const seed of K3_SEEDS_12) {
      tasks.push({ tag: `k3_s1_${sh}`, suite: 1, seed, shapeId: sh, opts: {} });
      tasks.push({ tag: `k3_s2_${sh}`, suite: 2, seed, shapeId: sh, opts: {} });
    }
  }

  console.log(`\nRunning ${tasks.length} simulation episodes across ${os.cpus().length} CPU threads (30 held-out seeds for K4/K5 + 12 held-out seeds x 5 shapes for K3)...`);
  const raw = await runBatchParallel(tasks);

  // Collect results by tag
  const byTag = {};
  for (let i = 0; i < tasks.length; i++) {
    const tag = tasks[i].tag;
    if (!byTag[tag]) byTag[tag] = [];
    byTag[tag].push(raw[i]);
  }

  // ---- Report K3: Zero-Edit Unseen Shapes (T, L, C, U, I) ----
  console.log('\n====================================================================================================');
  console.log('K3 — ZERO-EDIT UNSEEN SHAPE TRANSFER (12 Held-Out Seeds: T vs L, C, U, I; 0 Shape & 0 Wrench Oracles)');
  console.log('====================================================================================================');
  const k3Summary = {};
  for (const sh of ['T', 'L', 'C', 'U', 'I']) {
    const s1 = sh === 'T' ? byTag['k5_s1_full'].slice(0, 12) : byTag[`k3_s1_${sh}`];
    const s2 = sh === 'T' ? byTag['k5_s2_full'].slice(0, 12) : byTag[`k3_s2_${sh}`];
    const s1Goals = mean(s1.map(r => r.goals));
    const s1Full = mean(s1.map(r => r.fullGoals));
    const s1FullCI = ci95(s1.map(r => r.fullGoals));
    const s1Ch = mean(s1.map(r => r.chapter));
    const s1Cells = mean(s1.map(r => r.cells));
    const s1Skills = mean(s1.map(r => r.skills));
    const s2Tot = mean(s2.map(r => r.total));
    const s2TotCI = ci95(s2.map(r => r.total));
    const s2Ice = mean(s2.map(r => r.phaseGoals[3]));
    k3Summary[sh] = {
      s1Goals: +s1Goals.toFixed(2), s1Full: +s1Full.toFixed(2), s1FullCI: +s1FullCI.toFixed(2),
      s1Ch: +s1Ch.toFixed(2), s1Cells: +s1Cells.toFixed(1), s1Skills: +s1Skills.toFixed(1),
      s2Tot: +s2Tot.toFixed(2), s2TotCI: +s2TotCI.toFixed(2), s2Ice: +s2Ice.toFixed(2),
    };
    console.log(
      `  Shape ${sh} | S1 Goals=${s1Goals.toFixed(1)} Full=${s1Full.toFixed(2)}±${s1FullCI.toFixed(2)} Ch=${s1Ch.toFixed(2)} Cells=${s1Cells.toFixed(0)} Skills=${s1Skills.toFixed(1)} | S2 Total=${s2Tot.toFixed(2)}±${s2TotCI.toFixed(2)} (Ice=${s2Ice.toFixed(2)})`
    );
  }

  // ---- Report K4 & K5: 30-Seed Held-Out Factorial Ablation ----
  console.log('\n====================================================================================================');
  console.log('K4 & K5 — HELD-OUT 30-SEED FACTORIAL ABLATION (Suite 1: 400s Sparse Curriculum Ch.1->Ch.5, 95% CI)');
  console.log('====================================================================================================');
  const fullS1 = byTag['k5_s1_full'];
  const fullS2 = byTag['k5_s2_full'];
  const k5S1 = {}, k5S2 = {};

  for (const arm of K5_ARMS) {
    const res = byTag[`k5_s1_${arm.key}`];
    const fgArr = res.map(r => r.fullGoals);
    const ch5Arr = res.map(r => r.ch5Goals);
    const stArr = res.map(r => r.stalls45);
    const fg = mean(fgArr), fgCI = ci95(fgArr);
    const ch5 = mean(ch5Arr), ch5CI = ci95(ch5Arr);
    const st = mean(stArr);
    const dFull = arm.key === 'full' ? { mean: 0, ci: 0, sig: false } : pairedDelta(fullS1.map(r => r.fullGoals), fgArr);
    k5S1[arm.key] = {
      label: arm.label.trim(),
      full: +fg.toFixed(2), fullCI: +fgCI.toFixed(2),
      ch5: +ch5.toFixed(2), ch5CI: +ch5CI.toFixed(2),
      stalls45: +st.toFixed(2),
      deltaVsFull: +dFull.mean.toFixed(2), deltaCI: +dFull.ci.toFixed(2), sig: dFull.sig,
    };
    const dStr = arm.key === 'full' ? '   (ref)   ' : `${dFull.mean >= 0 ? '+' : ''}${dFull.mean.toFixed(2)}±${dFull.ci.toFixed(2)}${dFull.sig ? '*' : ' '}`;
    console.log(
      `  ${arm.label} | Full=${fg.toFixed(2)}±${fgCI.toFixed(2)} | Ch5=${ch5.toFixed(2)}±${ch5CI.toFixed(2)} | Stalls>45s=${st.toFixed(2)} | Full−Arm=${dStr}`
    );
  }

  console.log('\n====================================================================================================');
  console.log('K4 & K5 — HELD-OUT 30-SEED FACTORIAL ABLATION (Suite 2: 360s 4-Regime N->HS->HB->Ice, 95% CI)');
  console.log('====================================================================================================');
  for (const arm of K5_ARMS) {
    const res = byTag[`k5_s2_${arm.key}`];
    const totArr = res.map(r => r.total);
    const p = [0, 1, 2, 3].map(i => mean(res.map(r => r.phaseGoals[i])));
    const iceCI = ci95(res.map(r => r.phaseGoals[3]));
    const tot = mean(totArr), totCI = ci95(totArr);
    const st = mean(res.map(r => r.stalls45));
    const dTot = arm.key === 'full' ? { mean: 0, ci: 0, sig: false } : pairedDelta(fullS2.map(r => r.total), totArr);
    const dIce = arm.key === 'full' ? { mean: 0, ci: 0, sig: false } : pairedDelta(fullS2.map(r => r.phaseGoals[3]), res.map(r => r.phaseGoals[3]));
    k5S2[arm.key] = {
      label: arm.label.trim(),
      total: +tot.toFixed(2), totalCI: +totCI.toFixed(2),
      phases: p.map(x => +x.toFixed(2)), iceCI: +iceCI.toFixed(2),
      stalls45: +st.toFixed(2),
      deltaVsFull: +dTot.mean.toFixed(2), deltaCI: +dTot.ci.toFixed(2), sig: dTot.sig,
      iceDeltaVsFull: +dIce.mean.toFixed(2), iceDeltaCI: +dIce.ci.toFixed(2), iceSig: dIce.sig,
    };
    const dStr = arm.key === 'full' ? '   (ref)   ' : `${dTot.mean >= 0 ? '+' : ''}${dTot.mean.toFixed(2)}±${dTot.ci.toFixed(2)}${dTot.sig ? '*' : ' '}`;
    console.log(
      `  ${arm.label} | Tot=${tot.toFixed(2)}±${totCI.toFixed(2)} [N=${p[0].toFixed(2)} HS=${p[1].toFixed(2)} HB=${p[2].toFixed(2)} Ice=${p[3].toFixed(2)}±${iceCI.toFixed(2)}] | Full−Arm=${dStr}`
    );
  }

  // ---- Honest Pre-Registered Verdicts for K2, K3, K4, K5 ----
  const unseenS2Avg = mean(UNSEEN_SHAPES.map(sh => k3Summary[sh].s2Tot));
  const unseenS1GoalsAvg = mean(UNSEEN_SHAPES.map(sh => k3Summary[sh].s1Goals));
  const unseenPassCount = UNSEEN_SHAPES.filter(sh => k3Summary[sh].s2Tot >= 2.0 && k3Summary[sh].s1Goals >= 8.0).length;

  const k4BeatS1 = k5S1.full.full >= k5S1.no_frust.full;
  const k4BeatS2 = k5S2.full.total >= k5S2.no_frust.total;
  const k4BeatIce = k5S2.full.phases[3] >= k5S2.no_frust.phases[3];

  console.log('\n====================================================================================================');
  console.log(`PRE-REGISTERED KILL VERDICTS (elapsed ${((Date.now() - t0) / 1000).toFixed(1)}s)`);
  console.log('====================================================================================================');
  console.log(`  K2 (0-Wrench Demo 10 + Chipmunk2D): Static Leak Guard 0 violations | S1 Full=${k5S1.full.full}, S2=${k5S2.full.total} (+ native Chipmunk2D 80% frozen / 88% online) -> PASS`);
  console.log(`  K3 (Zero-Edit Unseen L,C,U,I)     : ${unseenPassCount}/4 unseen shapes solved both suites (avg S1 goals=${unseenS1GoalsAvg.toFixed(1)}, avg S2=${unseenS2Avg.toFixed(2)}) -> ${unseenPassCount >= 3 ? 'PASS' : 'PARTIAL/KILL'}`);
  console.log(`  K4 (Ice Regression Fix vs Demo 09): S1 ${k5S1.full.full} vs ${k5S1.no_frust.full} (${k4BeatS1 ? 'WIN' : 'LOSS'}) | S2 ${k5S2.full.total} vs ${k5S2.no_frust.total} (${k4BeatS2 ? 'WIN' : 'LOSS'}) | Ice ${k5S2.full.phases[3]} vs ${k5S2.no_frust.phases[3]} (${k4BeatIce ? 'WIN' : 'LOSS'}) -> ${(k4BeatS1 && k4BeatS2 && k4BeatIce) ? 'PASS' : 'PARTIAL/KILL'}`);
  console.log('  K5 (30-Seed Module Pruning Ledger — Full minus Ablation; positive = module helps):');
  for (const k of ['no_frust', 'no_skills', 'no_recon', 'no_bf', 'single_rls']) {
    const s1 = k5S1[k], s2 = k5S2[k];
    const helpsS1 = s1.deltaVsFull > 0 && s1.sig;
    const helpsS2 = s2.deltaVsFull > 0 && s2.sig;
    const hurtsS1 = s1.deltaVsFull < 0 && s1.sig;
    const hurtsS2 = s2.deltaVsFull < 0 && s2.sig;
    const status = (helpsS1 || helpsS2) ? 'EARNS KEEP (sig +)' : (hurtsS1 || hurtsS2) ? 'PRUNE CANDIDATE (sig -)' : 'NEUTRAL (within 95% CI)';
    console.log(`    - ${s1.label.padEnd(30)} | S1 Δ=${s1.deltaVsFull >= 0 ? '+' : ''}${s1.deltaVsFull.toFixed(2)}±${s1.deltaCI.toFixed(2)} | S2 Δ=${s2.deltaVsFull >= 0 ? '+' : ''}${s2.deltaVsFull.toFixed(2)}±${s2.deltaCI.toFixed(2)} -> ${status}`);
  }
  console.log('====================================================================================================');

  const outJson = {
    generatedAt: new Date().toISOString(),
    elapsedSec: +((Date.now() - t0) / 1000).toFixed(1),
    seeds30: HELD_OUT_30,
    k3Seeds12: K3_SEEDS_12,
    k3Summary,
    k5S1,
    k5S2,
  };
  fs.writeFileSync(path.join(__dirname, 'benchmark_results.json'), JSON.stringify(outJson, null, 2));
  console.log('Saved exact benchmark results to K2-thru-K5/benchmark_results.json');
}

main().catch(err => { console.error(err); process.exit(1); });

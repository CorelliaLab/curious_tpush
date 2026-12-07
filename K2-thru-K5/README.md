# K2–K5 — Unified Curious Manipulator (Full Demo 10 Organism, Zero Oracles)

Built directly on top of [`K1_leak_excision/`](../K1_leak_excision/), this directory preserves the **entire live 60 FPS Demo 10 organism** (5-Chapter Adaptive Textbook, 2×2 Factorial Live Lab, Sparse Goal Discovery + Pad Swap, Multi-Slot Physics Bank + Reconsolidation, Elastic Procedural Skill Bank, Live Drive Meters, Mental Map overlays, and Blank-Slate reset) while resolving **all four remaining pre-registered Kill Criteria (K2, K3, K4, K5)** in one unified codebase:

1. **K2 — Wrench & Contact Sensor Excision (`sim.js`):**
   - Deletes simulator `inContact`, `fxLoc`, `fyLoc`, and `tau0` from `stepWorld` observations and replaces every agent contact/force read with pure kinematic proprioceptive estimation (`estimateKinematicContact`: learned effector acceleration residual `predPax - obsPax` + unexpected object acceleration `objAccErr`).
   - Enforced by an expanded automated **Static Leak Guard** (`K1 + K2 + K3`: `0` occurrences of shape, coverage, gust, contact, or wrench oracles inside agent code).
   - Paired with [`K2_pymunk_port/`](../K2_pymunk_port/) for external bit-exact native C `Chipmunk2D` (`pymunk`) strict `> 95%` Shapely overlap parity (`80%` frozen / `88%` online).
2. **K3 — Zero-Edit Unseen Non-T Shapes (`T`, `L`, `C`, `U`, `I`):**
   - Parameterizes world/evaluator box geometry into `SHAPE_DEFS = { T, L, C, U, I }` (invisible to the agent) with a live Shape Switcher in `index.html`.
3. **K4 — Coasting-Bounded `joltEscape` (Ice Regression Fix):**
   - Bounds frustration escape impulse, rollout horizon, wall-coasting penalty, and settle pause by the active slot's learned damping `muEff` and stopping distance `tSpeed / muEff`.
4. **K5 — Held-Out 30-Seed Factorial Ablation & Module Pruning Audit (`verify.js`):**
   - Runs 30 fresh held-out seeds (`5001..5552`, 95% CIs, paired deltas) comparing Full `K2-thru-K5` against ablations removing **Frustration**, **K4 Coast Bound**, **Procedural Skills**, **Reconsolidation**, **Boredom+Focus**, and **Multi-Slot Bank** (vs. Single-Slot Fast RLS).

## Run

```bash
node K2-thru-K5/verify.js
```

See [`RESULTS.md`](RESULTS.md) for the complete 30-seed held-out results, 95% confidence intervals, K3 unseen-shape transfer table, K4 Ice verdict, and K5 module pruning ledger.

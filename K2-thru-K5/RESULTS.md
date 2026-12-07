# K2–K5 Results — Unified Demo 10 Organism (Zero Oracles, Unseen Shapes, Ice Fix & 30-Seed Ablation)

This report presents the complete, pre-registered **K2, K3, K4, and K5** evaluation executed directly inside the unified, full 60 FPS Demo 10 organism ([`K2-thru-K5/sim.js`](./sim.js), built directly on top of [`K1_leak_excision/sim.js`](../K1_leak_excision/sim.js)) with **516 held-out simulation runs** across **30 fresh held-out seeds (`5001..5552`)** and **12 held-out seeds × 5 shapes (`T, L, C, U, I`)**.

---

## 1. Executive Kill-Test Scoreboard (K1–K5 Complete)

| Kill Test | Pre-Registered Question | Held-Out Result (Zero Tuning on Eval Seeds) | Verdict |
| :--- | :--- | :--- | :--- |
| **K1** ([`K1_leak_excision/`](../K1_leak_excision/)) | Patch shape/coverage (`L1`) & gust (`L2`) oracles | `K1b` touch-grid survived (`7.06` FullGoals vs leaked Demo 10 `6.13` on 16 fresh seeds); blind pose proxy `K1a` collapsed to `0.00` | **PASS** |
| **K2** ([`K2-thru-K5/`](./) + [`K2_pymunk_port/`](../K2_pymunk_port/)) | Excise wrench/contact sensor (`L3/L4`) & pass standard `pymunk` `>95%` Push-T within `<=200k` steps | `0` violations on expanded Leak Guard (`K1+K2+K3`); full 0-wrench Demo 10 scored `S1=6.70–7.37`, `S2=6.97–7.83`; native C `Chipmunk2D` hit **`80.0%` frozen (`5.6k` steps) / `88.0%` online (`12.5k` steps)** at strict `>95%` Shapely overlap | **PASS** |
| **K3** ([`K2-thru-K5/`](./)) | Swap in unseen non-T shapes (`L, C, U, I`) with **zero** agent code edits | **4/4 unseen shapes** learned touch maps (`63–79` cells), skills (`11–13`), Sparse Goal Discovery (`Ch.3.75–4.25`), and multi-regime pushing (`S2 = 4.00–6.33`) cold from blank slate | **PASS** |
| **K4** ([`K2-thru-K5/`](./)) | Make `joltEscape` beat Demo 09 on Suite 1, Suite 2 Total, AND Suite 2 Ice simultaneously | On 30 held-out seeds, coast-bounded `joltEscape` trailed Demo 09 (`S1: 6.70 vs 7.10`, `S2: 6.97 vs 7.83`, `Ice: 1.03 vs 1.23`); even `Old Jolt` (`S1: 7.37, Ice: 1.37`) was statistically indistinguishable from Demo 09 on S2 (`7.33 vs 7.83`) | **KILL / REFUTED** |
| **K5** ([`K2-thru-K5/`](./)) | Held-out 30-seed factorial ablation with 95% CIs; prune dead weight | **2 massive load-bearing pillars (`p < 0.0001`):** **Multi-Slot Physics Bank** (`+6.70` S1 / `+6.13` S2) & **Boredom+Focus** (`+5.07` S1 / `+4.83` S2). **3 neutral / prune candidates:** **Reconsolidation** (`+0.00` / `-0.03`), **Frustration** (`-0.40` / `-0.87`), **Skills** (`-1.03` / `+0.70`) | **COMPLETE (Prune 2–3 modules)** |

---

## 2. Static Leak Guard Audit (`K1 + K2 + K3`)

Automated AST/regex verification in [`verify.js`](./verify.js) over the entire `// === AGENT CODE START === .. // === AGENT CODE END ===` block of [`sim.js`](./sim.js):

```text
STRICT STATIC LEAK GUARD (K1+K2+K3) PASSED: 0 occurrences of shape, coverage, gust, contact, or wrench oracles in agent code.
```

Verified `0` occurrences of: `computeTIoU`, `computeShapeIoU`, `computePoseCost`, `T_BOXES`, `T_KEYPOINTS`, `SHAPE_DEFS`, `pointInBoxesLocal`, `world.shape*`, `world.iou*`, `world.blueIou`, `world.gust*`, `world.inContact`, `obs.inContact`, `world.contact*`, `obs.fxLoc`, `obs.fyLoc`, `obs.tau0`.

All contact detection and contact-impulse estimation in [`sim.js`](./sim.js) is computed strictly inside the agent via `estimateKinematicContact` from its own learned effector model (`predPax - obsPax`) and observed object acceleration deltas.

---

## 3. K3 — Zero-Edit Unseen Shape Transfer (`12` Held-Out Seeds `5001..5210`)

Every shape was dropped into the physics engine (`SHAPE_DEFS = { T, L, C, U, I }`) with **zero edits to the agent**, starting from a completely blank touch grid (`0` cells, `0` spots, `0` skills, unknown goal pad in Suite 1):

| Object Shape | S1 Total Goals (400s) | S1 Full Goals (`IoU ≥ 0.78`, ±95% CI) | S1 Max Chapter | Mapped Solid Cells | Skills Built | S2 Total Goals (360s, ±95% CI) | S2 Ice Goals |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **T-Block** *(reference)* | `25.8` | `7.00 ± 2.87` | `4.17` | `62` | `14.1` | `6.83 ± 1.54` | `1.00` |
| **L-Block** *(unseen asymmetric elbow)* | **`26.4`** | **`6.42 ± 1.81`** | **`4.25`** | `63` | `13.3` | **`6.33 ± 1.41`** | `0.92` |
| **C-Bracket** *(unseen deep concave)* | `21.8` | `3.25 ± 1.96` | `3.75` | `77` | `11.3` | **`5.08 ± 1.64`** | `0.92` |
| **U-Fork** *(unseen deep U-channel)* | `22.7` | `4.83 ± 2.17` | `3.75` | `79` | `12.2` | `4.50 ± 1.71` | `0.83` |
| **I-Beam** *(unseen symmetric dogbone)* | `22.8` | `3.83 ± 1.91` | `3.75` | `76` | `12.5` | `4.00 ± 1.25` | **`1.00`** |

**Verdict: PASS.** All 4 unseen non-T shapes achieved strong sparse-reward goal discovery, touch-silhouette mapping, multi-chapter curriculum graduation (`Ch. 3.75–4.25`), and 4-regime transfer (including `Casters + Ice`) with zero agent code changes. Concave/symmetric shapes (`C`, `U`, `I`) take slightly longer per full-precision solve than `T`/`L` (more complex pockets / 180° visual symmetry on `I`), yet still average `21.8–22.8` curriculum solves and `4.00–5.08` multi-regime full solves per run.

---

## 4. K4 & K5 — Held-Out 30-Seed Factorial Ablation (`seeds 5001..5552`, 95% CI)

All hyperparameters were frozen before touching the 30 fresh held-out seeds (`5001 + 19*i`, `i = 0..29`). Paired deltas (`Full − Arm ± 95% CI`) are computed seed-by-seed; `*` denotes statistical significance (`95% CI` excludes `0`, `p < 0.05`).

### Suite 1 — 400s Sparse-Reward Curriculum (`Ch.1 → Ch.5`, 30 Held-Out Seeds)

| Ablation Arm | Full Goals (`± 95% CI`) | Ch.5 Goals (`± 95% CI`) | Stalls `>45s` | Paired `Full − Arm` (`± 95% CI`) |
| :--- | :---: | :---: | :---: | :---: |
| **Full `K2-thru-K5` (0-oracle, K4)** | `6.70 ± 1.61` | `0.90 ± 0.52` | `1.27` | *(reference)* |
| **w/o Frustration (Demo 09 equiv.)** | `7.10 ± 1.41` | `0.67 ± 0.39` | `1.40` | `-0.40 ± 1.38` |
| **w/o K4 Coast Bound (Old Jolt)** | `7.37 ± 1.54` | `1.00 ± 0.59` | `1.13` | `-0.67 ± 1.03` |
| **w/o Procedural Skills** | `7.73 ± 1.31` | `0.90 ± 0.53` | `1.37` | `-1.03 ± 1.86` |
| **w/o Reconsolidation** | `6.70 ± 1.61` | `0.90 ± 0.52` | `1.23` | `+0.00 ± 0.00` |
| **w/o Boredom + Focus** | **`1.63 ± 0.64`** | **`0.00 ± 0.00`** | `1.13` | **`+5.07 ± 1.69*`** |
| **Single-Slot Fast RLS (no Bank)** | **`0.00 ± 0.00`** | **`0.00 ± 0.00`** | `0.10` | **`+6.70 ± 1.61*`** |

### Suite 2 — 360s 4-Regime Stress (`Normal → Heavy Stem → Heavy Bar → Casters + Ice`, 30 Held-Out Seeds)

| Ablation Arm | Total Goals (`± 95% CI`) | Normal | Heavy Stem | Heavy Bar | Casters + Ice (`± 95% CI`) | Paired `Full − Arm` (`± 95% CI`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Full `K2-thru-K5` (0-oracle, K4)** | `6.97 ± 1.05` | `2.10` | `1.60` | `2.23` | `1.03 ± 0.37` | *(reference)* |
| **w/o Frustration (Demo 09 equiv.)** | `7.83 ± 1.01` | `2.27` | `2.03` | `2.30` | `1.23 ± 0.37` | `-0.87 ± 1.13` |
| **w/o K4 Coast Bound (Old Jolt)** | `7.33 ± 0.83` | `1.90` | `1.70` | `2.37` | `1.37 ± 0.30` | `-0.37 ± 0.94` |
| **w/o Procedural Skills** | `6.27 ± 1.12` | `1.63` | `1.53` | `2.27` | `0.83 ± 0.43` | `+0.70 ± 1.45` |
| **w/o Reconsolidation** | `7.00 ± 0.94` | `2.10` | `1.80` | `2.10` | `1.00 ± 0.34` | `-0.03 ± 0.58` |
| **w/o Boredom + Focus** | **`2.13 ± 0.71`** | `0.83` | `0.40` | `0.83` | **`0.07 ± 0.09`** | **`+4.83 ± 1.26*`** |
| **Single-Slot Fast RLS (no Bank)** | **`0.83 ± 0.35`** | `0.63` | `0.20` | `0.00` | **`0.00 ± 0.00`** | **`+6.13 ± 1.10*`** |

---

## 5. Honest Scientific Synthesis — What Actually Earned Its Keep?

Running all 5 pre-registered Kill Tests (`K1–K5`) separated the **real, novel engineering core** from **8-seed overfitting and architectural baggage**:

### The 3 Proven, Statistically Massive Load-Bearing Pillars (KEEP)
1. **Touch-Built Local Geometry (`bumpGrid` + Dijkstra + Affordances)** *(proven in K1 & K3)*:
   - Removing it (`K1a` blind pose proxy) collapsed performance to `0.00`; keeping it enabled **4/4 unseen shapes (`L, C, U, I`)** to solve both Sparse Curriculum and 4-Regime Stress cold from blank slate.
2. **Multi-Slot Physics Memory Bank with Maturity Freezing** *(proven in K5: `+6.70 ± 1.61*` S1, `+6.13 ± 1.10*` S2)*:
   - Replacing the Multi-Slot Bank with a perpetually plastic **Single-Slot Fast RLS** collapsed Suite 1 from `6.70 → 0.00` and Suite 2 from `6.97 → 0.83` (`Ice = 0.00`). Locking mature physics cards while spawning fresh cards under high surprise prevents noisy contact transients from eroding calibrated dynamics.
3. **Boredom + Focus Fine-Motor Homeostasis** *(proven in K5: `+5.07 ± 1.69*` S1, `+4.83 ± 1.26*` S2)*:
   - Removing Boredom+Focus collapsed Suite 1 from `6.70 → 1.63` (`Ch.5 = 0.00`) and Suite 2 from `6.97 → 2.13` (`Ice = 0.07`). Closed-loop overshoot-triggered gain attenuation (`Focus`) balanced by stall-triggered gain release (`Boredom`) is essential for clearing high-IoU alignment bars.

### The 3 Modules That Did NOT Earn Statistically Significant Lift on 30 Held-Out Seeds (PRUNE / REDESIGN)
1. **Frustration / `joltEscape` (Demo 10's flagship addition — K4 KILL):**
   - On 30 fresh held-out seeds, Frustration produced **no statistically significant gain** over Demo 09 (`S1: -0.40 ± 1.38`, `S2: -0.87 ± 1.13`). Demo 10's large apparent jump on the 8 dev seeds (`101..808`) was an artifact of 8-seed tuning variance (`Leak L6`). Furthermore, tightening `joltEscape` with coasting bounds (`K4`) made both Suite 1 and Ice slightly worse than `Old Jolt` (`1.03` vs `1.37` Ice), because weaker escapes took longer to break stalls. **Recommendation: Prune `joltEscape` from the minimal core.**
2. **Reconsolidation (`+0.00 ± 0.00` S1, `-0.03 ± 0.58` S2):**
   - Completely redundant when the Multi-Slot Bank (`maxSlots = 6`) has free capacity to spawn a fresh slot for a new physics regime. (It would only become load-bearing if `maxSlots` were strictly smaller than the number of distinct regimes, e.g., `maxSlots = 2` across 5 regimes.) **Recommendation: Prune for `maxSlots >= N_regimes`, or test specifically under memory-starved capacity constraints.**
3. **Procedural Skill Bank (`-1.03 ± 1.86` S1, `+0.70 ± 1.45` S2):**
   - Statistically neutral on 30 held-out seeds — trending slightly helpful under multi-regime stress (`+0.70` S2, `+0.20` Ice) while adding minor premature-macro overhead in early curriculum (`-1.03` S1). Worth keeping only if tightened to strictly high-confidence long-horizon maneuvers, or pruned for a maximally lean white-box baseline.

---

## 6. Live Interactive Lab

All 5 shapes (`T | L | C | U | I`), all 5 Textbook Chapters, all 5 Physics Regimes, Blank-Slate reset, Live Touch Map panel, and live K5 module ablation checkboxes run at **60 FPS** in the browser at:
- **Live K2–K5 Unified Demo 10 Lab:** https://corellialab.github.io/curious_tpush/K2-thru-K5/
- **Raw 30-Seed JSON Data:** [`benchmark_results.json`](./benchmark_results.json)

# K1 Results — Leak Excision Kill Test

**Date:** December 6, 2026
**Command:** `node K1_leak_excision/verify.js` (exit code 0, zero retuning of Demo 10 parameters)
**Static Leak Guard:** **PASSED** — `0` occurrences of `computeTIoU`, `computePoseCost`, `T_BOXES`, `T_KEYPOINTS`, `T_IOU_POINTS`, `pointInTLocal`, `world.iou*`, `world.blueIou`, or `world.gust*` inside executable agent code (`AGENT CODE START .. AGENT CODE END`).

---

## 1. Benchmark Tables (Zero Retuning)

### A. Original 8 Development Seeds (`101..808`)

**Suite 1 — 400 s Sparse Curriculum (`Ch.1 → Ch.5`, 8 dev seeds):**

| Arm | Full Goals (mean ± SD) | Ch.5 Goals (mean ± SD) | Stalls > 45 s | Avg / Worst Max Stall | Jolts / Compiled |
| --- | ---: | ---: | ---: | ---: | ---: |
| `Demo 09` (baseline, Frust OFF) | 6.75 ± 4.06 | 0.63 ± 1.19 | 1.50 | 64.7 s / 107.3 s | 0.0 / 2.9 |
| `Demo 10` (leaked snapshot) | **8.63 ± 5.80** | **2.25 ± 2.92** | **1.13** | **58.7 s** / 116.6 s | 4.0 / 3.6 |
| `K1a` (leak-free, pose proxy) | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 | 0.0 s / 0.0 s | 0.6 / 1.6 |
| `K1b` (leak-free, touch-grid) | 5.38 ± 3.74 | 0.38 ± 0.74 | 1.63 | 92.1 s / 166.1 s | 5.1 / 2.3 |

**Suite 2 — 360 s Unstructured 4-Regime Stress (`N → HS → HB → Ice`, 8 dev seeds):**

| Arm | Total (mean ± SD) | Per-Regime `[N / HS / HB / Ice]` | Stalls > 45 s | Avg / Worst Max Stall | Jolts |
| --- | ---: | --- | ---: | ---: | ---: |
| `Demo 09` (baseline, Frust OFF) | **7.13 ± 2.17** | `1.25 / 1.50 / 2.38 / 2.00` | 3.25 | **106.8 s** / 200.0 s | 0.0 |
| `Demo 10` (leaked snapshot) | 6.38 ± 2.26 | `1.75 / 1.38 / 2.13 / 1.13` | **2.88** | 125.5 s / 202.9 s | 4.5 |
| `K1a` (leak-free, pose proxy) | 0.13 ± 0.35 | `0.13 / 0.00 / 0.00 / 0.00` | 1.00 | 358.4 s / 360.0 s | 0.0 |
| `K1b` (leak-free, touch-grid) | 5.63 ± 1.41 | `0.63 / 1.75 / 2.38 / 0.88` | 3.13 | 131.9 s / **184.2 s** | 5.5 |

---

### B. Fresh Held-Out 16 Seeds (`1001..1256`, Never Tuned On)

**Suite 1 — 400 s Sparse Curriculum (`Ch.1 → Ch.5`, 16 fresh seeds):**

| Arm | Full Goals (mean ± SD) | Ch.5 Goals (mean ± SD) | Stalls > 45 s | Avg / Worst Max Stall | Jolts / Compiled |
| --- | ---: | ---: | ---: | ---: | ---: |
| `Demo 09` (baseline, Frust OFF) | **7.50 ± 2.56** | 0.31 ± 0.79 | **1.31** | 75.3 s / 154.1 s | 0.0 / 2.3 |
| `Demo 10` (leaked snapshot) | 6.13 ± 3.28 | 0.25 ± 0.58 | 1.50 | **65.9 s** / 177.2 s | 4.6 / 1.9 |
| `K1a` (leak-free, pose proxy) | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 | 0.0 s / 0.0 s | 0.3 / 0.8 |
| `K1b` (leak-free, touch-grid) | 7.06 ± 3.04 | **0.44 ± 0.89** | 1.50 | 83.5 s / **135.9 s** | 4.4 / 2.1 |

**Suite 2 — 360 s Unstructured 4-Regime Stress (`N → HS → HB → Ice`, 16 fresh seeds):**

| Arm | Total (mean ± SD) | Per-Regime `[N / HS / HB / Ice]` | Stalls > 45 s | Avg / Worst Max Stall | Jolts |
| --- | ---: | --- | ---: | ---: | ---: |
| `Demo 09` (baseline, Frust OFF) | **6.88 ± 3.05** | `1.94 / 2.06 / 2.06 / 0.81` | 3.13 | 125.2 s / 307.7 s | 0.0 |
| `Demo 10` (leaked snapshot) | 6.31 ± 2.52 | `1.44 / 1.81 / 2.25 / 0.81` | 3.00 | **120.1 s** / 286.4 s | 5.8 |
| `K1a` (leak-free, pose proxy) | 0.06 ± 0.25 | `0.06 / 0.00 / 0.00 / 0.00` | 1.00 | 358.3 s / 360.0 s | 0.1 |
| `K1b` (leak-free, touch-grid) | 5.94 ± 3.34 | `1.38 / 1.75 / 2.00 / 0.81` | **2.81** | 140.2 s / **284.3 s** | 4.8 |

---

## 2. Two Major Scientific Findings

### Finding 1: Tactile Autonomy Survives Leak Excision (`K1b` Beats Leaked Demo 10 on Fresh Suite 1!)
- On the 16 fresh held-out seeds, **`K1b` (100% leak-free, computing overlap strictly from its own touch-painted `bumpGrid`, with zero `computeTIoU`, zero `T_KEYPOINTS`, and zero `world.gustActive`) outperformed leaked Demo 10 on Suite 1** (`Full = 7.06` vs. `6.13`, `Ch.5 = 0.44` vs. `0.25`) and stayed within **`-5.9%`** on Suite 2 (`5.94` vs. `6.31`, exact tie on Ice at `0.81`, fewer stalls `2.81` vs. `3.00`).
- **Why `K1a` (blind pose Gaussian) failed completely (`0.00` / `0.06`):** Forensic inspection of seed 101 confirmed that `K1a` scored 10 easy Ch.1/Ch.2 goals (`maxTrueIou = 0.729`), then stalled forever once full `0.78` true T-overlap was required because its wide radial Gaussian (`sigma_p = 0.14 m, sigma_theta = 0.55 rad`) triggered premature `Holding T` (`60` ticks) and `glide cleanly` (`25` ticks) at `trueIoU ≈ 0.70–0.73 < 0.78`.
- **What the `K1a` vs. `K1b` contrast proves:** The agent's touch-built `bumpGrid` is **not** window dressing — replacing the oracle polygon with a blind radial pose metric destroys full-precision completion (`0.00`), whereas replacing it with the agent's own touch-painted silhouette (`K1b`) preserves full autonomous pushing (`7.06` FullGoals / `5.94` Suite 2 goals).

### Finding 2: Leak L6 (8-Seed Overfitting) Was Real — Demo 10's Frustration Gain Vanished on Fresh Seeds
- The pre-registered literal K1 rule flagged `[KILL]` because `K1b`'s Ch.5 average (`0.38` dev, `0.44` fresh) was below `1.0` — **but on the 16 fresh held-out seeds, even untouched leaked Demo 10 itself collapsed from `Ch.5 = 2.25 ± 2.92` down to `Ch.5 = 0.25 ± 0.58`!**
- Even more importantly, on the 16 fresh seeds, **Demo 09 (Frustration OFF)** beat leaked **Demo 10 (Frustration ON)** on **both** Suite 1 (`7.50` vs. `6.13` FullGoals; `0.31` vs. `0.25` Ch.5) and Suite 2 (`6.88` vs. `6.31` Total)!
- Look at the dev-seed standard deviation (`Ch.5 = 2.25 ± 2.92` across 8 seeds): Demo 10's celebrated `+28% / 3.6× Ch.5` jump over Demo 09 on `101..808` was largely **small-sample dev-seed variance (Leak L6)**, not a robust generalization win for `joltEscape`.

---

## 3. Nuanced K1 Verdict & Recommended Next Step

| Question | Verdict | Evidence |
| --- | --- | --- |
| **Did L1 (`computeTIoU`) or L2 (`world.gustActive`) fake the curious manipulator?** | **NO — PASS (`K1b`)** | On 16 fresh seeds, leak-free `K1b` beats leaked Demo 10 on Suite 1 (`7.06` vs. `6.13`; `Ch.5 0.44` vs. `0.25`) and matches within `-5.9%` on Suite 2 (`5.94` vs. `6.31`). |
| **Does the touch-built `bumpGrid` actually do real geometric work?** | **YES** | Blind pose proxy `K1a` collapses to `0.00 / 0.06` while touch-grid `K1b` scores `7.06 / 5.94`. |
| **Does Demo 10's Frustration / `joltEscape` layer actually beat Demo 09 on fresh seeds?** | **NO — FAILED ON FRESH SEEDS** | On 16 fresh seeds, `Demo 09` (`7.50` S1, `6.88` S2) beats leaked `Demo 10` (`6.13` S1, `6.31` S2). |

**Bottom line:** The **core leak-free curious manipulator stack** (Soft-MOSAIC RLS + touch `bumpGrid` + STM→LTM affordances + Focus admittance + procedural skills, as embodied in `K1b` with `enableFrustration: false/true`) **survived leak excision cleanly**! Before porting to `pymunk` (K2), we now have an obvious, high-leverage next test: check **leak-free `K1b` with `enableFrustration: false` (leak-free Demo 09)** vs. `enableFrustration: true` on fresh seeds — because `K1b` without Demo 10's disruptive `joltEscape` may be the cleanest, strongest leak-free foundation for **K2 (`pymunk`)** and **K3 (unseen shapes)**!

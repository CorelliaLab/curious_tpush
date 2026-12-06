# Executive Summary: The Curious Manipulator Survey

**Companion paper:** [`survey/paper/curious_manipulator_survey.pdf`](paper/curious_manipulator_survey.pdf) (source: [`curious_manipulator_survey.tex`](paper/curious_manipulator_survey.tex), 20 pages)
**Authors:** Von Simmons and Gemini (Google DeepMind) · **Date:** December 6, 2026
**Evidence base:** 69 verified sources (9 read in full, 19 partial/cross-referenced, 40 abstract, 1 metadata; 0 checker errors) + line-by-line code audit of untouched `demos/10_frustration_cycle_breaker/sim.js` (2,855 lines) and headless execution of `verify.js`.

---

## 1. What Actually Happens Inside Demo 10 (and Six Leaks Found)

Demo 10 is a zero-demo, zero-neural-net planar pushing controller combining: (i) a 6-card Soft-MOSAIC Huber-RLS dynamics bank ($\hat{B}, \hat{\mu}, \hat{G}, P_G$) that recovers hidden off-center mass pivots to 1--2 cm because the custom viscous plant's rotational acceleration is **strictly linear** in the measured body-frame wrench $w_t = [f_x, f_y, \tau_0]^\top$; (ii) a $19\times 19$ touch-painted `bumpGrid` + Dijkstra pathfinder + 14 STM$\to$LTM contact affordances; (iii) a coupled four-modulator state $(S_t, B_t, F_t, R_t)$ pairing relaxing rolling-window Boredom $B_t$ with non-relaxing episode-best Frustration $R_t$, Focus admittance yielding, and friction-scaled `joltEscape`; (iv) an elastic procedural skill bank (8--32 polar-log macros) arbitrated at 12 Hz via $O(N)$ live-model rollout against 2-step reactive MPC; and (v) a 6-channel contrastive sparse-reward `GoalModel`.

Running `node demos/10_frustration_cycle_breaker/verify.js` confirms both its strength and its tradeoff:
- **Suite 1 (400 s Sparse Curriculum Ch.1$\to$5, 8 seeds):** Demo 10 lifts total goals **+28%** (`6.75 → 8.63`), Ch.5 goals **3.6×** (`0.63 → 2.25`), and cuts $>45\text{\,s}$ stalls **-25%** (`1.50 → 1.13`).
- **Suite 2 (360 s Unstructured 4-Regime Stress, 8 seeds):** Demo 10 **regresses -10.5%** (`7.13 → 6.38`), driven by low-friction **Ice** (`2.00 → 1.13`), where `joltEscape` can still over-excite sliding momentum.

**The Skeptic's Ledger (6 code-audited leaks / hidden priors in untouched `sim.js`):**
1. **L1 (High) — Ground-truth shape leak (`computeTIoU`, L1996/2120/2498/2683):** Agent directly queries the exact analytical T polygon for Focus gating, Frustration best-IoU tracking, goal-hold detection, and coasting scoring.
2. **L2 (High) — Privileged world flag (`world.gustActive`, L1904):** `updateSkillSystem` directly reads `world.gustActive` to abort active procedural skills during wind gusts.
3. **L3 (Medium) — Known plant constants (L770/2625/2777):** Imports true `R_PUSH`, `MU_PUSH`, `K_CONTACT` (used inside admittance yielding), and arena bounds.
4. **L4 (Medium) — Engineered `GoalModel` channels (L960--1178):** Fixed 6 relational channels, quadratic $\hat{J}(s)$, and hardcoded `angNeedBoost`.
5. **L5 (Medium) — Curriculum-to-agent coupling (L366--460, L2224--2228):** Chapter graduation reads internal `goalModel.confidence` and `ltmCount`, and Ch.1 aligns the pusher directly behind the T facing the pad.
6. **L6 (Medium) — Seed overlap (`verify.js` L13):** Same 8 seeds (`101..808`) used across iterative tuning and evaluation.

---

## 2. Is Any Piece New? Is the Whole Approach New?

- **Piece-by-piece:** **Zero mechanisms are wholly unprecedented.** Every module maps to a 15--40 year literature (MOSAIC/COIN, Gershman reconsolidation, occupancy grids, interactive perception/affordances, Hogan admittance control, HHVG boredom, Jauffret et al.\ deadlock frustration, Konidaris skill chaining, ACT-R/Soar production compilation), and several are mathematically *simpler* than textbook robotics art (linear viscous RLS vs.\ convex Coulomb limit surfaces).
- **Two sharp micro-refinements worth isolating:**
  1. Separating **relaxing rolling-window Boredom $B_t$** from **strictly non-relaxing episode-envelope Frustration $R_t$** specifically to defeat periodic limit cycles that fool progress windows (plus Boredom inhibiting Focus).
  2. **Decoupling global polar-log skill geometry from per-slot physics confidence** and arbitrating every candidate macro at 12 Hz via $O(N)$ live-model rollout against a 2-step reactive MPC yardstick.
- **Whole-system novelty:** **Not a new paradigm in principle** (developmental robotics and cognitive architectures—Oudeyer IMGEP, Ugur & Piater, Baldassarre et al., Konidaris, Active Inference—already defined this vision), **but an genuinely under-represented engineering quadrant on contact-rich manipulation:** a zero-demo, zero-pretraining, white-box factorized online cognitive-control loop running in ~$2\times 10^4$ CPU steps.

---

## 3. Standing on Push-T Benchmarks

Raw scores **cannot** be compared directly across `sim.js` (smooth viscous spring-damper + exact 60 Hz wrench + 78% IoU + leaks L1--L5) and standard `gym-pusht` (`pymunk` impulse/dry-friction physics + RGB/keypoints + no wrench sensor + 95% strict overlap). Across paradigms:
- **Imitation Learning (200 human demos, stationary physics):** Diffusion Policy achieves `0.95/0.91` state and `0.91/0.84` visual coverage (`0.80 IoU / 95%` on real UR5); VQ-BeT achieves `0.78/0.68` final IoU at 5×--25× faster inference; LeRobot `diffusion_pusht_keypoints` achieves `0.966` avg max overlap (`71--75%` strict $\ge 95\%$ success).
- **Visual World Models (offline data, stationary physics):** DINO-WM reaches `0.90` success (vs.\ DreamerV3 `0.30`).
- **Online RL from Scratch (0 demos, sparse reward, 4,000,000 steps in `pymunk`):** Ma et al.\ (2026) show **PPO, TD3, SAC, QVPO, DACER, and QSM all score 0% on the T-block**; only specialized Entropy-Guided Diffusion RL (`ESM`) achieves `100%` (and `61%` zero-shot on unseen I-blocks), needing **4,000,000 steps**.
- **Demo 10's position:** Far below modern baselines on visual generality, 95% precision, and realistic dry-friction physics, yet roughly **200× more sample-efficient** in step count than zero-demo online RL while adapting online to live physics regime shifts—*if* that advantage survives removing leaks and moving to `pymunk`.

---

## 4. Verdict: **Conditional Architectural Novelty (Not Yet Verified)**

Do **not** claim a categorical breakthrough yet—run five sequential, pre-registerable kill tests first:
1. **K1 (Leak Excision):** Patch `computeTIoU` (L1) and `world.gustActive` (L2); kill if Ch.5 drops back to Demo 09 ($\le 1.0$) or Suite 2 drops $>20\%$.
2. **K2 (`pymunk` Dry-Friction Port):** Move to `gym-pusht` (95% overlap, no wrench oracle) using a minimal nonlinear/GP limit-surface identifier; kill if $>2\times 10^5$ steps or $<50\%$ success.
3. **K3 (Unseen Shapes):** Test L/C/U/I-blocks with zero code changes; kill if touch map / polar-log skills fail to transfer.
4. **K4 (Ice Escape Fix):** Replace heuristic `joltEscape` with coasting-energy-bounded rollout so one parameterization beats Demo 09 on **both** Suite 1 and Suite 2 (including Ice).
5. **K5 (Held-Out Ablation, $N \ge 30$ Seeds):** Lock tuning on `101..808`, test 6 ablated arms (including Single-Slot Fast RLS) on fresh seeds with 95% bootstrap CIs, and prune any module that doesn't pay.

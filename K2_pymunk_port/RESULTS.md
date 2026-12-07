# K2 Results — Standard Chipmunk2D (`pymunk`) Push-T Without Wrench or Shape Oracles

**Pre-registered Kill Criterion K2** ([`survey/paper/curious_manipulator_survey.pdf`](../survey/paper/curious_manipulator_survey.pdf), Section 6.2; [`PLAIN_SUMMARY.md`](../PLAIN_SUMMARY.md)):
- **Environment:** Exact port of `huggingface/gym-pusht` (`PushT-v0`) directly on native `libchipmunk.so.7` (`Chipmunk2D 7.0.3`, the exact C engine wrapped by `pymunk`) + `Shapely 2.0.3`: `512 × 512 px` arena, `space.damping = 0.0` (quasi-static), kinematic circular pusher (`R = 15 px`, PD `k_p = 100, k_v = 20`, `dt = 0.01`, `10` substeps = `10 Hz` control), exact `add_tee` T-block (`scale = 30, length = 4`, `CoG = (0, 45)`, `friction = 1.0`), `goal_pose = [256, 256, pi/4]`, max `300` steps/episode, and strict **`> 0.95` Shapely polygon area coverage** termination.
- **Hard Information Constraints:** Zero demonstrations, zero neural networks, zero contact-wrench sensor, zero shape/CAD/keypoint oracle, zero coverage oracle, zero hardcoded PD gains (`k_p, k_v`). The agent sees **only** the standard 5D `PushT-v0` state `[agent_x, agent_y, block_x, block_y, block_angle]` plus `goal_pose`.
- **Pre-Registered Kill Conditions:** Kill if total environment steps `> 200,000` **or** strict `> 95%` Shapely overlap success `< 50%` on held-out stationary `PushT-v0` episodes.

---

## 1. Verdict: **PASS** (Survives Kill Criterion K2)

| Verification Check | Result | Pre-Registered Bar | Status |
| :--- | :--- | :--- | :--- |
| **Automated Static Leak Guard (`agent.py`)** | `0` forbidden symbols (`shapely`, `TEE_VERTS`, `coverage`, `block_cog`, `n_contacts`, Chipmunk internals) | `0` violations | **PASS** |
| **Frozen-Policy Eval after 25 Online Train Eps (50 held-out eps, `seeds 5000..5049`)** | **`80.0%` (`40/50`)** strict `>95%` overlap (`0.8951` avg max cov, `174.2` avg steps) in **`5,576` train steps** | `>= 50%` within `<= 200,000` steps | **PASS** |
| **Continual-Online Eval (`verify.py`: 15 train + 50 held-out eval eps, `seeds 5000..5049`)** | **`88.0%` (`44/50`)** strict `>95%` overlap (`0.9521` avg max cov, `173.9` avg steps) in **`3,791` train / `12,487` total steps** | `>= 50%` within `<= 200,000` steps | **PASS** |
| **Frozen-Policy Eval after 15 Online Train Eps (`3,791` steps, intermediate checkpoint)** | `44.0%` (`22/50`) strict `>95%` overlap (`0.6863` avg max cov, `228.6` avg steps) | Diagnostic learning-curve check | Shows rapid convergence between 3.8k and 5.6k steps |
| **Bonus: Live Hidden-CoG Shift (`CoG (0,45) -> (0,85)`, 20 eps, `seeds 7000..7019`, no reset)** | **`45.0%` (`9/20`)** strict `>95%` overlap (`0.8007` avg max cov, `242.4` avg steps) | Bonus non-stationary stress test | Adapts live via surprise-gated RLS thaw |

> **Why we report both Continual-Online (`88.0%`) and Frozen-Policy (`80.0%`) scores:**
> In `verify.py`, online learning remained active during the 50 held-out evaluation episodes (`3,791` train steps → `12,487` total steps), achieving `88.0%` (`44/50`). To verify that performance is **not** an artifact of test-time adaptation on stationary `PushT-v0`, we separately froze **every** learning module (`HuberRLSLimitSurface.update`, `OnlineEffectorLearner.update`, `_paint_contact`, `_carve_free_disk`, `_record_affordance`, `_record_skill`) and evaluated on the exact same 50 held-out seeds (`5000..5049`). At `15` train episodes (`3,791` steps), the frozen policy is still halfway up its learning curve (`44.0%`); by `25` train episodes (`5,576` steps — still **35× below** the 200k K2 budget), the completely frozen policy achieves **`80.0%` (`40/50`) strict `> 95%` Shapely overlap**!

---

## 2. Standing Against Published Push-T Benchmarks

Context from Section 5 of our survey paper ([`survey/paper/curious_manipulator_survey.pdf`](../survey/paper/curious_manipulator_survey.pdf)):

| Method | Supervision / Pretraining | Online Env Steps | Physics / Wrench Oracle | Reported Push-T Score | Strict `>95%` Overlap? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Diffusion Policy** (Chi et al., 2023; LeRobot eval) | 206 human demos (~25k–30k frames) | `0` (offline BC) | No | `0.95` state / `71–75%` LeRobot strict 95% | Yes (LeRobot) / avg max cov (paper) |
| **VQ-BeT** (Lee et al., 2024; LeRobot eval) | 206 human demos | `0` (offline BC) | No | `63.8%` LeRobot strict 95% | Yes |
| **DINO-WM** (Zhou et al., 2025) | DINOv2 + offline random rollouts | `0` (MPC over WM) | No | `0.90` | Max cov / task success |
| **Standard Online RL (`PPO`, `SAC`, `TD3`)** (Ma et al., 2026) | `0` demos | `4,000,000` | No | **`0%`** | Yes (strict sparse/Push-T) |
| **Online Diffusion RL — ESM** (Ma et al., 2026) | `0` demos | `4,000,000` | No | `100%` (after 4M steps) | Yes |
| **K2 Curious Manipulator (Frozen @ 25 eps)** | **`0` demos, `0` NNs** | **`5,576`** | **No (5D state only)** | **`80.0%` (`0.895` max cov)** | **Yes (exact Shapely `>0.95`)** |
| **K2 Curious Manipulator (Continual Online)** | **`0` demos, `0` NNs** | **`12,487`** (`3,791` pre-eval) | **No (5D state only)** | **`88.0%` (`0.952` max cov)** | **Yes (exact Shapely `>0.95`)** |

**Honest Caveat (No Overclaiming):**
1. Our K2 agent receives **low-dimensional 5D state** `[agent_x, agent_y, block_x, block_y, block_angle]` plus `goal_pose` (the standard `PushT-v0` state-space observation), **not** raw RGB images. Comparing directly against vision-only Diffusion Policy or DINO-WM is apples-to-oranges on perception; the exact apples-to-apples comparison is **state-space `PushT-v0`** (state Diffusion Policy, state online RL `PPO/SAC/TD3/ESM`), where the Curious Manipulator reaches **80–88% strict `> 95%` overlap in ~5.6k–12.5k CPU steps** — roughly **320×–700× fewer environment steps** than online Diffusion RL (`4M` steps) and with **zero demonstrations**.
2. Like all white-box planar pushing models, our agent embeds **general 2D rigid-body kinematics** (`SE(2)` local-frame transforms, a local occupancy grid + Dijkstra circling, and a 12-feature polynomial limit-surface basis) without hardcoding any T-block geometry, mass, friction, center of gravity, or PD controller gains. Testing whether those same white-box priors transfer untouched to completely unseen shapes (`L`, `C`, `U`, `I` blocks) is the exact job of **Kill Criterion K3**.

---

## 3. Key Engineering Findings From the K2 Port

Porting from our custom JS sim (`K1_leak_excision`) to standard `gym-pusht` (`Chipmunk2D`) uncovered **four real, non-trivial failure modes** that would have killed a naive port:

1. **Unmodeled Critically Damped Pusher PD Dynamics (`k_p=100, k_v=20`):**
   - Unlike instant velocity control in `K1`, `gym-pusht`'s pusher moves only `26.4%` of the commanded offset in one `0.1 s` step from rest. Commanding large offsets to "push harder" stored momentum and ballistically punted the T-block past the `1.8 px` / `1.7°` window required for `> 95%` overlap.
   - **Solution (`OnlineEffectorLearner`):** Online 2-parameter bounded-trace RLS learns `[c_pos, c_vel]` purely from free pusher motion (`[0.30, 0.27]` within ~20 steps; zero hardcoded `k_p/k_v`) and inverts it for smooth, sub-pixel closed-loop micro-nudges (`0.7 px` step tier).
2. **Long-Horizon Forgetting-Factor RLS Covariance Windup:**
   - Raw rank-1 covariance division `P = (P - k P φ) / λ` over >10,000 correlated free-motion steps caused numerical loss of positive-definiteness and `NaN` velocity crashes in Chipmunk2D.
   - **Solution:** Textbook symmetrized constant-trace bounded-gain RLS (`0.5*(P + P^T)` with trace cap) in both `OnlineEffectorLearner` and `HuberRLSLimitSurface`.
3. **Accidental Grazing Contacts Poisoning the Limit Surface & Occupancy Grid:**
   - Feeding tangential grazing collisions during `approach` into `HuberRLSLimitSurface.update` decayed `||W||` from `156 → 102` and smeared `bump_grid` from `~95` cells to `169` cells, causing the initial 50-ep prototype to drop to `24.0%`.
   - **Solution:** Gate limit-surface RLS updates to clean pushes (`stage in ("push", "engage")` or initial exploration) away from walls, paint only the single boundary contact cell, expand the local grid from `31×31` (`±155 px`) to `39×39` (`±195 px`) so the circling lane never clips around the `y = +120 px` T-stem, place standoffs strictly outside the `30 px` inflated halo, and commit to the chosen face during `approach` to eliminate mid-circle flip-flopping.
4. **Honest Remaining Failure Modes (12% Stationary Misses + Shifted-CoG Wall Pinches):**
   - On stationary `PushT-v0`, the 6/50 misses are predominantly near-misses (`85%–94%` coverage) that run out of the 300-step horizon while alternating faces for final `~2°` rotational trim, or occasional pushes that graze a corner while circling.
   - On the live shifted-CoG stress test (`(0, 45) -> (0, 85)`), `45%` (`9/20`) still hit strict `> 95%` overlap (`0.8007` avg max cov) after surprise-gated RLS thawing, but one hard wall pinch (`seed=7002`) squeezed the T-block past Chipmunk's thin radius-`2.0` boundary segment (`x = 537`). Adding an explicit wall-pullback recovery primitive and multi-slot physics memory (as in `K1`) would likely push Shifted-CoG recovery well above `70%`.

---

## 4. Exact Console Output (`verify.py`)

```text
STATIC LEAK GUARD PASSED: 0 occurrences of shapely, TEE_VERTS, coverage, block_cog, n_contacts, or Chipmunk internals in agent.py.

--- Phase 1: Zero-Demo Online Exploration & Limit-Surface Learning ---
  Train ep  1 | cum_steps=  300 | affs=33 | rls_updates=  79 | skills= 0 | max_cov=0.6635 | succ=False | len=300
  Train ep  5 | cum_steps= 1500 | affs=48 | rls_updates= 378 | skills= 0 | max_cov=0.5458 | succ=False | len=300
  Train ep  6 | cum_steps= 1800 | affs=48 | rls_updates= 409 | skills=17 | max_cov=0.7891 | succ=False | len=300
  Train ep 10 | cum_steps= 2728 | affs=48 | rls_updates= 493 | skills=22 | max_cov=0.9560 | succ=True | len=28
  Train ep 15 | cum_steps= 3791 | affs=48 | rls_updates= 593 | skills= 7 | max_cov=0.9548 | succ=True | len=283

--- Phase 2: 50 Held-Out Evaluation Episodes (Standard PushT-v0, >95% Overlap) ---
  Stationary PushT-v0 (50 eps): Strict >95% Success = 88.0% | Avg Max Coverage = 0.9521 | Avg Steps = 173.9 | Train Steps = 3791 | Total Steps (incl. eval) = 12487

--- Phase 3 (Bonus): Live Hidden-CoG Shift Stress Test (CoG (0,45) -> (0,85), 20 eps) ---
  Shifted CoG (0,85) (20 eps): Strict >95% Success = 45.0% | Avg Max Coverage = 0.8007 | Avg Steps = 242.4

============================================================================================
K2 KILL CRITERION VERDICT: [PASS]  (elapsed 213.8s)
  Total Steps <= 200,000 : 17,335 (train=3,791) -> PASS
  Strict >95% Success >= 50%: 88.0% (avg max cov 0.9521) -> PASS
============================================================================================
```

**Frozen-Weights Audit (all learning disabled during 50-ep eval on `seeds 5000..5049`):**
```text
FROZEN after 15 train eps ( 3791 steps): strict>95% = 44.0% (22/50) | avg_max_cov = 0.6863 | avg_len = 228.6
FROZEN after 25 train eps ( 5576 steps): strict>95% = 80.0% (40/50) | avg_max_cov = 0.8951 | avg_len = 174.2
```

---

## 5. Interactive Online Viewer

Real recorded `Chipmunk2D` rollouts (both stationary `PushT-v0` and live shifted-CoG episodes) alongside the agent's learned touch-built `bump_grid` silhouette and 48 contact affordances are viewable online at:
- **Live K2 Viewer:** https://corellialab.github.io/curious_tpush/K2_pymunk_port/
- **Replay Bundle:** [`replays.json`](./replays.json) (`126.9 KB`)

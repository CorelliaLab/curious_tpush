# Plain-Language Summary: Did We Actually Build Something New in Demo 10?

**Full survey paper:** [`survey/paper/curious_manipulator_survey.pdf`](survey/paper/curious_manipulator_survey.pdf) (20 pages, 69 verified sources)
**Technical executive summary:** [`survey/SUMMARY.md`](survey/SUMMARY.md) · **Reference audit:** [`survey/REFERENCES_AUDIT.md`](survey/REFERENCES_AUDIT.md)
**Audited snapshot:** [`demos/10_frustration_cycle_breaker/sim.js`](demos/10_frustration_cycle_breaker/sim.js) (kept 100% untouched)

---

## Why we stopped to check our own work

Watching Demo 10 run is exciting: without a single human demonstration, without any neural network training, and without being handed a CAD model of the T-block, a small 2,855-line JavaScript agent pokes around to learn how its own pusher moves, bumps around the T-block to map its shape, figures out which pad gives sparse reward, discovers hidden off-center weights within ~1–2 cm when physics suddenly change (Normal, Heavy Stem, Heavy Bar, Ice), slows down into gentle micro-pushes near the goal, compiles recurring push sequences into reusable multi-step skills, and breaks itself out of stubborn stalls.

Whenever a home-grown system looks *that* good in a custom simulator, the right scientific move is to get suspicious. Before building anything bigger, we froze Demo 10 completely untouched and asked four blunt questions:

1. **What is actually happening mathematically under the hood** — and are there any hidden cheats or leaks helping it look smarter than it is?
2. **Which parts are genuinely new** versus rediscoveries of existing robotics, control, RL, and neuroscience ideas?
3. **Is the overall approach categorically new** as an integrated system?
4. **Where does Demo 10 actually stand against published Push-T benchmarks?**

---

## 1. What is actually happening under the hood (and the 6 leaks we caught)

Stripped of the brain-inspired names ("curiosity", "boredom", "reconsolidation", "stigmergy", "frustration"), Demo 10 is a **white-box, factorized control loop** made of five interlocking parts:

- **Fast linear physics learner (Soft-MOSAIC + Huber RLS):** Keeps up to 6 small 18-number physics "cards" and blends them by prediction error. Why does it find hidden weights to 1–2 cm in seconds? Because inside `sim.js`'s custom viscous physics, rotational acceleration is **strictly linear** in the exact contact force and torque `(fx, fy, tau0)` handed to the agent at 60 Hz — so simple least-squares regression solves for the hidden pivot directly by dividing two learned numbers.
- **Touch map + contact spots:** Paints a 19×19 grid wherever the pusher bumps the block, runs Dijkstra pathfinding to walk around corners, and locks reliable push spots from short-term into long-term memory.
- **Four coupled mood dials (Surprise, Boredom, Focus, Frustration):** Surprise triggers exploratory wiggles and memory updates; Boredom tracks short-term stalls and inhibits Focus so the agent doesn't freeze; Focus slows pushes down near the pad and backs off smoothly if contact force spikes; Frustration watches a *strictly non-relaxing* episode best score so repetitive loops can't fool Boredom, eventually triggering a committed escape push (`joltEscape`).
- **Live-checked procedural skill bank:** Groups recurring contact moves into multi-step macros (8–32 slots), stores their geometry globally in a polar-log coordinate frame, tracks per-physics reliability separately, and forces every macro to beat a 2-step reactive planner in a quick mental simulation through the *current* physics card before firing.
- **Sparse-reward goal guesser:** Compares 6 pre-built distance/angle channels whenever a binary reward fires to infer which pad matters and build an internal quadratic cost.

Running `node demos/10_frustration_cycle_breaker/verify.js` confirms both a real win and a real weakness:
- **Sparse Curriculum (Suite 1, 400 s, 8 seeds):** Demo 10 boosts total goals **+28%** (`6.75 → 8.63`), boosts hard Chapter 5 goals **3.6×** (`0.63 → 2.25`), and cuts long stalls (>45 s) by **25%**.
- **Unstructured 4-Regime Stress (Suite 2, 360 s, 8 seeds):** Demo 10 actually **scores 10.5% worse** than Demo 09 (`7.13 → 6.38`), specifically because `joltEscape` still over-pushes the slippery **Ice** regime (`2.00 → 1.13`).

### The Skeptic's Ledger: 6 hidden helpers found in untouched `sim.js`

A hostile reviewer reading the code line-by-line would immediately flag six things that undercut a "pure blank-slate" claim:

1. **Leak L1 (High) — Ground-truth shape oracle (`computeTIoU`):** Even though pathfinding genuinely uses the touch-built `bumpGrid`, the agent directly calls `computeTIoU` (which reads the exact true T-block polygon) in four places: Focus gating (L1996), Frustration best-score tracking (L2120), goal-hold checking (L2498), and coasting scoring (L2683).
2. **Leak L2 (High) — Privileged wind flag (`world.gustActive`):** Inside the skill monitor (L1904), the agent directly checks `world.gustActive` to cancel an active skill during a wind gust instead of noticing the gust purely from physics prediction error.
3. **Leak L3 (Medium) — Known robot & spring constants:** The agent directly imports exact `R_PUSH`, `MU_PUSH`, arena limits, and `K_CONTACT` (used to compute compliant push yield).
4. **Leak L4 (Medium) — Hand-crafted goal channels:** `GoalModel` doesn't discover what a goal is from scratch; it scores 6 pre-wired relational features with a fixed quadratic cost and a hardcoded `angNeedBoost` helper.
5. **Leak L5 (Medium) — Teacher peeks inside the student's head:** Chapter 1 and 2 graduation directly inspect internal agent variables (`goalModel.confidence >= 0.62`, `ltmCount >= 5`), and Chapter 1 starts the pusher lined up right behind the T facing the pad.
6. **Leak L6 (Medium) — Same 8 seeds for tuning and testing:** Seeds `101..808` were reused across development and final evaluation, with no held-out seed set or confidence intervals yet.

---

## 2. Did we invent anything new?

### Piece by piece: No brand-new inventions, but two genuinely sharp refinements
Every single piece sits on 15–40 years of published research:
- Soft-MOSAIC multiple models (Haruno et al., 2001) & contextual inference (`COIN`, Heald et al., 2021)
- Memory reconsolidation (Nader et al., 2000; Gershman et al., 2017)
- Occupancy grids (Elfes, 1989), interactive perception (Bohg et al., 2017), and robotic affordances (Şahin et al., 2007; Ugur & Piater, 2015; Baldassarre et al., 2019)
- Compliant admittance/impedance control (Hogan, 1985)
- Curiosity vs. boredom drives (Schmidhuber, 1991; Oudeyer et al., 2007; Yu et al., 2019 HHVG) and **a robotic frustration neuron specifically built to detect and break deadlocks** (Jauffret et al., 2013)
- Skill chaining & compilation (Sutton et al., 1999; Konidaris & Barto, 2009; Konidaris et al., 2018; ACT-R, Anderson et al., 2004; Soar, Laird, 2012)

In fact, several pieces in Demo 10 are mathematically *simpler* than textbook robotics (for example, linear viscous RLS instead of dry-friction Coulomb limit surfaces).

However, **two specific couplings really are crisp engineering refinements worth isolating:**
1. **Two-timescale Boredom vs. Frustration for limit cycles:** Separating a *relaxing* short-window Boredom meter (which periodic loops can accidentally reset) from a *strictly non-relaxing* episode-best Frustration meter that breaks stubborn cycles—while having Boredom inhibit Focus.
2. **Live-model mental-rollout competition for compiled skills:** Separating *where/how to push* (global polar-log skill geometry) from *does this work in today's physics?* (per-card confidence + 12 Hz rollout through the live active physics card against reactive MPC).

### As a whole system: Not a new paradigm in principle, *but* a rare and valuable engineering quadrant
In theory, developmental robotics (Oudeyer, Ugur & Piater, Baldassarre), cognitive architectures (ACT-R, Soar), and Active Inference already laid out this exact vision of an autonomous, curious, skill-compiling robot.

In *practice*, though, modern contact-rich manipulation has split almost completely into two camps:
- **Offline imitation & world models** (high visual accuracy, 200+ demos or offline datasets, zero online physics adaptation), and
- **Massive deep RL** (zero demos, millions of simulator steps, brittle exploration).

Almost nobody today is building **zero-demo, zero-pretraining, white-box factorized cognitive-control loops** that learn physics, touch geometry, sparse goals, compliant finishing, deadlock escape, and compiled multi-step skills simultaneously in ~20,000 steps on a single CPU. That is why Demo 10 feels categorically different when you watch it—even though its intellectual roots are classic.

---

## 3. Where does Demo 10 stand against Push-T benchmarks?

First, **raw scores cannot be compared directly.** Standard Push-T (`gym-pusht` in `pymunk`) uses hard impulse/dry-friction physics, gives **no force/torque wrench sensor** (only pixels or keypoints), keeps physics fixed, and demands **95% overlap** for strict success. Demo 10 uses smooth viscous spring-damper physics, gets exact 60 Hz contact wrenches, scores at **78% IoU**, and currently has Leaks L1–L5.

With that caveat front and center, the published Push-T landscape puts Demo 10 in sharp relief:

- **Offline Imitation Learning (200 human demos, fixed physics):** *Diffusion Policy* (Chi et al., 2023/2024) hits **0.95/0.91** (state) and **0.91/0.84** (RGB), plus **95% success on a real UR5 arm**; *VQ-BeT* (Lee et al., 2024) hits **0.78/0.68** final IoU 5×–25× faster; *LeRobot* `diffusion_pusht_keypoints` averages **0.966** overlap (**71–75%** strict ≥95% success).
- **Visual World Models (offline trajectories, fixed physics):** *DINO-WM* (Zhou et al., 2025) hits **0.90** success via test-time planning (vs. *DreamerV3* at **0.30**).
- **Online RL from Scratch (0 demos, sparse reward, `pymunk`):** This is the eye-opener. Ma et al. (2026) trained standard RL algorithms from scratch with a reverse curriculum for **4,000,000 steps**—and **PPO, TD3, SAC, QVPO, DACER, and QSM all scored 0% on the T-block**! Pushing a concave T requires disengaging and circling around lobes, which standard Gaussian exploration destroys. Only their specialized Diffusion RL (*ESM*) cracked it (**100%** on T, **61%** zero-shot on unseen I-blocks), still needing **4,000,000 steps**.
- **Where Demo 10 sits:** Demo 10 is nowhere close to Diffusion Policy, DINO-WM, or ESM on raw pixels, 95% precision, or realistic `pymunk` dry friction. *Conversely*, Demo 10 solves concave T-pushing from scratch in **~22,000–24,000 steps** (~200× fewer steps than ESM) while explicitly adapting to live physics switches—because it factorizes the world into explicit physics, explicit maps, explicit affordances, and explicit rollouts instead of asking one neural network to rediscover geometry and Newtonian mechanics from a sparse binary ping.

Right now, we just can't yet prove how much of that 200× step advantage comes from **smart white-box factorization** versus **easier viscous physics + wrench oracle + Leaks L1–L5**.

---

## 4. The honest verdict — and the 5 kill tests to run next

**Verdict: Conditional Architectural Novelty (Not Yet Verified).**

You did **not** fool yourself into thinking nothing interesting is happening—there is a real, under-explored engineering idea here about white-box factorized curious control bypassing the million-step RL exploration wall. *At the same time*, you cannot claim a benchmark-grade breakthrough until Demo 10 survives five sequential, falsifiable **kill tests**:

1. **K1 — Patch the leaks (cheapest, do this first):** Remove every call to `computeTIoU` (L1) and `world.gustActive` (L2) so the agent relies strictly on its own touch map and physics prediction errors. *Kill if Ch.5 goals collapse back to Demo 09 (≤ 1.0) or Suite 2 drops >20%.*
2. **K2 — Port to standard `pymunk` Push-T without a wrench sensor:** Test at the 95% overlap bar using kinematic impulse estimation + a minimal nonlinear/GP limit-surface model. *Kill if it needs >200k steps or stays below 50% success.*
3. **K3 — Swap in unseen shapes (L, C, U, I-blocks):** Zero code changes. *Kill if touch mapping and polar-log skills fail to transfer off the T-block.*
4. **K4 — Fix the Ice escape regression:** Make `joltEscape` respect low learned friction/coasting energy so one single setting beats Demo 09 on **both** Suite 1 and Suite 2 (including Ice).
5. **K5 — Held-out 30+ seed ablation:** Freeze all tuning from seeds `101..808`, run 30–50 fresh seeds with 95% confidence intervals comparing Full Demo 10 against versions with Frustration, Skills, Reconsolidation, Boredom-Focus, or the Multi-Slot Bank removed (testing against a Single-Slot Fast RLS baseline). *Prune any module that doesn't earn its keep.*

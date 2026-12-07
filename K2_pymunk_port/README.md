# K2 — Standard Chipmunk2D (`pymunk`) Push-T Port Without Wrench or Shape Oracles

This directory implements **Kill Criterion K2** from the Curious Manipulator survey ([`survey/paper/curious_manipulator_survey.pdf`](../survey/paper/curious_manipulator_survey.pdf), Section 6.2; [`PLAIN_SUMMARY.md`](../PLAIN_SUMMARY.md)).

## What Changed From K1 (`sim.js`) to K2 (`Chipmunk2D`)

1. **Exact `gym-pusht` (`PushT-v0`) Physics (`pusht_chipmunk_env.py`):**
   - Calls the native `libchipmunk.so.7` (`Chipmunk2D 7.0.3`, the exact C engine wrapped by `pymunk`) with `space.damping = 0.0` (quasi-static planar pushing), `512 × 512 px` arena, kinematic circular pusher (`radius = 15 px`, PD control `k_p = 100, k_v = 20`, 10 Hz action step / 100 Hz substeps), exact `add_tee` T-block (`scale = 30, length = 4`, `CoG = (0, 45)`, `friction = 1.0`), `goal_pose = [256, 256, pi/4]`, and exact `Shapely` polygon area coverage with strict **`> 0.95` success** within **300 steps/episode**.
2. **Strictly Zero Wrench Sensor & Zero Shape Oracle (`agent.py`):**
   - Observes **only** the standard 5D `PushT-v0` state `[agent_x, agent_y, block_x, block_y, block_angle]` plus `goal_pose`.
   - Learns its own 1-step PD effector response `[c_pos, c_vel]` online from free pusher motion (`OnlineEffectorLearner`, zero hardcoded `k_p, k_v`), detects contact purely from observed block kinematics (`||Δp_b|| > 0.25 px` or `|Δθ_b| > 0.0025 rad`), carves free space and paints tactile surfaces into a `39 × 39` local `bump_grid`, clusters up to 48 boundary contact affordances, and fits an online **12-feature polynomial limit-surface Huber-RLS + local Gaussian kernel residual** model directly from clean kinematic pushes `(r, u) -> (Δx_loc, Δy_loc, Δθ)`.
   - Automated **Static Leak Guard** in `verify.py` verifies `0` occurrences of `shapely`, `TEE_VERTS`, `coverage`, `block_cog`, `n_contacts`, or Chipmunk internals inside `agent.py`.
3. **Interactive Web Viewer (`index.html`):**
   - Renders real recorded `Chipmunk2D` rollouts (`replays.json`) alongside the agent's learned touch-built `bump_grid` silhouette and discovered push affordances on GitHub Pages.

## Run

```bash
/usr/bin/python3 K2_pymunk_port/verify.py
```

## Pre-Registered Kill Conditions

- **Step budget:** Total environment steps `<= 200,000` (zero offline demonstrations, zero pretraining).
- **Strict accuracy:** `>= 50%` strict **`> 95%` Shapely overlap success** on held-out standard `PushT-v0` episodes (max 300 steps).

See [`RESULTS.md`](RESULTS.md) for the recorded evaluation output and live physics-shift stress test.

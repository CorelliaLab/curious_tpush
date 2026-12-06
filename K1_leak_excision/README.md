# K1 — Leak Excision Kill Test

This directory implements **Kill Criterion K1** from the Curious Manipulator survey ([`survey/paper/curious_manipulator_survey.pdf`](../survey/paper/curious_manipulator_survey.pdf), Section 6.2; [`PLAIN_SUMMARY.md`](../PLAIN_SUMMARY.md)).

The original Demo 10 snapshot ([`demos/10_frustration_cycle_breaker/sim.js`](../demos/10_frustration_cycle_breaker/sim.js)) remains **100% untouched**. Here we remove all high-severity oracle leaks from the agent code with **zero retuning** of any other Demo 10 hyperparameter:

1. **Leak L1 excised (`computeTIoU` & `world.iouThresh`):** Removed from `updateFocusModulator`, `learnAgent` (Frustration episode-best tracking), `planBehavior` (goal-hold check), and `planBehavior` (coasting bonus). Replaced with two strictly shape-blind alternatives tested head-to-head:
   - **K1a (`overlapMode: 'pose'`):** Pure generic SE(2) pose-alignment kernel $\exp(-d^2/(2\sigma_p^2) - \Delta\theta^2/(2\sigma_\theta^2))$ with $\sigma_p = 0.14\text{\,m}, \sigma_\theta = 0.55\text{\,rad}$.
   - **K1b (`overlapMode: 'grid'`):** Self-overlap IoU computed directly from the agent's own touch-painted `bumpGrid` occupied cells (bilinearly sampled; smoothly blended from `pose` only while $<8$ cells are painted).
2. **Leak L2 excised (`world.gustActive`):** Removed from `updateSkillSystem` so skill interruption relies strictly on internal `agent.surprise`, `diverged`, and `agent.boredom`.
3. **Suite 2 shape-keypoint cleanup (`computePoseCost` / `T_KEYPOINTS`):** Replaced with a generic SE(2) quadratic cost $d^2 + 0.18\,\Delta\theta^2$ in `computeAgentInternalCost` (`oracleGoal = true`) so even Suite 2 uses zero T-block geometry.
4. **Automated Static Leak Guard:** `verify.js` parses the entire `AGENT CODE START .. AGENT CODE END` section of `sim.js` (comments stripped) and fails immediately if any forbidden symbol (`computeTIoU`, `computePoseCost`, `T_BOXES`, `T_KEYPOINTS`, `T_IOU_POINTS`, `pointInTLocal`, `world.iou*`, `world.blueIou`, `world.gust*`) appears.

## Run

```bash
node K1_leak_excision/verify.js
```

## Pre-Registered Kill Conditions

- **Kill condition (a):** Suite 1 Ch.5 completions collapse back to Demo 09 ($\le 1.0$).
- **Kill condition (b):** Suite 2 total goals drop more than $20\%$ below Demo 10.

See [`RESULTS.md`](RESULTS.md) for the recorded benchmark output and verdict on both the original 8 development seeds (`101..808`) and 16 fresh held-out seeds (`1001..1256`).

<!-- Generated from index.html by tools/page_to_md.py. Do not edit by hand: edit index.html and re-run. -->

> **For agents and anyone reading without a browser.** This is the full text of the interactive Open Perspective at https://corellialab.github.io/curious_tpush/ (source: https://github.com/CorelliaLab/curious_tpush). All three progressive depth layers (`01 / Surface`, `02 / Verification`, `03 / Formalism`) are extracted below. The live simulation runs on the page and is linked with its source files. Every benchmark number comes directly from `K2-thru-K5/verify.js` (`K2-thru-K5/benchmark_results.json`), `K2_pymunk_port/verify.py`, and `K1_leak_excision/verify.js`.

DECEMBER 7, 2026 • ARTIFACT: CURIOUS_TPUSH

/

DEPTH 01 // VISUAL ABSTRACT

# Curious Manipulation in 2D

Can a small transparent controller learn to push unknown objects by coaching and touch alone—and keep working when the dynamics suddenly change?

Paper

PDF ↗

CorelliaLab/curious_tpush

↗

Live Lab (K2–K5)

2D ↗

3D Arm

6-DOF ↗

Survey

PDF ↗

Agent Text

MD ↗

---

## Depth 01 / Surface — Visual Abstract

Epistemic Note // What We Intended to Build (Evaluate It Yourself)

0 DEMOS • 0 NEURAL NETS • 0 WRENCH SENSORS

This Open Perspective crosses control theory, robotics, reinforcement learning, and cognitive modeling, and was built iteratively with an AI collaborator. Because subtle interactions can hide inside multi-field code, **we frame everything here as what we intended to build and test—not as settled or definitive claims.** Following up on [*Mode Switch in 2D*](https://github.com/CorelliaLab/mode_switch_g), we aimed for a transparent controller that maps unknown objects by touch, learns via graduated coaching instead of human examples, and freezes specialist physics cards when dynamics shift. Every leak guard, live simulation, pass, *and* killed dead end is open below so you can judge for yourself.

NARRATED WALKTHROUGH (3M 06S) // REAL SIMULATION FOOTAGE

INTRO • 00:00

|

site/media ↗

Rendered directly from `K2-thru-K5/sim.js` & native `Chipmunk2D 7.0.3` (0 mockups) • [MP4](https://corellialab.github.io/curious_tpush/site/media/curious_manipulator.mp4) • [Captions (.vtt)](https://corellialab.github.io/curious_tpush/site/media/curious_manipulator.vtt)

What Emerged Without Demonstrations

## Four signature behaviors from real zero-oracle runs

With zero human trajectories, zero shape vertices, and zero force sensors, the factorized controller learns through graduated coaching and local contact kinematics. Click any card to jump to that chapter in the narrated video.

01 // COACHING & PATHING

00:23 • Jump to video ↗

### Sweeping Concave Circling

Starts blind under a 5-chapter adaptive coach with binary reward pings. Disengages cleanly, routes its own touch-grid Dijkstra arc all the way around a concave lobe, and drives the block onto the target pad.

02 // ZERO-EDIT TRANSFER

00:58 • Jump to video ↗

### Sculpting Unseen Shapes by Touch

Swap in unseen `L`, `C`, `U`, or `I` blocks with zero code edits. Starting from 0 cells, the agent carves free space, paints 63–79 solid silhouette cells, and promotes reliable long-term push spots live.

03 // FROZEN MEMORY BANK

01:21 • Jump to video ↗

### Sudden Dynamics Shift & Gust Recovery

When hidden weights or slippery ice abruptly change how the block slides, Surprise spawns a new specialist physics card instead of letting contact transients erode earlier calibration—flipping our negative result from `mode_switch_g`.

04 // FINE ALIGNMENT (CHIPMUNK2D)

01:58 • Jump to video ↗

### Nimble Sub-Pixel Finishing (>95%)

On standard dry-friction `Chipmunk2D PushT-v0` with 5D state only, Focus throttling and an online-learned pusher inverse alternate tiny damped nudges until Shapely overlap crosses strict `>95%` (80% frozen / 88% online).

> **Live simulation** (runs in the browser, not in this file): [open it](https://corellialab.github.io/curious_tpush/#sandbox-wrapper). Source: [`K2-thru-K5/sim.js`](https://github.com/CorelliaLab/curious_tpush/blob/main/K2-thru-K5/sim.js).

3D View // 6-DOF Inverse Kinematics

### See the same controller drive a 3D robot arm

Exact analytical 6-DOF inverse kinematics (`0.00 mm` tip error) drives a downward-pointing finger on this exact zero-oracle engine—with 360° camera orbit & zoom, direct 3D block dragging, and a top-down Picture-in-Picture camera that renders the arm transparent for 2D straight from 3D.

Switch to 3D View

↗

Opens full-screen WebGL studio

Next Depth // 02 / Verification

### Did it cheat? Five kill gates, leak guards & honest dead ends

Our early prototype hid six subtle simulator shortcuts. See how we excised them, ran 516 held-out verification runs plus native Chipmunk2D `PushT-v0`, killed our Ice escape fix (K4), and isolated the two modules doing the real work (K5).

---

## Depth 02 / Verification — Kill Criteria & Audits

02 / Verification

## Did it cheat? Kill criteria, audits & dead ends

Rigor is instrumental: after freezing our 10-demo exploratory prototype, a 69-source audit caught six hidden helpers (L1–L6). We stripped them out, enforced automated Static Leak Guards, and ran five pre-registered kill tests across 516 held-out simulation runs plus native Chipmunk2D.

516 HELD-OUT RUNS (K1–K5)

•

K1, K2 & K3 PASSED

•

K4 KILLED

•

K5: 2 LOAD-BEARING PILLARS, 3 PRUNE CANDIDATES

Launch Live K2–K5 Lab

↗

GATE K1 // LEAK EXCISION (L1 & L2)

PASSED

### Touch-Grid Self-IoU Replaces Ground-Truth Overlap

Deleting ground-truth `computeTIoU` (L1) and privileged `world.gustActive` (L2) proved touch mapping is genuinely load-bearing: a blind pose proxy (`K1a`) collapsed to `0.00`, while evaluating overlap purely on the agent's own touch-painted grid (`K1b`) beat our leaked Demo 10 prototype across 16 fresh seeds (`1001–1256`).

K1b TOUCH-GRID:

7.06 ± 3.04

K1a BLIND POSE:

0.00

GATE K2 // 0-WRENCH NATIVE CHIPMUNK2D

PASSED

### Standard Dry-Friction PushT-v0 Without Force Sensors

Excised the contact wrench sensor and ported the core loop to bit-faithful `libchipmunk.so.7` + `Shapely` at strict `>95%` overlap using 5D state only. Pre-registered bar: `≥50%` within `≤200k` steps. Cleared frozen in `5,576` steps (vs. 0% for standard online RL and 4M steps for online diffusion RL).

FROZEN (5.6K STEPS):

80.0% (40/50)

ONLINE (12.5K):

88.0% (44/50)

GATE K3 // ZERO-EDIT UNSEEN SHAPES

PASSED

### Blank-Slate Transfer Off the T-Block (L, C, U, I)

To verify no hidden T-geometry assumptions survived K1, we dropped four unfamiliar concave and symmetric shapes (`L-Block`, `C-Bracket`, `U-Fork`, `I-Beam`) into the arena with zero agent edits across 12 fresh seeds (`5001–5210`). All four sculpted dense touch silhouettes and solved both curriculum and 4-regime physics shifts.

UNSEEN SHAPES SOLVED:

4 / 4

CELLS MAPPED:

63–79 CELLS

GATE K4 // ICE ESCAPE FIX (FRUSTRATION)

KILLED

### Coasting-Bounded joltEscape Failed on 30 Fresh Seeds

On our original 8 development seeds, Demo 10's Frustration cycle-breaker looked like a 3.6× Ch.5 win. On 30 held-out seeds (`5001–5552`), coasting-bounded `joltEscape` trailed Demo 09 across Suite 1 (`6.70` vs. `7.10`), Suite 2 (`6.97` vs. `7.83`), and Ice (`1.03` vs. `1.23`). The earlier lift was small-sample variance (Leak L6).

ICE: 1.03 vs 1.23 (DEMO 09)

VERDICT: PRUNE FROM CORE

GATE K5 // 30-SEED FACTORIAL ABLATION (516 HELD-OUT RUNS)

AUDITED

### Only Two Internal Modules Earned Statistically Significant Lift — Three Are Prune Candidates

Testing every module head-to-head on 30 never-seen seeds (`5001–5552`, paired `Full − Arm ± 95% t-CI`) stripped our 10-demo prototype down to a lean three-pillar core (Touch Geometry + Multi-Slot Bank + Boredom/Focus) and flipped our negative multi-slot memory finding from [`mode_switch_g`](https://github.com/CorelliaLab/mode_switch_g).

KEEP (p < 0.0001, 95% CI EXCLUDES 0)

Multi-Slot Physics Bank:

+6.70 ± 1.61*

(S1) /

+6.13 ± 1.10*

(S2)

Boredom + Focus Dials:

+5.07 ± 1.69*

(S1) /

+4.83 ± 1.26*

(S2)

PRUNE / REDESIGN (CI CROSSES ZERO)

Procedural Skill Macros:

-1.03 ± 1.86

(S1) /

+0.70 ± 1.45

(S2)

Frustration (

-0.40 / -0.87

) & Reconsolidation (

+0.00 / -0.03

)

Static Leak Guard, Seed Isolation & Explicit Scope Audit

AUDIT 01 // STATIC LEAK GUARD

Automated oracle token scanning

Both benchmark runners (

node K2-thru-K5/verify.js

and

python3 K2_pymunk_port/verify.py

) parse the agent source block before running a single seed and abort immediately if any forbidden token appears—excising shape polygons, ground-truth

computeTIoU

,

world.gustActive

, contact booleans, and wrench sensors.

RESULT: 0 VIOLATIONS ACROSS 21 FORBIDDEN JS TOKENS & 7 PYTHON TOKENS.

AUDIT 02 // EXPLICIT BOUNDARIES

What a 2D simulation cannot prove

All tuning stayed on legacy seeds

101..808

; all K3/K4/K5 numbers come from fresh held-out seeds

5001..5552

written verbatim to

benchmark_results.json

. Three explicit caveats remain: (1) both environments provide clean 5D rigid-body coordinates, not raw RGB pixels; (2) K3 unseen shapes have been run in viscous JS, not yet dry-friction Chipmunk2D; and (3)

GoalModel

selects from 6 pre-structured pose channels (L4).

BONUS SHIFTED-COG CHIPMUNK2D RECOVERY: 45% (9/20) — HONEST BOUNDARY FOR NEXT PORT.

Inspect Directly In Browser

### Full-screen interactive labs & frozen archive

View archived v2 Open Perspective skin ↗

3D Demo • 6-DOF IK Arm + Top-Down PiP

Launch 3D Studio ↗

#### 3D 6-DOF Inverse-Kinematics Robot Arm

Full 3D WebGL view driving an articulated 6-DOF arm with a downward-pointing finger via exact analytical IK (`0.00 mm` error) on the real `K2-thru-K5/sim.js` engine—complete with 360° orbit/zoom, direct 3D block dragging, and a right-side transparent-arm Picture-in-Picture top-down 2D camera.

Unified Lab • Latest

Open ↗

#### K2–K5 Full 60 FPS Lab

Complete zero-oracle organism with 5 shapes (`T/L/C/U/I`), 5-Chapter Textbook, Live Touch Map, Drive Meters, Blank Slate reset, and live K4/K5 ablation toggles.

K2 • Chipmunk2D 7.0.3

Open ↗

#### Native PushT-v0 Replay Viewer

Inspect real recorded `libchipmunk.so.7` + `Shapely` runs (blank-slate Ep 1→15, 88% stationary, 45% shifted CoG) with live touch-map overlays.

K1 • Leak Excision

Open ↗

#### K1a vs. K1b Comparison Lab

Compare blind pose proxy (`K1a`, collapses to 0.00) directly against touch-grid self-IoU (`K1b`) with zero shape or gust oracles.

Archive • Demos 01–10

Open ↗

#### Frozen Exploratory Prototype Arc

Untouched stepping-stone prototypes (Demos 01–10) frozen prior to K1–K5 audit so anyone can diff exactly what changed.

Individual exploratory demos: [01](https://corellialab.github.io/curious_tpush/demos/01_manipulation_dynamics/) • [02](https://corellialab.github.io/curious_tpush/demos/02_boredom_surprise/) • [03](https://corellialab.github.io/curious_tpush/demos/03_boredom_reconsolidation/) • [04](https://corellialab.github.io/curious_tpush/demos/04_multijoint_locomotion/) • [05](https://corellialab.github.io/curious_tpush/demos/05_pusht_dynamics/) • [06](https://corellialab.github.io/curious_tpush/demos/06_pusht_emergent_skills/) • [07](https://corellialab.github.io/curious_tpush/demos/07_pusht_fine_control/) • [08](https://corellialab.github.io/curious_tpush/demos/08_pusht_skill_accumulation/) • [09](https://corellialab.github.io/curious_tpush/demos/09_curriculum_goal_discovery/) • [10](https://corellialab.github.io/curious_tpush/demos/10_frustration_cycle_breaker/)

Discussion (Not a Final Verdict)

### What we learned

- **The boundary from `mode_switch_g` flipped:** in non-convex contact pushing, a single perpetually plastic learner gets eroded by contact transients and collapses (`6.70 → 0.00` S1; `6.97 → 0.83` S2), while maturity-frozen specialist cards survive cleanly.
- **A lean three-pillar core did almost all the work:** touch-built geometry (K1/K3), frozen Soft-MOSAIC physics memory (K5), and Boredom+Focus homeostasis (K5) bypassed the 4M-step online RL exploration wall by >300× on state-space Push-T.
- **Held-out seeds saved us from our own hype:** Frustration (K4) and Compiled Skill Macros looked appealing on 8 dev seeds yet failed to clear statistical significance on 30 fresh seeds.

Open Questions (Not Run, Not Approved)

### What would come next

1. **Pruned 3-pillar core in Chipmunk2D:** port the Multi-Slot Bank (without Frustration or Reconsolidation) into `K2_pymunk_port` to test unseen `L/C/U/I` shapes under dry friction and see if live Shifted-CoG recovery climbs from `45%` toward `80%+`.
2. **Memory-starved Reconsolidation test:** re-test Reconsolidation strictly when `maxSlots < N_regimes` (e.g., 2 slots across 4–5 regimes) where spawning a fresh card is no longer free.
3. **Real tabletop perception:** pair the 3-pillar loop with a monocular pose tracker to see where camera jitter and motor backlash break the kinematic contact estimator.

---

## Depth 03 / Formalism — Architecture, Ablations & Lineage

03 / Formalism

## White-box architecture, ablations & lineage

Factorized control specification, update equations, 30-seed held-out statistics, data-rendered figures, cross-disciplinary glossary, and verified literature lineage for `curious_tpush`.

Read Paper (PDF)

↗

White-Box Factorized Control Loop (60 Hz • 0 Neural Networks)

01 // Kinematic Sensing

Zero-Wrench Contact Estimator

Uses pusher and object acceleration residuals from 5D state to infer contact impulses and separate external wind gusts from active pushes (K2 PASS).

02 // Tactile Geometry

19×19 Touch Grid & Affordances

Carves free space and paints solid cells in the object frame; routes Dijkstra circling paths around concavities and promotes STM → LTM push spots (K1/K3 PASS).

03 // Dynamics Memory

Soft-MOSAIC Frozen Bank

Up to 6 Huber-weighted RLS physics cards. Mature cards freeze learning rates against contact noise; sustained Surprise spawns specialist cards (K5 +6.70* / +6.13*).

04 // Rollout & Homeostasis

2-Step Rollout + Focus/Boredom

Scores candidate push spots via 2-step mental rollout, inverts the online pusher model, and modulates push speed via Focus/Boredom (K5 +5.07* / +4.83*).

Soft-MOSAIC Responsibility & Maturity-Frozen Huber-RLS Update

w_k(t) ∝ exp( −‖Δv_t − Θ_k φ_t‖² / 2σ² ), Θ_k ← Θ_k + ρ_k · h(e_k) · K_k · e_kᵀ, ρ_k = 1 − m_k (frozen as maturity m_k → 1)

Here `φ_t` is the contact push feature vector in the object's local frame, `Δv_t` is the observed object velocity change, `Θ_k` is physics card `k`'s linear push-response matrix, `w_k(t)` is its Soft-MOSAIC responsibility weight, `h(e_k)` is a Huber outlier weight dampening grazing spikes, `K_k` is the RLS gain, and `m_k ∈ [0,1]` freezes mature cards while high residual surprise spawns a new slot.

Figure 0 // Factorized Control Block Diagram (Annotated With K1–K5 Verdicts)

**Figure 0 (Block diagram text summary):** Outside the agent sit *Body + 2D World* (unknown shape T/L/C/U/I, hidden weights/ice/gusts or Chipmunk2D PushT-v0, emitting pose and velocity only) and *Adaptive Coach* (5-Chapter Textbook emitting binary 0/1 reward pings with 0 demonstrations). Inside the dashed zero-oracle agent boundary: (1) *Kinematic Estimator* (K2 PASS, 0 wrench sensor) turns pose/vel residuals into estimated impulses and feeds *Touch Map & Affordances* (19×19 grid, Dijkstra circling, self-IoU, STM→LTM spots; K1 & K3 PASS) and *Multi-Slot Physics Bank* (up to 6 Soft-MOSAIC Huber RLS cards with maturity freezing and surprise spawning; K5 KEEP +6.70* S1 / +6.13* S2); (2) *Homeostatic Dials* couple Focus and Boredom (K5 KEEP +5.07* S1 / +4.83* S2) while Frustration/joltEscape is marked K4 KILL & K5 PRUNE; (3) dashed optional box *Skill Macros & Reconsolidation* is marked K5 NEUTRAL / PRUNE CANDIDATES; (4) *Sparse GoalModel* scores 6 pose channels from binary reward pings; (5) all signals converge on *2-Step Mental Rollout & Motor Inverse*, emitting pusher force u back to the world at 60 Hz.

K5 FACTORIAL ABLATION (30 HELD-OUT SEEDS 5001–5552 • 516 RUNS)

SOURCE: K2-thru-K5/benchmark_results.json

| ABLATION ARM | S1 CURRICULUM (±95% CI) | S1 PAIRED (FULL − ARM) | S2 4-REGIME (±95% CI) | S2 ICE | S2 PAIRED (FULL − ARM) |
| --- | --- | --- | --- | --- | --- |
| Full K2-thru-K5 (0-oracle, K4) | 6.70 ± 1.61 | (reference) | 6.97 ± 1.05 | 1.03 ± 0.37 | (reference) |
| w/o Frustration (Demo 09 equiv. · K4 Kill) | 7.10 ± 1.41 | -0.40 ± 1.38 | 7.83 ± 1.01 | 1.23 ± 0.37 | -0.87 ± 1.13 |
| w/o K4 Coast Bound (Old Jolt) | 7.37 ± 1.54 | -0.67 ± 1.03 | 7.33 ± 0.83 | 1.37 ± 0.30 | -0.37 ± 0.94 |
| w/o Procedural Skill Macros (Neutral) | 7.73 ± 1.31 | -1.03 ± 1.86 | 6.27 ± 1.12 | 0.83 ± 0.43 | +0.70 ± 1.45 |
| w/o Reconsolidation (Redundant) | 6.70 ± 1.61 | +0.00 ± 0.00 | 7.00 ± 0.94 | 1.00 ± 0.34 | -0.03 ± 0.58 |
| w/o Boredom + Focus (LOAD-BEARING) | 1.63 ± 0.64 | +5.07 ± 1.69* | 2.13 ± 0.71 | 0.07 ± 0.09 | +4.83 ± 1.26* |
| Single-Slot Fast RLS (NO BANK · LOAD-BEARING) | 0.00 ± 0.00 | +6.70 ± 1.61* | 0.83 ± 0.35 | 0.00 ± 0.00 | +6.13 ± 1.10* |

K2 // NATIVE CHIPMUNK2D PUSHT-V0 (>95% SHAPELY)

| EVAL MODE | >95% RATE | STEPS |
| --- | --- | --- |
| Frozen after 15 train eps | 44.0% (22/50) | 3,791 |
| Frozen after 25 train eps | 80.0% (40/50) | 5,576 |
| Continual Online (15+50 eps) | 88.0% (44/50) | 12,487 |
| Bonus: Shifted CoG (0,45→85) | 45.0% (9/20) | 20 eps |
| PPO / SAC / TD3 (lit. ref [5]) | 0.0% | 4,000,000 |

K3 // ZERO-EDIT UNSEEN SHAPES (12 SEEDS 5001–5210)

| SHAPE | S1 FULL | CELLS | S2 4-REGIME |
| --- | --- | --- | --- |
| T-Block (ref.) | 7.00 ± 2.87 | 61.7 | 6.83 ± 1.54 |
| L-Block (unseen) | 6.42 ± 1.81 | 63.1 | 6.33 ± 1.41 |
| C-Bracket (unseen) | 3.25 ± 1.96 | 76.8 | 5.08 ± 1.64 |
| U-Fork (unseen) | 4.83 ± 2.17 | 79.0 | 4.50 ± 1.71 |
| I-Beam (unseen) | 3.83 ± 1.91 | 75.8 | 4.00 ± 1.25 |

**Fig 1. K5 30-seed ablation.** Paired `Full − Arm ± 95% CI`: Multi-Slot Bank and Boredom+Focus exclude zero; Skills, Reconsolidation, and Frustration cross zero.

Figure 1 (fig_k5_ablation.png): Horizontal paired-difference plot across 30 held-out seeds showing Multi-Slot Bank (+6.70* S1 / +6.13* S2) and Boredom+Focus (+5.07* S1 / +4.83* S2) far above zero while Frustration, K4 Jolt, Reconsolidation, and Procedural Skills cross zero.

**Fig 2. K3 unseen shapes.** All 4 unseen shapes (`L, C, U, I`) built 63–79 cell maps and solved both curriculum and 4-regime shifts cold.

Figure 2 (fig_k3_shapes.png): Bar chart across 12 held-out seeds showing zero-edit transfer from T-Block to L, C, U, and I shapes on both Suite 1 Curriculum and Suite 2 4-Regime Stress.

**Fig 3. K2 native PushT-v0.** 80% frozen (5.6k steps) / 88% online (12.5k steps) vs. 0% standard online RL and 4M-step online diffusion RL.

Figure 3 (fig_k2_pymunk.png): Native Chipmunk2D PushT-v0 strict >95% Shapely overlap comparison: 80% frozen in 5,576 steps and 88% continual online in 12,487 steps with 5D state and 0 wrench sensors.

Plain-Language Cross-Disciplinary Glossary

| TERM | PLAIN MEANING ON THIS PAGE |
| --- | --- |
| Whiff | A pre-registered **pass**—a test cleared the bar written down before running held-out seeds. |
| Kill | A pre-registered **failure** (not "skill"!). When a test triggers its kill rule, we record the failure plainly and stop defending that module. |
| Seed | A fixed RNG integer. Tuning seeds (`101..808`) and held-out evaluation seeds (`5001..5552`) never overlap. |
| Oracle / Leak | Hidden simulator truth the agent shouldn't access—polygon corners, true overlap, wrench sensors, or a wind-active flag. Audited via automated Static Leak Guards. |
| Coaching vs. Examples | **Examples** (imitation learning) copy hundreds of human demos. **Coaching** gives zero examples and arranges easy-to-hard setups with a binary yes/no reward ping. |
| Touch Map & Affordances | A 19×19 local occupancy grid carved/painted purely from bumps, plus memorized contact spots ("affordances") where pushing reliably translates or spins the object. |
| Physics Card (Multi-Slot) | A tiny linear Huber-RLS dynamics model predicting object motion under a push. Mature cards freeze so noisy impacts cannot erode them; Surprise spawns a fresh card on regime shifts. |
| Focus & Boredom | Two coupled homeostatic dials: **Focus** softens pushes into gentle micro-nudges near the target; **Boredom** rises when progress stalls and inhibits Focus so the pusher doesn't freeze. |

Lineage & Novelty Double-Check

### From `mode_switch_g` to Push-T (and what is not new)

This repository descends directly from [*Mode Switch in 2D*](https://github.com/CorelliaLab/mode_switch_g) [1] (following [*Five Fields in 2D*](https://corellialab.github.io/five_fields/) [3]), where archiving past physics models *lost* by 2× to a single fast continuous learner because simple point-mass dynamics relearned in 1.8 s. Moving to non-convex contact pushing flipped that result completely.

**Novelty check:** none of these components are novel in principle. Our [69-source survey](https://corellialab.github.io/curious_tpush/survey/paper/curious_manipulator_survey.pdf) [2] traces curriculum shaping (Bengio [8], Oudeyer [9]), occupancy grids & affordances (Elfes [10], Ugur & Piater [11]), MOSAIC multiple models (Haruno et al. [6]), compliant impedance (Hogan [12]), frustration deadlock breakers (Jauffret [13]), and skill chaining (Konidaris & Barto [14]) back 15–40 years. What this perspective offers is a transparent, leak-guarded empirical audit of which pieces actually carried load here.

Citation Reference (BibTeX)

```bibtex
@misc{simmons2026curioustpush,
  title  = {Curious Manipulation in 2D: Coaching, Touch Mapping, and Frozen Physics Memory},
  author = {Simmons, Von and {Gemini (AI collaborator)}},
  year   = {2026},
  month  = dec,
  url    = {https://corellialab.github.io/curious_tpush/},
  note   = {CorelliaLab Open Perspective // Archive 04 (K1--K5 Verified)}
}
```

Reproduce all 516 runs:

node K2-thru-K5/verify.js

Reproduce K2 Chipmunk2D:

python3 K2_pymunk_port/verify.py

Verified References (With Read-Status Tags)

1. Simmons, V. with Gemini (2026). *Mode Switch in 2D: When should a learning robot stop trusting what it knows, look around, and switch models?* CorelliaLab Open Perspective. [github.com/CorelliaLab/mode_switch_g](https://github.com/CorelliaLab/mode_switch_g) [direct predecessor repo]
2. Simmons, V. with Gemini (2026). *Curious Manipulator Literature & Leak Audit (69 verified sources).* Companion survey. [survey/paper/curious_manipulator_survey.pdf](https://corellialab.github.io/curious_tpush/survey/paper/curious_manipulator_survey.pdf) [companion survey]
3. Simmons, V. with Claude (2026). *Five Fields in 2D: How do robots keep learning after they ship?* CorelliaLab Open Perspective. [corellialab.github.io/five_fields](https://corellialab.github.io/five_fields/) [earlier lineage & template origin]
4. Chi, C., Feng, S., Du, Y., Xu, Z., Cousineau, E., Burchfiel, B., & Song, S. (2023). Diffusion Policy: Visuomotor Policy Learning via Action Diffusion. *RSS 2023 / IJRR 2024*. [arXiv:2303.04137](https://arxiv.org/abs/2303.04137) [read via survey audit]
5. Ma, et al. (2026). Online Diffusion Reinforcement Learning / ESM on Push-T & unseen shapes (0% for PPO/SAC/TD3 and 100% for ESM at 4M steps). [cited & audited in companion survey]
6. Haruno, M., Wolpert, D. M., & Kawato, M. (2001). MOSAIC model for sensorimotor learning and control. *Neural Computation*, 13(10), 2201–2220. [doi:10.1162/089976601750541778](https://doi.org/10.1162/089976601750541778) [read via survey audit]
7. Lee, S., Wang, Y., Etukuru, H., Kim, H. J., Shafiullah, N. M. M., & Pinto, L. (2024). Behavior Generation with Latent Actions (VQ-BeT). *ICML 2024*. [arXiv:2403.03181](https://arxiv.org/abs/2403.03181) [read via survey audit]
8. Bengio, Y., Louradour, J., Collobert, R., & Weston, J. (2009). Curriculum learning. *ICML 2009*, 41–48. [doi:10.1145/1553374.1553380](https://doi.org/10.1145/1553374.1553380) [read via survey audit]
9. Oudeyer, P.-Y., Kaplan, F., & Hafner, V. V. (2007). Intrinsic motivation systems for autonomous mental development. *IEEE Trans. Evolutionary Computation*, 11(2), 265–286. [doi:10.1109/TEVC.2006.890271](https://doi.org/10.1109/TEVC.2006.890271) [read via survey audit]
10. Elfes, A. (1989). Using occupancy grids for mobile robot perception and navigation. *IEEE Computer*, 22(6), 46–57. [doi:10.1109/2.30720](https://doi.org/10.1109/2.30720) [read via survey audit]
11. Ugur, E., & Piater, J. (2015). Bottom-up learning of object categories, action effects and logical rules. *ICRA 2015*. [doi:10.1109/ICRA.2015.7139553](https://doi.org/10.1109/ICRA.2015.7139553) [read via survey audit]
12. Hogan, N. (1985). Impedance control: An approach to manipulation. *ASME J. Dynamic Systems, Measurement, and Control*, 107(1), 1–24. [doi:10.1115/1.3140702](https://doi.org/10.1115/1.3140702) [read via survey audit]
13. Jauffret, A., Cuperlier, N., Tarroux, P., & Gaussier, P. (2013). From self-assessment to frustration, a small step toward autonomy in robotic navigation. *Frontiers in Neurorobotics*, 7, 16. [doi:10.3389/fnbot.2013.00016](https://doi.org/10.3389/fnbot.2013.00016) [read via survey audit]
14. Konidaris, G., & Barto, A. G. (2009). Skill discovery in continuous reinforcement learning domains using skill chaining. *NeurIPS 2009*. [read via survey audit]
15. Cadène, R., et al. (2024). LeRobot: State-of-the-art Machine Learning for Real-World Robotics in PyTorch (`gym-pusht`). [github.com/huggingface/lerobot](https://github.com/huggingface/lerobot) [read via repo & survey]
16. Simmons, V. with Claude (2026). *Slugbot: Body Maps Built from Contact Steer a Robot Swarm Through a Slime-Mold Life Cycle*. [corellialab.github.io/slugbot_recursive](https://corellialab.github.io/slugbot_recursive/) [earlier Open Perspective lineage]

---

V. SIMMONS & GEMINI // ARCHIVE 04 • DECEMBER 7, 2026 CURIOUS MANIPULATION IN 2D • 0 DEMOS • 0 NEURAL NETS    Von Simmons (independent researcher; [open an issue](https://github.com/CorelliaLab/curious_tpush/issues)) led direction & judgments; Gemini (Google DeepMind, AI collaborator) built simulations, harnesses, survey, paper & site.   [MIT (Code)](https://github.com/CorelliaLab/curious_tpush/blob/main/LICENSE) • [CC BY 4.0 (Docs)](https://github.com/CorelliaLab/curious_tpush/blob/main/LICENSE-DOCS.md) • [PERSPECTIVE.md](https://github.com/CorelliaLab/curious_tpush/blob/main/PERSPECTIVE.md) • [Template v3](https://github.com/CorelliaLab/curious_tpush/blob/main/OPEN_PERSPECTIVE_TEMPLATE.md) • [Archived v2 Skin](https://corellialab.github.io/curious_tpush/archive/v2_perspective/)

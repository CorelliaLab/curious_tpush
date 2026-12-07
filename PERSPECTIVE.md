<!-- Generated from index.html by tools/page_to_md.py. Do not edit by hand: edit index.html and re-run. -->

> **For agents and anyone reading without a browser.** This is the full text of the interactive Open Perspective at https://corellialab.github.io/curious_tpush/ (source: https://github.com/CorelliaLab/curious_tpush). The live simulations run on the page; each is linked below with its source files. Every benchmark number comes directly from `K2-thru-K5/verify.js` (`K2-thru-K5/benchmark_results.json`), `K2_pymunk_port/verify.py`, and `K1_leak_excision/verify.js`.

# Curious Manipulation in 2D

**Can a small transparent controller learn to push unknown objects by coaching and touch alone—and keep working when the dynamics suddenly change?**

*An Open Perspective with live 2D simulations*

Von Simmons with Gemini · December 6, 2026 · follows [*Mode Switch in 2D*](https://github.com/CorelliaLab/mode_switch_g)[1] and the 69-source audit [*Curious Manipulator Survey*](https://corellialab.github.io/curious_tpush/survey/paper/curious_manipulator_survey.pdf)[2] · [code](https://github.com/CorelliaLab/curious_tpush) · [questions: open an issue](https://github.com/CorelliaLab/curious_tpush/issues)

**Status:** 5 of 5 kill tests evaluated (516 held-out runs) · K1, K2 & K3 passed · K4 killed · K5 isolated 2 load-bearing pillars & 3 prune candidates

[Paper (PDF)](https://corellialab.github.io/curious_tpush/paper/curious_manipulator_paper.pdf) | [Video](https://corellialab.github.io/curious_tpush/#video) | [Live Lab (K2–K5)](https://corellialab.github.io/curious_tpush/K2-thru-K5/) | [Kill Tests](https://corellialab.github.io/curious_tpush/#tests) | [Lineage](https://corellialab.github.io/curious_tpush/#lineage) | [Survey](https://corellialab.github.io/curious_tpush/survey/paper/curious_manipulator_survey.pdf) | [Code & Docs](https://github.com/CorelliaLab/curious_tpush)

Also: [K2 Chipmunk2D Viewer](https://corellialab.github.io/curious_tpush/K2_pymunk_port/) · [K1 Leak Excision](https://corellialab.github.io/curious_tpush/K1_leak_excision/) · [Demos 01–10](https://corellialab.github.io/curious_tpush/#labs) · [Agent text (PERSPECTIVE.md)](https://github.com/CorelliaLab/curious_tpush/blob/main/PERSPECTIVE.md)

**One real blank-slate run of `K2-thru-K5/sim.js` (held-out seed 5001), plus an unseen L-block transfer.** Every decision is made without shape vertices, ground-truth overlap, contact wrench sensors, or wind flags (0 static leak violations): the pusher starts blind, paints a local touch map from kinematic bumps (teal dots) and push spots (amber/green), discovers which pad triggers sparse rewards via a 5-chapter coach, spawns a second physics card when hidden weights shift, and transfers untouched to an unseen L-block.

**Epistemic note — what we intended to do (evaluate it for yourself)**

This project crosses robotics, control theory, reinforcement learning, and cognitive modeling, and was built iteratively with an AI collaborator. Because no single person can easily guarantee every subtle interaction inside a multi-field codebase, **we frame everything on this page as what we intended to build and test—not as settled or definitive claims.** Below we show the exact mechanisms we aimed for, the six hidden shortcuts we caught in our own early prototype, the five falsifiable kill tests we ran to stress-test the clean version, and every pass *and* failure our scripts reported. Every live simulation, leak guard, frozen runner, and raw JSON output is open so you (or your own coding agent) can poke it, break it, and judge for yourself.

**IN SHORT.** In our previous project ([*Mode Switch in 2D*](https://github.com/CorelliaLab/mode_switch_g)[1]), saving past physics models on a shelf lost to a single fast continuous learner because relearning simple 2D motion from scratch took only ~2 seconds. Here we moved to the harder setting that result pointed toward: pushing awkward, concave shapes (like the **Push-T** benchmark) into precise target poses with **zero human examples**, **zero neural networks**, and **zero prior knowledge of the object's shape or weight**. We set out to build a small, transparent controller (a white-box factorized loop) that learns by **coaching** (graduated drills with sparse yes/no rewards) rather than by copying demonstrations, maps unknown objects purely by touch (occupancy grid & affordances), stores separate frozen physics "cards" (Soft-MOSAIC RLS) for sudden regime shifts, slows down gently near the target (Focus/Boredom), and compiles recurring pushes into reusable multi-step skills. After catching six hidden helpers in our first prototype, we stripped them out, enforced automated leak guards, and ran five pre-registered kill tests across **516 held-out simulation runs** plus a port to the standard C physics engine (`Chipmunk2D` / `pymunk`). **What came out:** the touch map, zero-wrench Chipmunk2D port (**80% frozen / 88% online** at strict >95% overlap in 5.6k–12.5k steps), and zero-edit transfer to four unseen shapes (`L, C, U, I`) all passed. Meanwhile, our 30-seed ablation **killed** our Ice escape fix (K4) and revealed that only **two** internal modules carried massive statistical weight (**Multi-Slot Physics Memory** and **Boredom+Focus**), whereas **compiled skill macros**, **reconsolidation**, and **frustration** did not earn statistically significant lift. Every section below stands on its own; use the ☰ menu (top right) to jump, and the ▶ entries to go straight to a live simulation.

**Key takeaways**

- **Multi-slot physics memory flipped from losing in `mode_switch_g` to a massive win here.** Replacing the frozen Multi-Slot Physics Bank with a single fast continuous learner collapsed performance from `6.70 → 0.00` goals in Curriculum and `6.97 → 0.83` under 4-regime shifts ([K5](https://corellialab.github.io/curious_tpush/#k4k5): `+6.70 ± 1.61*` / `+6.13 ± 1.10*`).
- **Touch mapping worked with zero shape oracles—and transferred untouched to 4 unseen shapes.** Stripping out ground-truth overlap (K1) left our touch-grid agent beating our leaked prototype (`7.06` vs. `6.13`), while swapping in unseen `L, C, U, I` blocks with zero code edits solved all four from blank slate ([K1 & K3](https://corellialab.github.io/curious_tpush/#k1k3)).
- **Without a wrench sensor or demonstrations, the core loop cleared standard Chipmunk2D `PushT-v0` in ~5.6k steps.** Using only 5D state on native `libchipmunk.so.7` + `Shapely`, the agent reached **80.0% frozen** (`5,576` steps) and **88.0% online** (`12,487` steps) at strict `>95%` overlap ([K2](https://corellialab.github.io/curious_tpush/#k2))—versus 0% for standard online RL and 4,000,000 steps for online diffusion RL[5].
- **Boredom + Focus precision control was the second load-bearing pillar.** Removing overshoot-triggered slowing (Focus) and stall-triggered release (Boredom) collapsed solves from `6.70 → 1.63` and `6.97 → 2.13` ([K5](https://corellialab.github.io/curious_tpush/#k4k5): `+5.07 ± 1.69*` / `+4.83 ± 1.26*`).
- **Honest kills and prune candidates: Frustration (K4), Reconsolidation, and Compiled Skill Macros did not earn statistically significant lift on 30 fresh seeds.** Our K4 Ice escape fix was **killed** (`1.03` vs. Demo 09's `1.23` on Ice); Demo 10's earlier 8-seed jump turned out to be small-sample variance. Compiled skill macros were statistically neutral (`-1.03 ± 1.86` S1, `+0.70 ± 1.45` S2) and Reconsolidation was redundant whenever bank slots exceeded active regimes ([K4 & K5](https://corellialab.github.io/curious_tpush/#k4k5)).

*Full plain-language discussion in [What we learned](https://corellialab.github.io/curious_tpush/#learned), near the end of the page.*

## Video overview

A calm, narrated ~3-minute walkthrough rendered directly from real held-out simulation trajectories (`K2-thru-K5/sim.js` and native `Chipmunk2D 7.0.3`): blank-slate coaching & live touch mapping, zero-edit unseen `L` and `U` shapes, the side-by-side Multi-Slot vs. Single-Slot RLS flip from `mode_switch_g`, strict `>95%` overlap on standard `PushT-v0` without a wrench sensor, and our honest K1–K5 audit.

**Narrated walkthrough rendered directly from real simulation runs (0 mockups, synced English captions included).** Regenerable via `node tools/capture_video_tracks.js && python3 tools/generate_narration.py && python3 tools/render_video.py`. Direct files: [`curious_manipulator.mp4`](https://corellialab.github.io/curious_tpush/site/media/curious_manipulator.mp4) · [`captions (.vtt)`](https://corellialab.github.io/curious_tpush/site/media/curious_manipulator.vtt).

## Signature behaviors in motion

Four short, looping clips captured directly from real zero-oracle runs—highlighting how the controller handles large sweeping maneuvers, delicate fine-motor finishing, unknown concave shapes, and abrupt changes in dynamics:

**Sweeping concave circling**Disengages cleanly, follows its own touch-grid Dijkstra arc (amber) all the way around a lobe, and drives the T-block onto the pad.

**Nimble sub-pixel finishing (Chipmunk2D)**Alternates tiny, damped nudges using its online-learned pusher PD inverse until Shapely overlap crosses strict `>95%`.

**Sculpting an unseen U-fork by touch**Starts at `0` cells with zero edits, carves free space, paints 73 solid cells, and promotes green LTM push spots live.

**Sudden dynamics shift + gust recovery**An unannounced weight shift and wind gust spike Surprise, spawn specialist Card #2, and recover smoothly into a solve.

## The design at a glance

This diagram shows the full system we set out to build, drawn like a control-engineering schematic so readers from different fields can see what talks to what. Each box is one clear role; each arrow is a signal. Small tags on each block show how it fared in the K1–K5 kill tests (blue = passed / load-bearing; red = killed or neutral prune candidate).

**Figure 0. Factorized architecture we set out to test.** Unlike end-to-end neural policies that ask one network to rediscover geometry and Newtonian mechanics from scratch, this loop separates *what shape am I touching?*, *how does it slide today?*, *where should I nudge softly?*, and *which pad gives reward?* Dashed outlines mark modules that did not earn statistically significant lift in K5.

## Words used on this page

Because this project pulls ideas from control theory, robotics, reinforcement learning, and cognitive modeling, we translate every key term into plain words up front:

| Word | Plain meaning on this page |
| --- | --- |
| **Whiff** | A pre-registered **pass**—a test crossed the bar we wrote down before running held-out seeds. |
| **Kill** | A pre-registered **failure** (not "skill"!). When a test triggers its kill rule, we record the failure plainly and stop defending that module. |
| **Seed** | A fixed number driving the random generator. Tuning seeds (`101..808`) and held-out evaluation seeds (`5001..5552`) never overlap. |
| **Oracle / Leak** | Hidden simulator truth the agent is not supposed to know—such as exact polygon corners, true overlap percentage, contact force sensors, or a "wind is blowing" boolean. Automated **Static Leak Guards** scan the agent code and abort if any forbidden token appears. |
| **Coaching vs. Examples** | **Examples** (imitation learning / behavior cloning) mean recording hundreds of human demonstrations for the agent to copy. **Coaching** (curriculum shaping) means giving zero examples and instead arranging easier-to-harder practice setups with a simple yes/no reward ping. |
| **Touch map & affordances** | A small 19×19 grid painted wherever the pusher bumps the object (and carved empty wherever it moves freely), plus memorized contact spots ("affordances") where pushing reliably moves or rotates the object. |
| **Physics card (Multi-Slot Bank)** | A tiny linear dynamics model (Soft-MOSAIC + Huber RLS) predicting how the object slides and spins when pushed. Once a card matures, its learning rate freezes so noisy bumps cannot wreck it; if physics suddenly changes, the bank spawns a fresh card. |
| **Focus & Boredom** | Two simple coupled dials: **Focus** softens pushes into gentle micro-nudges near the target so the block doesn't overshoot; **Boredom** rises when progress stalls and turns Focus back down so the pusher doesn't freeze in place. |
| **Procedural skill macro** | A memorized multi-step push sequence stored in relative polar-log coordinates and checked by quick mental simulation before firing. (Tested in K5: statistically neutral on 30 fresh seeds.) |
| **PushT-v0 / Chipmunk2D** | The standard robotics pushing benchmark (`gym-pusht`, built on the C physics engine `Chipmunk2D` / `pymunk`), requiring strict `>95%` polygon area overlap under dry friction with no force sensor. |

## The short answer

**Verdict: Three pillars held up cleanly (K1, K2, K3 & K5); one flagship addition failed (K4); two to three extras look pruneable (K5).** Rather than proving every piece of our 10-demo prototype necessary, the five kill tests stripped the system down to a remarkably lean, verifiable core—and flipped our earlier negative result from `mode_switch_g`.

| Kill Test | Question we tested | Held-out result | Verdict |
| --- | --- | --- | --- |
| **Static Leak Guard** | Zero shape, overlap, gust, contact, or wrench oracles in agent code? | `0` violations across 21 forbidden JS tokens and 7 Python tokens. | Pass |
| [**K1 · Leak Excision**](https://corellialab.github.io/curious_tpush/#k1k3) | Does pushing survive when ground-truth overlap (L1) and gust flags (L2) are deleted? | Touch-grid `K1b` beat leaked Demo 10 on 16 fresh seeds (`7.06` vs. `6.13` full goals); blind pose proxy `K1a` collapsed to `0.00`. | Pass |
| [**K2 · 0-Wrench Chipmunk2D**](https://corellialab.github.io/curious_tpush/#k2) | Without a force/torque sensor, can it pass strict `>95%` overlap on standard `PushT-v0` in `≤200k` steps? | **80.0% frozen** (`5,576` steps) / **88.0% online** (`12,487` steps) on 50 held-out episodes; 0-wrench JS held `6.97–7.83` on 4-regime stress. | Pass |
| [**K3 · Unseen Shapes**](https://corellialab.github.io/curious_tpush/#k1k3) | Does zero-edit touch mapping transfer off the T-block to unseen `L, C, U, I` shapes? | **4/4 unseen shapes** mapped `63–79` cells, reached Ch.`3.75–4.25`, and solved `4.00–6.33` multi-regime goals (12 fresh seeds). | Pass |
| [**K4 · Ice Escape Fix**](https://corellialab.github.io/curious_tpush/#k4k5) | Does coasting-bounded `joltEscape` beat Demo 09 on Suite 1, Suite 2, *and* Ice? | Trailed Demo 09 on all three across 30 fresh seeds (S1 `6.70` vs. `7.10`; S2 `6.97` vs. `7.83`; Ice `1.03` vs. `1.23`). | Kill |
| [**K5 · 30-Seed Ablation**](https://corellialab.github.io/curious_tpush/#k4k5) | Which modules actually earn statistically significant lift across 516 held-out runs? | **Keep:** Multi-Slot Bank (`+6.70*`/`+6.13*`), Boredom+Focus (`+5.07*`/`+4.83*`). **Prune / Neutral:** Frustration, Reconsolidation, Skill Macros. | Audited |

## How we got here from `mode_switch_g`

This repository did not start out trying to build a Push-T solver. It started directly from a failure in [`CorelliaLab/mode_switch_g`](https://github.com/CorelliaLab/mode_switch_g)[1] (which itself followed up on [*Five Fields in 2D*](https://corellialab.github.io/five_fields/)[3]).

In `mode_switch_g`, we tested a five-step confusion-driven loop—coast with low plasticity, watch for surprise, probe actively, archive old models, and recall them—in two simple 2D worlds (four-corner foraging and circle tracking with flipped motors). That project hit its pre-registered stop rule cleanly: active probing beat passive memory twice, and low-plasticity coasting prevented 8× as many rock crashes, **yet the full archive loop lost by nearly 2× to a single fast continuous learner**. Why? Because in a simple 2D point-mass world, a single continuous learner could re-identify flipped motors from scratch in 1.8 seconds—faster than a discrete alarm could confirm the change wasn't a brief wind gust.

The closing boundary map of `mode_switch_g` left three concrete hypotheses for where multi-slot memory might actually pay off:

1. **Drop hard on/off alarms** in favor of continuous, soft surprise blending across physics cards (Soft-MOSAIC[6]).
2. **Move to a harder, non-convex contact task** where relearning from scratch is genuinely slow and where erratic contact impacts corrupt a perpetually plastic single learner.
3. **Add active physical exploration and graduated coaching** so the agent has to discover both an unknown object's shape and its hidden physics on the fly.

That exact roadmap led to our 10-demo exploratory arc (`demos/01` through `demos/10`)—starting from Soft-MOSAIC pushing (Demo 01), adding boredom/reconsolidation (Demos 02–03), testing a 4-joint crawler (Demo 04), moving to concave Push-T dynamics (Demo 05), removing hardcoded push patches in favor of a touch grid (Demo 06), adding Focus micro-pushing (Demo 07), procedural skills (Demo 08), a 5-chapter coaching textbook (Demo 09), and a frustration cycle-breaker (Demo 10). We then froze Demo 10 completely untouched, ran a 69-source literature and leak audit ([`survey/`](https://corellialab.github.io/curious_tpush/survey/paper/curious_manipulator_survey.pdf)[2]), uncovered six hidden leaks (L1–L6), and built the clean `K1`–`K5` verification suite reported here.

## What we set out to do — coaching, skills, and mastery (and a novelty check)

Modern robotic manipulation has largely split into two heavy extremes: **imitation learning from human examples** (e.g., Diffusion Policy[4], VQ-BeT[7], which need 200+ expert trajectories and fixed physics) and **deep reinforcement learning from scratch** (which needs zero examples, yet in recent Push-T benchmarks standard RL algorithms—PPO, SAC, TD3—scored **0%** even after 4,000,000 steps, and specialized diffusion RL needed 4,000,000 steps[5]).

We set out to explore a quieter third path—aiming for three intuitive behaviors in one transparent, CPU-speed controller:

- **1. Learning by coaching instead of from examples:** Rather than recording demonstrations, an automated coach (our *5-Chapter Adaptive Textbook*) starts with easy 1-tap alignments, progresses to sliding, spinning, and weak-spot drills, and finally injects sudden hidden physics switches. The agent receives only a sparse binary reward ping (`0` or `1`) when the block sits on the right landmark pad—and has to figure out which pad matters, even if you click *Swap Pad* live.
- **2. Building increasing mastery on the job:** From a completely blank slate (zero shape cells, zero push spots, uncalibrated physics), the agent first wobbles to learn how its own pusher responds, then bumps around the unknown object to paint a local silhouette, promotes reliable contact spots from short-term into long-term memory, locks calibrated physics cards so later bumps can't erode them, and uses Focus/Boredom to tighten final alignment precision.
- **3. Attempting to gain reusable multi-step skills on the fly:** We also built an *Elastic Procedural Skill Bank* that segments successful push sequences into relative polar-log macros and checks each macro through a live mental rollout before firing.

**Novelty & honesty double-check**

**Are coaching, on-the-fly skill acquisition, and online mastery new ideas? No—not in principle.** Our 69-source survey[2] traces every single piece back 15–40 years: curriculum shaping (Bengio et al.[8], Florensa et al., Oudeyer's intrinsic-motivation playgrounds[9]), occupancy grids & tactile affordances (Elfes[10], Ugur & Piater[11]), MOSAIC multiple models (Haruno et al.[6]), compliant admittance (Hogan[12]), frustration deadlock breakers (Jauffret et al.[13]), and skill compilation (Konidaris & Barto[14], ACT-R, Soar).  
  
 **And critically, check what K5 actually reported about "gaining skills on the fly":** when we ablated the *Procedural Skill Bank* on 30 held-out seeds, compiled multi-step macros were **statistically neutral** (`-1.03 ± 1.86` on Curriculum, `+0.70 ± 1.45` on 4-Regime Stress). The real blank-slate mastery you see in the simulations came overwhelmingly from **touch-built geometry + affordances** (K1/K3), **maturity-frozen Multi-Slot Physics Memory** (K5), and **Boredom+Focus homeostasis** (K5)—not from compiled macros or Frustration.

## How we tested it (and what a 2D sim cannot show)

- **Leak excision enforced in code:** Our audit of Demo 10 caught six leaks (L1: ground-truth `computeTIoU`; L2: privileged `world.gustActive`; L3: known spring constants; L4: pre-structured goal channels; L5: textbook peeking at internal variables; L6: reusing 8 dev seeds). In `K2-thru-K5/sim.js` and `K2_pymunk_port/agent.py`, we stripped shape, overlap, gust, contact, and wrench oracles and wired an automated **Static Leak Guard** into both runners (`0` violations). Note that L4 (6 pre-structured pose channels in `GoalModel`) remains an explicit simplifying assumption—we do not claim arbitrary reward discovery from raw pixels.
- **Frozen hyperparameters & held-out seeds:** All tuning stayed on legacy seeds `101..808` (plus quick 4-seed dev checks for K4). Every K3, K4, and K5 result reported below comes from fresh held-out seeds `5001..5552` (`5001 + 19*i`), totaling **516 headless runs** written verbatim by `node K2-thru-K5/verify.js` into [`K2-thru-K5/benchmark_results.json`](https://corellialab.github.io/curious_tpush/K2-thru-K5/benchmark_results.json). All ranges are 95% *t*-confidence intervals over seeds; paired differences count only when the 95% CI excludes zero.
- **What 2D simulation cannot prove:** Both environments hand the agent clean 2D rigid-body coordinates (5D state in Chipmunk2D), not raw camera pixels, 3D out-of-plane tipping, or real motor backlash. Comparing against vision-only policies on perception would be unfair; the apples-to-apples comparison is state-space planar pushing.

## The five kill tests (with live simulations)

### K1 & K3 · Coaching, Touch Mapping, and Zero-Edit Unseen Shapes

**In one paragraph**

**Question:** If we delete ground-truth shape overlap (K1) and drop four completely unseen shapes (`L, C, U, I`) into the arena with zero agent code changes (K3), can the agent still map the shape by touch, discover the reward pad through coaching, and solve both the curriculum and 4-regime physics switches? **Answer: Pass (both K1 and K3).** Replacing true overlap with a blind pose proxy (`K1a`) collapsed solves to `0.00`, whereas evaluating overlap strictly on the agent's own touch-painted grid (`K1b`) beat leaked Demo 10 on 16 fresh seeds (`7.06` vs. `6.13`). With zero code edits, all **4/4 unseen shapes** built 63–79 cell silhouettes and solved both Suite 1 and Suite 2 (including Ice).

**Why this test:** A white-box controller can easily look smart because its author secretly baked in the T-block's geometry. Excising every shape and IoU call (K1) and swapping in unfamiliar concave and symmetric blocks (K3) tests whether the touch map and affordance loop actually do general geometric work.

> **Live simulation** (runs in the browser, not in this file): [open it](https://corellialab.github.io/curious_tpush/#sim-coaching). Source: [`K2-thru-K5/sim.js`](https://github.com/CorelliaLab/curious_tpush/blob/main/K2-thru-K5/sim.js), [`site/sims/perspective_sims.js`](https://github.com/CorelliaLab/curious_tpush/blob/main/site/sims/perspective_sims.js).

**Sim 1. Blank-slate coaching & unseen shapes (K1 & K3).** Left: live arena running the exact zero-oracle `K2-thru-K5/sim.js` engine. Right: the agent's private local touch map (teal cells), Dijkstra circling path (amber line), and push spots (amber STM, green LTM) overlaid on a faint dashed ground-truth reference hidden from the agent.

**Things to try in Sim 1**

1. **Switch Object Shape to `L-Block` or `U-Fork` and watch the right panel:** Starting from 0 cells, the pusher pokes the edges, paints the unseen silhouette in teal, and automatically promotes reliable push spots to green LTM circles—with zero code changes.
2. **Click "Swap Reward Pad" once it reaches Ch.2 or Ch.3:** The active reward silently flips from green to blue. Watch `goalConf` drop as expected rewards stop firing, prompting the agent to explore and re-lock onto the new pad.
3. **Switch Coaching to `Ch.5 · Physics Switches`:** Watch the card counter climb as hidden mass shifts force the agent to spawn new specialist physics cards.

**Figure 1. K3 zero-edit unseen shape transfer (12 held-out seeds 5001–5210, ±95% CI).** Every unseen shape solved both the 400 s Sparse Curriculum (Suite 1) and the 360 s 4-Regime Stress suite (Suite 2, including Ice) cold from blank slate. Concave (`C, U`) and 180°-symmetric (`I`) shapes took slightly longer per full solve than `T`/`L`, yet still mapped denser silhouettes (76–79 cells) and averaged 21.8–22.8 curriculum solves per run.

**▸ Show K1 & K3 pre-registered rules and full held-out tables**

**K1 held-out results (16 fresh seeds 1001–1256, zero retuning, `node K1_leak_excision/verify.js`):**

| Arm | S1 Full Goals (mean ± SD) | S1 Ch.5 Goals | S2 Total (4-Regime) | S2 Ice |
| --- | --- | --- | --- | --- |
| Demo 09 (baseline, Frust OFF) | 7.50 ± 2.56 | 0.31 | 6.88 ± 3.05 | 0.81 |
| Demo 10 (leaked snapshot) | 6.13 ± 3.28 | 0.25 | 6.31 ± 2.52 | 0.81 |
| `K1a` (0-leak, blind pose proxy) | **0.00 ± 0.00** | 0.00 | **0.06 ± 0.25** | 0.00 |
| **`K1b` (0-leak, touch-grid self-IoU)** | **7.06 ± 3.04** | **0.44** | 5.94 ± 3.34 | 0.81 |

**K3 held-out results (12 fresh seeds 5001–5210, zero agent edits, `K2-thru-K5/benchmark_results.json`):**

| Shape | S1 Total | S1 Full (±95% CI) | Max Ch. | Cells | Skills | S2 Total (±95% CI) | S2 Ice |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **T-Block** (ref.) | 25.83 | 7.00 ± 2.87 | 4.17 | 61.7 | 14.1 | 6.83 ± 1.54 | 1.00 |
| **L-Block** (unseen) | 26.42 | 6.42 ± 1.81 | 4.25 | 63.1 | 13.3 | 6.33 ± 1.41 | 0.92 |
| **C-Bracket** (unseen) | 21.83 | 3.25 ± 1.96 | 3.75 | 76.8 | 11.3 | 5.08 ± 1.64 | 0.92 |
| **U-Fork** (unseen) | 22.67 | 4.83 ± 2.17 | 3.75 | 79.0 | 12.2 | 4.50 ± 1.71 | 0.83 |
| **I-Beam** (unseen) | 22.83 | 3.83 ± 1.91 | 3.75 | 75.8 | 12.5 | 4.00 ± 1.25 | 1.00 |

**Verdict — K1 & K3 Pass**

Touch-built local geometry is genuinely load-bearing (`K1b 7.06` vs. blind pose `K1a 0.00`) and transfers untouched to 4/4 unseen shapes (`L, C, U, I`) from blank slate. *Not novel in concept:* local occupancy grids and tactile affordances are classic robotics tools; the result here is verifying they carry the full control loop without hidden shape oracles.

### K2 · Dropping the Wrench Sensor on Standard Chipmunk2D (`PushT-v0`)

**In one paragraph**

**Question:** Our custom JS simulator uses smooth viscous physics and originally gave exact contact wrenches. If we remove the wrench sensor entirely and port the factorized loop to the standard dry-friction C physics engine (`Chipmunk2D 7.0.3` / `pymunk` + `Shapely`) at the strict `>95%` overlap bar, can it clear `≥50%` success within `≤200,000` steps? **Answer: Pass.** With 0 leak violations and 5D state only, the completely **frozen** policy after 25 online episodes (`5,576` steps) scored **80.0%** (40/50) strict `>95%` overlap; continual online evaluation reached **88.0%** (44/50 in `12,487` total steps). Inside our JS engine, excising the wrench/contact sensor also kept Suite 2 at `6.97–7.83`.

**Why this test:** A controller that works only in its author's custom simulator is suspect. Porting to bit-faithful `gym-pusht` (`libchipmunk.so.7`, quasi-static dry friction, unmodeled critically damped pusher PD lag, and `>95%` Shapely overlap) exposed three real engineering bugs—pusher PD overshoot, RLS covariance windup past 10k steps, and grazing-contact poisoning of the limit surface—all of which had to be solved cleanly without oracles.

> **Live simulation** (runs in the browser, not in this file): [open it](https://corellialab.github.io/curious_tpush/#sim-pymunk). Source: [`K2_pymunk_port/agent.py`](https://github.com/CorelliaLab/curious_tpush/blob/main/K2_pymunk_port/agent.py), [`K2_pymunk_port/pusht_chipmunk_env.py`](https://github.com/CorelliaLab/curious_tpush/blob/main/K2_pymunk_port/pusht_chipmunk_env.py), [`site/sims/perspective_sims.js`](https://github.com/CorelliaLab/curious_tpush/blob/main/site/sims/perspective_sims.js).

**Sim 2. Real native Chipmunk2D 7.0.3 `PushT-v0` recordings (K2).** Left: exact `512×512 px` dry-friction Push-T episodes from `K2_pymunk_port/replays.json` targeting strict `>95%` Shapely overlap. Right: the agent's private local touch silhouette and 48 learned push affordances built purely from 5D state kinematics.

**Things to try in Sim 2**

1. **Pick Track → `Blank-Slate Learning Arc (Train Ep 1→15)`:** Compare Episode 1 (messy early bumps building the touch map) with Episode 10 (first clean `>95%` solve after just ~2,700 total steps).
2. **Switch to `Held-Out Stationary PushT-v0`:** Watch the micro-nudging finish as coverage climbs from `90% → 95%+` using the online-learned pusher PD inverse.
3. **Switch to `Live Shifted CoG (0,45)→(0,85)`:** Watch what happens when the block's hidden center of mass shifts mid-stream with no reset (45% strict `>95%` recovery via surprise-gated RLS thaw—an honest boundary showing why porting the full Multi-Slot Bank into Chipmunk2D is a clear next step).

**Figure 2. K2 standing on native Chipmunk2D `PushT-v0` (strict `>95%` Shapely overlap).** Left: our 5D-state Curious Manipulator (0 demos, 0 neural nets, 0 wrench sensor). Right: published Push-T context—standard online RL (PPO/SAC/TD3, `0%` at 4M steps[5]), online Diffusion RL (ESM, `100%` at 4M steps[5]), and offline Diffusion Policy (`~71–75%` strict 95% on LeRobot from 206 human demos[4][15]).

**▸ Show K2 exact frozen/online audit & honest state-vs-RGB caveat**

| Check (`K2_pymunk_port/verify.py`) | Strict `>95%` Success | Avg Max Cov | Steps |
| --- | --- | --- | --- |
| Static Leak Guard on `agent.py` | 0 violations | — | — |
| Frozen-weights eval after 15 train eps (50 held-out seeds 5000–5049) | 44.0% (22/50) | 0.6863 | 3,791 train |
| **Frozen-weights eval after 25 train eps (50 held-out seeds 5000–5049)** | **80.0% (40/50)** | **0.8951** | **5,576 train** |
| **Continual-online eval (15 train + 50 held-out eval eps)** | **88.0% (44/50)** | **0.9521** | **12,487 total** |
| Bonus: Live Shifted-CoG `(0,45)→(0,85)` (20 eps, seeds 7000–7019) | 45.0% (9/20) | 0.8007 | 20 eps |

***Honest caveat:** Our K2 agent receives clean 5D rigid-body state `[agent_x, agent_y, block_x, block_y, block_angle]` plus target pose, not raw RGB camera pixels. It cannot be compared directly to vision-only Diffusion Policy or DINO-WM on perception; the fair comparison is state-space `PushT-v0`.*

**Verdict — K2 Pass**

Cleared the pre-registered K2 bar (`≥50%` in `≤200k` steps) by wide margins: **80.0% completely frozen** in `5,576` steps (35× under budget) and **88.0% continual online** in `12,487` steps—roughly 320×–700× fewer environment steps than online Diffusion RL on state-space Push-T.

### K4 & K5 · Multi-Slot Memory vs. Single-Slot RLS, the Ice Kill, and 30-Seed Ablation

**In one paragraph**

**Question:** (K4) Can coasting-bounded `joltEscape` fix Demo 10's Ice regression so one setting beats Demo 09 across Suite 1, Suite 2, and Ice? And (K5) across 30 fresh held-out seeds (516 total runs), which modules in our architecture actually earn statistically significant lift? **Answer: K4 Kill · K5 Audited (2 massive pillars, 3 prune candidates).** On 30 fresh seeds, Demo 10's Frustration layer failed to beat Demo 09 (even with coasting bounds: S1 `6.70` vs. `7.10`, S2 `6.97` vs. `7.83`, Ice `1.03` vs. `1.23`). Meanwhile, removing either the **Multi-Slot Physics Bank** (`6.70 → 0.00` S1, `6.97 → 0.83` S2) or **Boredom + Focus** (`6.70 → 1.63` S1, `6.97 → 2.13` S2) caused catastrophic collapse (`p < 0.0001`), while **Reconsolidation** and **Procedural Skill Macros** stayed statistically indistinguishable from zero.

**Why this test:** Complex cognitive architectures easily hide dead weight behind one or two strong mechanisms, and small 8-seed dev sets easily fool you with noise (Leak L6). Testing every single module head-to-head on 30 never-seen seeds tells us what actually did the work—and directly checks whether `mode_switch_g`'s multi-slot memory loss flips in this harder domain.

> **Live simulation** (runs in the browser, not in this file): [open it](https://corellialab.github.io/curious_tpush/#sim-memory). Source: [`K2-thru-K5/sim.js`](https://github.com/CorelliaLab/curious_tpush/blob/main/K2-thru-K5/sim.js), [`site/sims/perspective_sims.js`](https://github.com/CorelliaLab/curious_tpush/blob/main/site/sims/perspective_sims.js).

**Sim 3. Side-by-side ablation race on identical physics shifts (K4 & K5).** Left: Full Multi-Slot Physics Bank (up to 6 maturity-frozen cards). Right: Choose any K5 ablation rival (default: fair Single-Slot Fast RLS, `λ=0.96`) running on the exact same random seed and regime schedule, with a live cumulative-goals strip chart underneath.

**Things to try in Sim 3**

1. **Leave Right Rival on `Single-Slot Fast RLS` and click "Next Regime Now" twice:** Watch the left agent spawn a fresh specialist card and keep scoring on *Weighted Base* and *Casters + Ice* while the single perpetually plastic learner gets eroded by noisy contact transients and stalls out.
2. **Switch Right Rival to `w/o Boredom + Focus`:** Watch the right pusher overshoot the target pad repeatedly or stall without gentle fine-motor throttling.
3. **Switch Right Rival to `w/o Frustration (Demo 09)` or `w/o Procedural Skills`:** Notice how closely the two sides match—visually confirming why K4 was killed and why compiled macros were statistically neutral on 30 fresh seeds.

**Figure 3. K5 held-out 30-seed factorial ablation (paired `Full − Arm ± 95% CI`, seeds 5001–5552).** Green-shaded rows mark the only two modules whose 95% confidence intervals exclude zero on both Suite 1 and Suite 2. Grey bars cross the dashed zero line—no statistically significant lift over 30 fresh seeds.

**▸ Show full 30-seed K4/K5 tables (Suite 1 & Suite 2, 516 total runs)**

**Suite 1 — 400 s Sparse-Reward Curriculum (30 held-out seeds `5001..5552`, `K2-thru-K5/benchmark_results.json`):**

| Ablation Arm | Full Goals (±95% CI) | Ch.5 Goals | Stalls >45 s | Paired Full − Arm (±95% CI) |
| --- | --- | --- | --- | --- |
| Full `K2-thru-K5` (0-oracle, K4) | 6.70 ± 1.61 | 0.90 ± 0.52 | 1.27 | *(reference)* |
| w/o Frustration (Demo 09 equiv.) | 7.10 ± 1.41 | 0.67 ± 0.39 | 1.40 | -0.40 ± 1.38 |
| w/o K4 Coast Bound (Old Jolt) | 7.37 ± 1.54 | 1.00 ± 0.59 | 1.13 | -0.67 ± 1.03 |
| w/o Procedural Skills | 7.73 ± 1.31 | 0.90 ± 0.53 | 1.37 | -1.03 ± 1.86 |
| w/o Reconsolidation | 6.70 ± 1.61 | 0.90 ± 0.52 | 1.23 | +0.00 ± 0.00 |
| **w/o Boredom + Focus** | **1.63 ± 0.64** | **0.00 ± 0.00** | 1.13 | **+5.07 ± 1.69*** |
| **Single-Slot Fast RLS (no Bank)** | **0.00 ± 0.00** | **0.00 ± 0.00** | 0.10 | **+6.70 ± 1.61*** |

**Suite 2 — 360 s 4-Regime Stress (Normal → Heavy Stem → Heavy Bar → Casters+Ice, 30 held-out seeds):**

| Ablation Arm | Total (±95% CI) | N / HS / HB | Ice (±95% CI) | Paired Full − Arm |
| --- | --- | --- | --- | --- |
| Full `K2-thru-K5` (0-oracle, K4) | 6.97 ± 1.05 | 2.10 / 1.60 / 2.23 | 1.03 ± 0.37 | *(reference)* |
| w/o Frustration (Demo 09 equiv.) | 7.83 ± 1.01 | 2.27 / 2.03 / 2.30 | 1.23 ± 0.37 | -0.87 ± 1.13 |
| w/o K4 Coast Bound (Old Jolt) | 7.33 ± 0.83 | 1.90 / 1.70 / 2.37 | 1.37 ± 0.30 | -0.37 ± 0.94 |
| w/o Procedural Skills | 6.27 ± 1.12 | 1.63 / 1.53 / 2.27 | 0.83 ± 0.43 | +0.70 ± 1.45 |
| w/o Reconsolidation | 7.00 ± 0.94 | 2.10 / 1.80 / 2.10 | 1.00 ± 0.34 | -0.03 ± 0.58 |
| **w/o Boredom + Focus** | **2.13 ± 0.71** | 0.83 / 0.40 / 0.83 | **0.07 ± 0.09** | **+4.83 ± 1.26*** |
| **Single-Slot Fast RLS (no Bank)** | **0.83 ± 0.35** | 0.63 / 0.20 / 0.00 | **0.00 ± 0.00** | **+6.13 ± 1.10*** |

**Verdict — K4 Kill (Frustration / joltEscape)**

Coast-bounded `joltEscape` trailed Demo 09 on Suite 1 (`6.70` vs. `7.10`), Suite 2 (`6.97` vs. `7.83`), and Ice (`1.03` vs. `1.23`) across 30 fresh seeds. Demo 10's earlier 8-seed gain was small-sample variance (Leak L6). **Recommendation: prune `joltEscape` from the minimal core.**

**Verdict — K5 Audited (2 Load-Bearing Pillars Proven, 3 Modules Flagged)**

**Keep:** Multi-Slot Physics Bank (`+6.70 ± 1.61*` S1, `+6.13 ± 1.10*` S2) and Boredom+Focus homeostasis (`+5.07 ± 1.69*` S1, `+4.83 ± 1.26*` S2), alongside K1/K3's touch-built geometry. **Prune / Redesign:** Frustration (`-0.40 / -0.87`), Reconsolidation (`+0.00 / -0.03`, redundant when `maxSlots = 6 ≥ N_regimes`), and Procedural Skill Macros (`-1.03 ± 1.86` S1, `+0.70 ± 1.45` S2 — neutral within 95% CI).

## Try the full-screen interactive labs

The inline simulations above show compact slices of the system. If you want the complete dashboards—2×2 factorial layouts, live internal meters, full textbook controls, all 10 exploratory stepping-stone demos, or the native Chipmunk2D inspector—launch any lab directly in your browser:

- **[K2–K5 Full 60 FPS Lab](https://corellialab.github.io/curious_tpush/K2-thru-K5/)** — Complete Demo 10 organism with 0 oracles, 5 shapes (`T/L/C/U/I`), 5-Chapter Textbook, Live Touch Map, Drive Meters, Blank Slate reset, and live K4/K5 ablation toggles.
- **[Native PushT-v0 Viewer](https://corellialab.github.io/curious_tpush/K2_pymunk_port/)** — Inspect real recorded `libchipmunk.so.7` + `Shapely` runs (blank-slate Ep 1→15, 88% stationary, 45% shifted CoG) with live touch-map & meter overlays.
- **[K1a vs. K1b Lab](https://corellialab.github.io/curious_tpush/K1_leak_excision/)** — Compare blind pose proxy (`K1a`, collapses to 0.00) directly against touch-grid self-IoU (`K1b`) with zero shape or gust oracles.
- **[Frozen Exploratory Arc](https://corellialab.github.io/curious_tpush/demos/10_frustration_cycle_breaker/)** — The untouched exploratory stepping-stone prototypes (Demos 01 through 10) audited before K1–K5—kept intact so anyone can diff what changed.

*Individual stepping-stone prototypes: [01](https://corellialab.github.io/curious_tpush/demos/01_manipulation_dynamics/) · [02](https://corellialab.github.io/curious_tpush/demos/02_boredom_surprise/) · [03](https://corellialab.github.io/curious_tpush/demos/03_boredom_reconsolidation/) · [04](https://corellialab.github.io/curious_tpush/demos/04_multijoint_locomotion/) · [05](https://corellialab.github.io/curious_tpush/demos/05_pusht_dynamics/) · [06](https://corellialab.github.io/curious_tpush/demos/06_pusht_emergent_skills/) · [07](https://corellialab.github.io/curious_tpush/demos/07_pusht_fine_control/) · [08](https://corellialab.github.io/curious_tpush/demos/08_pusht_skill_accumulation/) · [09](https://corellialab.github.io/curious_tpush/demos/09_curriculum_goal_discovery/) · [10](https://corellialab.github.io/curious_tpush/demos/10_frustration_cycle_breaker/).*

## What we learned (a discussion, not a final verdict)

Stepping back across all 516 held-out runs, the native Chipmunk2D port, and our 69-source audit, here is our honest reading of what happened—offered as a discussion for readers to test, not a closed conclusion:

1. **We found the boundary `mode_switch_g` was looking for.** In `mode_switch_g`, multi-slot memory lost because 2D navigation relearned too easily. Once we moved to non-convex contact pushing, a perpetually plastic Single-Slot Fast RLS collapsed completely (`6.70 → 0.00` S1; `6.97 → 0.83` S2), because contact transients eroded calibrated dynamics whenever weights weren't frozen on mature specialist cards.
2. **A tiny three-pillar white-box core did almost all the work.** Strip away everything K4 and K5 failed to validate and only three mechanisms remain: (a) *touch-built local geometry & affordances*, (b) *maturity-frozen Soft-MOSAIC multi-slot physics memory*, and (c) *Boredom+Focus fine-motor homeostasis*. Together, they bypassed the 4-million-step online RL exploration wall on state-space Push-T by >300× and transferred untouched to four unseen shapes.
3. **Pre-registered held-out testing saved us from believing our own hype.** On the original 8 development seeds, Demo 10's Frustration cycle-breaker looked like a 3.6× breakthrough on Chapter 5. On 30 fresh seeds, it vanished completely (K4 Kill). Likewise, the Procedural Skill Bank looked intuitively appealing when watching replays, yet turned out statistically neutral over 30 seeds. Without held-out ablations, we would have shipped three unnecessary layers thinking they were essential.
4. **How far to trust these results:** Trust the code and JSON only as far as you inspect them. All K2 runs observe clean 5D state (not raw pixels), K3 unseen shapes have only been tested in our viscous JS simulator (not yet in dry-friction Chipmunk2D), and our sparse `GoalModel` picks from 6 structured relational channels. Within those explicit boundaries, every number is reproducible from a single terminal command.

## What would come next (not run, not approved)

1. **Pruned 3-pillar core in dry-friction Chipmunk2D (K2 + K3 + K5 combined):** Port the pruned 3-pillar core (with Multi-Slot Bank, without Frustration or Reconsolidation) into `K2_pymunk_port` and test both unseen `L/C/U/I` shapes under dry Coulomb friction and whether live Shifted-CoG recovery jumps from `45%` toward `80%+`.
2. **Memory-starved Reconsolidation test:** Re-test Reconsolidation specifically when bank capacity is strictly smaller than the number of active physics regimes (e.g., `maxSlots = 2` across 4–5 regimes), where spawning a fresh card is no longer free.
3. **From 5D state to real perception:** Pair the 3-pillar controller with a lightweight monocular object pose tracker on a physical tabletop pusher to see where real camera jitter and backlash break the kinematic contact estimator.

## References

1. Simmons, V. with Gemini (2026). *Mode Switch in 2D: When should a learning robot stop trusting what it knows, look around, and switch models?* CorelliaLab Open Perspective. [github.com/CorelliaLab/mode_switch_g](https://github.com/CorelliaLab/mode_switch_g) [direct predecessor repo]
2. Simmons, V. with Gemini (2026). *Curious Manipulator Literature & Leak Audit (69 verified sources).* Companion survey in this repo. [survey/paper/curious_manipulator_survey.pdf](https://corellialab.github.io/curious_tpush/survey/paper/curious_manipulator_survey.pdf) [companion survey]
3. Simmons, V. with Claude (2026). *Five Fields in 2D: How do robots keep learning after they ship?* CorelliaLab Open Perspective & template origin. [corellialab.github.io/five_fields](https://corellialab.github.io/five_fields/) [earlier lineage & template]
4. Chi, C., Feng, S., Du, Y., Xu, Z., Cousineau, E., Burchfiel, B., & Song, S. (2023). Diffusion Policy: Visuomotor Policy Learning via Action Diffusion. *RSS 2023 / IJRR 2024*. [arXiv:2303.04137](https://arxiv.org/abs/2303.04137) [read via survey audit]
5. Ma, et al. (2026). Online Diffusion Reinforcement Learning / ESM on Push-T & unseen shapes (reporting 0% for PPO/SAC/TD3 and 100% for ESM at 4M steps). [cited & audited in companion survey]
6. Haruno, M., Wolpert, D. M., & Kawato, M. (2001). MOSAIC model for sensorimotor learning and control. *Neural Computation*, 13(10), 2201–2220. [doi:10.1162/089976601750541778](https://doi.org/10.1162/089976601750541778) [read via survey audit]
7. Lee, S., Wang, Y., Etukuru, H., Kim, H. J., Shafiullah, N. M. M., & Pinto, L. (2024). Behavior Generation with Latent Actions (VQ-BeT). *ICML 2024*. [arXiv:2403.03181](https://arxiv.org/abs/2403.03181) [read via survey audit]
8. Bengio, Y., Louradour, J., Collobert, R., & Weston, J. (2009). Curriculum learning. *ICML 2009*, 41–48. [doi:10.1145/1553374.1553380](https://doi.org/10.1145/1553374.1553380) [read via survey audit]
9. Oudeyer, P.-Y., Kaplan, F., & Hafner, V. V. (2007). Intrinsic motivation systems for autonomous mental development. *IEEE Trans. Evolutionary Computation*, 11(2), 265–286. [doi:10.1109/TEVC.2006.890271](https://doi.org/10.1109/TEVC.2006.890271) [read via survey audit]
10. Elfes, A. (1989). Using occupancy grids for mobile robot perception and navigation. *IEEE Computer*, 22(6), 46–57. [doi:10.1109/2.30720](https://doi.org/10.1109/2.30720) [read via survey audit]
11. Ugur, E., & Piater, J. (2015). Bottom-up learning of object categories, action effects and logical rules: From continuous manipulative exploration to symbolic planning. *ICRA 2015*. [doi:10.1109/ICRA.2015.7139553](https://doi.org/10.1109/ICRA.2015.7139553) [read via survey audit]
12. Hogan, N. (1985). Impedance control: An approach to manipulation. *ASME J. Dynamic Systems, Measurement, and Control*, 107(1), 1–24. [doi:10.1115/1.3140702](https://doi.org/10.1115/1.3140702) [read via survey audit]
13. Jauffret, A., Cuperlier, N., Tarroux, P., & Gaussier, P. (2013). From self-assessment to frustration, a small step toward autonomy in robotic navigation. *Frontiers in Neurorobotics*, 7, 16. [doi:10.3389/fnbot.2013.00016](https://doi.org/10.3389/fnbot.2013.00016) [read via survey audit]
14. Konidaris, G., & Barto, A. G. (2009). Skill discovery in continuous reinforcement learning domains using skill chaining. *NeurIPS 2009*. [read via survey audit]
15. Cadène, R., et al. (2024). LeRobot: State-of-the-art Machine Learning for Real-World Robotics in Pytorch (`gym-pusht` & `diffusion_pusht_keypoints` benchmarks). [github.com/huggingface/lerobot](https://github.com/huggingface/lerobot) [read via repo & survey]
16. Simmons, V. with Claude (2026). *Slugbot: Body Maps Built from Contact Steer a Robot Swarm Through a Slime-Mold Life Cycle* (pill-button & hero-strip layout inspiration). [corellialab.github.io/slugbot_recursive](https://corellialab.github.io/slugbot_recursive/) [layout inspiration]

**Authors & AI credit:** Von Simmons (independent researcher; questions & critique: [open an issue](https://github.com/CorelliaLab/curious_tpush/issues)) provided the research direction, framing, and judgments. Gemini (Google DeepMind, AI collaborator) built the simulations, verification harnesses, 69-source audit, LaTeX paper, and interactive site.  
 **Date & Licences:** December 6, 2026 · Code is MIT ([`LICENSE`](https://github.com/CorelliaLab/curious_tpush/blob/main/LICENSE)); text, figures, and paper are CC BY 4.0 ([`LICENSE-DOCS.md`](https://github.com/CorelliaLab/curious_tpush/blob/main/LICENSE-DOCS.md)) · Follows the [Open Perspective template](https://github.com/CorelliaLab/curious_tpush/blob/main/OPEN_PERSPECTIVE_TEMPLATE.md) with hero & button styling adapted from [Slugbot](https://corellialab.github.io/slugbot_recursive/).

# Reference Audit and Search Log

For *The Curious Manipulator: Mathematical Anatomy, Cross-Field Alignment, and Push-T Standing of a Zero-Demo Adaptive Pushing Agent* (Open Perspective Survey, December 6, 2026).

Every entry in [`paper/refs.bib`](paper/refs.bib) carries a `readstatus` tag and, where applicable, a `verifynote`. Running `python3 survey/paper/tools/check_refs.py` enforces required fields, DOI syntax, citation coverage, and prints all read-status counts and notes.

**Read status definitions:**
- **full**: the complete text (or primary arXiv HTML / Frontiers full article / CorelliaLab repo document) was read directly in this session.
- **partial**: substantive sections were read directly in this session, or full-text findings were cross-referenced from the companion CorelliaLab surveys (`five_fields`, `mode_switch_g`) with DOI/URL verified.
- **abstract**: abstract, landing page, or publisher record verified and read.
- **metadata**: existence and bibliographic record confirmed (e.g., book monograph); full text not read.

**Counts:** `9 full`, `19 partial`, `40 abstract`, `1 metadata` (**69 entries total, 69 cited keys, 0 errors, 0 warnings**).

## Verification Notes (December 6, 2026)

- **Offline deterministic check:** `python3 survey/paper/tools/check_refs.py` passed with `69 entries, 69 cited keys, 0 errors, 0 warnings`.
- **DOI and URL verification:** Every DOI and URL in `paper/refs.bib` was verified either via web search/browsing of publisher/arXiv/Frontiers/Hugging Face records in this session or reused from the previously registry-verified CorelliaLab bibliographies (`five_fields`, `mode_switch_g`).
- **Why `--online` was not run inside the VM shell:** Direct outbound HTTP requests from the VM's Python process to `doi.org` are blocked by the container's network policy. Run `python3 survey/paper/tools/check_refs.py --online` on any machine with direct internet access to repeat automated handle resolution.
- **Demo 10 code verification:** All line numbers, equations, constants, and leak findings were audited directly in `demos/10_frustration_cycle_breaker/sim.js` (2,855 lines, kept untouched), and benchmark tables were verified by executing `node demos/10_frustration_cycle_breaker/verify.js` (exit code 0).

## Per-Reference Table

| Key | Status | Read at / Provenance | Supports (in the paper) |
|---|---|---|---|
| `perspectivetemplate` | full | `CorelliaLab/slugbot` | Survey format and honesty policy |
| `simmons2026fivefields` | full | `CorelliaLab/five_fields` | Series lineage; experimental kill-criteria discipline |
| `simmons2026modeswitch` | full | `CorelliaLab/mode_switch_g` | Series lineage; drop-and-relearn baseline; prior MOLe/MBCD/IT&E findings |
| `mason1986` | abstract | Semantic Scholar / IJRR record | Classical quasi-static pushing voting theorem |
| `goyal1991` | abstract | Wear record / Cornell PDF abstract | Dry Coulomb friction limit surface contrast vs.\ viscous `sim.js` |
| `lynch1996` | abstract | IJRR record | Stable pushing mechanics, controllability, and planning |
| `zhou2016` | abstract | arXiv:1602.06056 | Convex polynomial limit-surface identification; Kill Criterion K2 |
| `bauza2017` | abstract | arXiv:1704.03033 | Probabilistic data-driven planar pushing with heteroscedastic GPs |
| `bauza2018` | partial | arXiv:1807.09904 | Data-efficient GP-MPC pushing in $<10$ real pushes; Kill Criterion K2 |
| `hogan2020` | abstract | arXiv:1710.05724 | Reactive planar manipulation with convex hybrid MPC |
| `stuber2020` | partial | Frontiers in Robotics and AI | Robot pushing survey; gap in online re-ID + unknown geometry |
| `song2020` | abstract | arXiv:2005.05456 / RSS 2020 | Identifying unknown mass/friction via differentiable physics |
| `moura2022` | abstract | arXiv:2109.13145 / ICRA 2022 | Complementarity-constrained trajectory optimization (MPCC) for pushing |
| `ferrandis2023` | abstract | arXiv:2308.02459 / IROS 2023 | Multimodal categorical RL pushing transferred to KUKA iiwa |
| `hogan1985` | abstract | ASME JDSMC record | Impedance/admittance control foundation for Eq.\ (9) |
| `elfes1989` | abstract | IEEE Computer record | Classical occupancy-grid mapping foundation for `bumpGrid` |
| `bohg2017` | abstract | arXiv:1604.03670 / IEEE TRO | Interactive Perception survey (action-perception disambiguation) |
| `sahin2007` | abstract | Adaptive Behavior / author PDF | Formalization of robotic affordances as entity-behavior-effect |
| `montesano2008` | abstract | IEEE TRO / author PDF | Bayesian network affordance learning from visual features and actions |
| `jamone2016` | abstract | IEEE TCDS record | Cross-disciplinary affordances survey |
| `ugur2015` | abstract | ICRA 2015 PDF abstract | Bottom-up continuous exploration to object categories & PDDL rules |
| `baldassarre2019` | full | Frontiers in Neurorobotics HTML | Intrinsic affordance learning + active attention + 1-step planning |
| `wolpert1998` | partial | Cross-ref `mode_switch_g` (full) | Multiple paired forward-inverse motor models |
| `haruno2001` | partial | Cross-ref `mode_switch_g` (full) | MOSAIC softmax responsibility weighting ancestor of Eq.\ (7) |
| `narendra1997` | abstract | IEEE TAC record | Multiple Model Adaptive Control (MMAC) |
| `kuipers2010` | abstract | IEEE TAC record | Multiple Model Adaptive Control with soft mixing |
| `mesbah2018` | partial | Cross-ref `mode_switch_g` (full) | Dual Stochastic MPC survey; explicit dual-control info-gain heuristic |
| `nader2000` | abstract | Nature / PubMed record | Biological memory reconsolidation after retrieval |
| `gershman2017` | partial | Cross-ref `mode_switch_g` (full) | Computational latent-cause theory of memory modification/reconsolidation |
| `heald2021` | partial | Cross-ref `mode_switch_g` (full) | COIN sticky HDP-HMM contextual inference (proper vs.\ apparent learning) |
| `cully2015` | partial | Cross-ref `five_fields` (full) | IT&E fast robot damage recovery (~1 min online, 2-week offline MAP-Elites) |
| `nagabandi2019` | partial | Cross-ref `mode_switch_g` (full) | MOLe meta-learned online CRP dynamics mixture + MPC |
| `alegre2021` | partial | Cross-ref `mode_switch_g` (full) | MBCD multivariate CUSUM over neural ensembles + SAC context bank |
| `doya2002` | partial | Cross-ref `five_fields` | Neuromodulation as RL meta-parameter gating |
| `yudayan2005` | partial | Cross-ref `mode_switch_g` | Expected (ACh) vs.\ unexpected (NE) uncertainty |
| `astonjones2005` | partial | Cross-ref `mode_switch_g` (full) | Locus coeruleus Adaptive Gain Theory / tonic disengagement |
| `schmidhuber1991` | abstract | IDSIA SAB 1991 HTML | Early dynamic curiosity and boredom in model-building controllers |
| `schmidhuber2010` | abstract | IEEE TAMD record | Formal theory of compression progress and intrinsic motivation |
| `oudeyer2007` | abstract | IEEE TEVC record | Intelligent Adaptive Curiosity (IAC) learning-progress exploration |
| `yu2019` | full | Frontiers in Neurorobotics HTML | Homeo-Heterostatic Value Gradients (HHVG) boredom-driven curious learning |
| `jauffret2013` | full | Frontiers in Neurorobotics HTML | Neural self-assessment & frustration neuron for robotic deadlock escape |
| `moerland2018` | partial | Cross-ref `five_fields` (full) | Survey of emotion in reinforcement learning agents and robots |
| `canamero2019` | partial | Cross-ref `five_fields` | Embodied robot models for homeostatic emotion |
| `lewis2016` | partial | Cross-ref `five_fields` | Basic pleasure / hormone modulation in motivated foraging robots |
| `gerstner2018` | abstract | Frontiers in Neural Circuits | NeoHebbian three-factor synaptic eligibility traces |
| `sutton1999` | abstract | Artificial Intelligence record | Options framework for temporal abstraction in RL |
| `konidaris2009` | abstract | NeurIPS 2009 record | Skill Chaining in continuous RL domains |
| `konidaris2018` | abstract | JAIR record | From Skills to Symbols (probabilistic precondition/effect soundness) |
| `konidaris2026` | abstract | IJCAI 2026 proceedings | Recent synthesis of learned representations for robotic planning |
| `metzen2013` | abstract | Frontiers in Neurorobotics | Incremental intrinsic-motivation learning of skill collections |
| `kumar2024` | abstract | arXiv:2402.15025 (RSS 2024) | Planning to learn continuous skill parameter policies |
| `anderson2004` | abstract | Psychological Review record | ACT-R cognitive architecture & production compilation |
| `laird2012` | metadata | MIT Press book record | Soar cognitive architecture (impasse resolution, chunking) |
| `theraulaz1999` | abstract | Artificial Life record | Biological stigmergy (indirect pheromone-trace coordination) |
| `forestier2022` | abstract | JMLR / arXiv:1708.02190 | IMGEP intrinsically motivated goal exploration & automatic curricula |
| `colas2022` | abstract | JAIR record | Autotelic agents with goal-conditioned RL survey |
| `lanillos2021` | partial | Cross-ref `mode_switch_g` (full) | Active Inference in robotics survey; continuous-time goal-vs.-fault ambiguity |
| `pezzato2020` | abstract | arXiv:1909.12768 / IEEE RA-L | Active Inference adaptive controller on real 7-DOF manipulator |
| `bengio2009` | abstract | ICML 2009 record | Foundational curriculum learning |
| `florensa2017` | abstract | arXiv:1707.05300 / CoRL 2017 | Reverse curriculum generation for RL |
| `narvekar2020` | abstract | JMLR / arXiv:2003.04960 | Curriculum learning for RL survey |
| `florence2022` | abstract | arXiv:2109.00137 / CoRL 2022 | Implicit Behavioral Cloning (early Push-T origin) |
| `shafiullah2022` | abstract | arXiv:2206.11251 / NeurIPS 2022 | Behavior Transformers (BeT) |
| `chi2023` | full | arXiv:2303.04137v5 (IJRR 2024) | Diffusion Policy & standard `pymunk` / real UR5 Push-T benchmark numbers |
| `lee2024vqbet` | full | arXiv:2403.03181v1 (ICML 2024) | VQ-BeT Push-T final IoU and 5×–25× inference speedup |
| `cadene2024lerobot` | partial | Hugging Face LeRobot model cards | Standard `gym-pusht` 95% overlap strict success & 500-episode eval numbers |
| `hafner2023` | abstract | arXiv:2301.04104 (Nature 2025) | DreamerV3 world-model RL baseline |
| `zhou2025dinowm` | partial | arXiv:2411.04983v2 (ICML 2025) | DINO-WM (0.90) vs.\ DreamerV3 (0.30) Push-T visual world-model planning |
| `ma2026esm` | full | arXiv:2607.10892v1 | Zero-demo online Diffusion RL (ESM 100% in 4M steps) vs.\ SAC/PPO/TD3 (0% on T-block) |

## Search Waves

1. **Wave 1 — Planar pushing mechanics & system ID:** Mason (1986), Goyal et al.\ (1991), Lynch & Mason (1996), Zhou et al.\ (2016), Bauza & Rodriguez (2017, 2018), Hogan & Rodriguez (2020), Stüber et al.\ (2020), Song & Boularias (2020), Moura et al.\ (2022), Ferrandis et al.\ (2023).
2. **Wave 2 — Multiple models, dual control, reconsolidation & fast adaptation:** Narendra & Balakrishnan (1997), Wolpert & Kawato (1998), Haruno et al.\ (2001), Kuipers & Ioannou (2010), Nader et al.\ (2000), Gershman et al.\ (2017), Heald et al.\ (2021), Mesbah (2018), Cully et al.\ (2015), Nagabandi et al.\ (2019), Alegre et al.\ (2021).
3. **Wave 3 — Compliant control, tactile mapping, interactive perception & affordances:** Hogan (1985), Elfes (1989), Bohg et al.\ (2017), Şahin et al.\ (2007), Montesano et al.\ (2008), Jamone et al.\ (2016), Ugur & Piater (2015), Baldassarre et al.\ (2019).
4. **Wave 4 — Affective modulators, boredom/frustration, skills, cognitive architectures & active inference:** Schmidhuber (1991, 2010), Doya (2002), Yu & Dayan (2005), Aston-Jones & Cohen (2005), Oudeyer et al.\ (2007), Jauffret et al.\ (2013), Lewis & Cañamero (2016), Moerland et al.\ (2018), Yu et al.\ (2019), Cañamero (2021), Gerstner et al.\ (2018), Sutton et al.\ (1999), Konidaris & Barto (2009), Metzen & Kirchner (2013), Konidaris et al.\ (2018, 2026), Kumar et al.\ (2024), Anderson et al.\ (2004), Laird (2012), Theraulaz & Bonabeau (1999), Forestier et al.\ (2022), Colas et al.\ (2022), Pezzato et al.\ (2020), Lanillos et al.\ (2021).
5. **Wave 5 — Curriculum learning & Push-T benchmarks:** Bengio et al.\ (2009), Florensa et al.\ (2017), Narvekar et al.\ (2020), Florence et al.\ (2022), Shafiullah et al.\ (2022), Chi et al.\ (2024/RSS 2023), Lee et al.\ (2024), Cadene et al.\ (2024), Hafner et al.\ (2025/2023), Zhou et al.\ (2025), Ma et al.\ (2026).

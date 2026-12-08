# Curious Manipulation in 2D

**Can a small transparent controller learn to push unknown objects by coaching and touch alone—and keep working when the dynamics suddenly change?**

An [Open Perspective (v3)](OPEN_PERSPECTIVE_TEMPLATE.md) with a live zero-oracle 2D simulation following [`CorelliaLab/mode_switch_g`](https://github.com/CorelliaLab/mode_switch_g) (and citing [`CorelliaLab/five_fields`](https://github.com/CorelliaLab/five_fields)).

> **Epistemic note — evaluate it for yourself:** This project crosses control theory, robotics, reinforcement learning, and cognitive modeling, and was built iteratively with an AI collaborator. We present this repository as **what we intended to build and test**, together with every automated leak guard, 516 held-out simulation runs, and all passes *and* kills—so readers and coding agents can inspect the code and judge every result directly.

---

## Quick Links (Start Here)

- **Live Open Perspective v3 (3-depth interactive page & live real-engine sandbox):** https://corellialab.github.io/curious_tpush/
- **3D 6-DOF KUKA IK Arm Demo (WebGL orbit/zoom + transparent-arm top-down PiP 2D view):** https://corellialab.github.io/curious_tpush/3d_arm/ ([`3d_arm/index.html`](3d_arm/index.html))
- **Narrated Walkthrough Video (~3 min, 1280×720 H.264 + AAC + English captions):** https://corellialab.github.io/curious_tpush/#summary-video-section ([direct MP4](site/media/curious_manipulator.mp4) · [captions `.vtt`](site/media/curious_manipulator.vtt))
- **Companion Technical Paper (dense PDF, 11 pp., K1–K5 full math & stats):** [`paper/curious_manipulator_paper.pdf`](paper/curious_manipulator_paper.pdf) ([LaTeX source](paper/curious_manipulator_paper.tex))
- **69-Source Literature & Leak Audit Survey (PDF, 20 pp.):** [`survey/paper/curious_manipulator_survey.pdf`](survey/paper/curious_manipulator_survey.pdf) ([`survey/SUMMARY.md`](survey/SUMMARY.md) · [`survey/REFERENCES_AUDIT.md`](survey/REFERENCES_AUDIT.md))
- **Text version of the perspective (AI agents, start here):** [`PERSPECTIVE.md`](PERSPECTIVE.md)
- **Archived v2 Open Perspective frontend & template:** https://corellialab.github.io/curious_tpush/archive/v2_perspective/ ([`archive/v2_perspective/`](archive/v2_perspective/) · [`OPEN_PERSPECTIVE_TEMPLATE_V2.md`](archive/v2_perspective/OPEN_PERSPECTIVE_TEMPLATE_V2.md))
- **Plain-language pre-K1 audit summary:** [`PLAIN_SUMMARY.md`](PLAIN_SUMMARY.md)
- **Direct predecessor repository (lineage):** [`CorelliaLab/mode_switch_g`](https://github.com/CorelliaLab/mode_switch_g) (and earlier lineage [`CorelliaLab/five_fields`](https://github.com/CorelliaLab/five_fields))

## Signature Behaviors in Motion (Real Zero-Oracle Runs)

| Sweeping concave circling (touch-grid Dijkstra) | Nimble sub-pixel finishing (`Chipmunk2D >95%`) |
| :---: | :---: |
| ![Sweeping concave circling](site/media/gifs/sweep_circle.gif) | ![Nimble sub-pixel finishing](site/media/gifs/nimble_finish.gif) |
| **Sculpting an unseen U-fork by touch (`0` edits)** | **Sudden dynamics shift + wind gust recovery** |
| ![Sculpting unseen U-fork by touch](site/media/gifs/touch_sculpt.gif) | ![Sudden dynamics shift and gust recovery](site/media/gifs/dynamics_shift.gif) |

### Live Full-Screen Browser Labs (GitHub Pages)

| Lab | Online URL | Local Folder & Results |
| :--- | :--- | :--- |
| **3D 6-DOF KUKA IK Arm Studio** *(real `K2-thru-K5/sim.js`, 360° orbit/zoom, transparent-arm top-down PiP)* | https://corellialab.github.io/curious_tpush/3d_arm/ | [`3d_arm/`](3d_arm/) |
| **Unified K2–K5 60 FPS Lab** *(latest — 0 oracles, T/L/C/U/I, Textbook, Touch Map, K4/K5 toggles)* | https://corellialab.github.io/curious_tpush/K2-thru-K5/ | [`K2-thru-K5/`](K2-thru-K5/) · [`RESULTS.md`](K2-thru-K5/RESULTS.md) · [`benchmark_results.json`](K2-thru-K5/benchmark_results.json) |
| **K2 Native Chipmunk2D (`PushT-v0`) Viewer** *(0 wrench sensor, `>95%` Shapely overlap)* | https://corellialab.github.io/curious_tpush/K2_pymunk_port/ | [`K2_pymunk_port/`](K2_pymunk_port/) · [`RESULTS.md`](K2_pymunk_port/RESULTS.md) |
| **K1 Leak Excision Lab** *(K1a blind pose vs. K1b touch-grid self-IoU)* | https://corellialab.github.io/curious_tpush/K1_leak_excision/ | [`K1_leak_excision/`](K1_leak_excision/) · [`RESULTS.md`](K1_leak_excision/RESULTS.md) |
| **Frozen Exploratory Prototype Arc (Demos 01–10)** | https://corellialab.github.io/curious_tpush/demos/10_frustration_cycle_breaker/ | [`demos/`](demos/) · [`OVERALL_SUMMARY.md`](OVERALL_SUMMARY.md) · [`DEMO_FINDINGS.md`](DEMO_FINDINGS.md) · [`MECHANISMS_EXPLAINED.md`](MECHANISMS_EXPLAINED.md) · [`SYSTEM_BLOCK_DIAGRAM.md`](SYSTEM_BLOCK_DIAGRAM.md) |

---

## Kill-Test Scoreboard (K1–K5 Complete)

| Test | Question | Held-Out Outcome | Verdict |
| :--- | :--- | :--- | :---: |
| **Static Leak Guard** | Zero shape, IoU, gust, contact, or wrench oracles in agent code? | `0` violations across 21 forbidden JS tokens & 7 Python tokens | **PASS** |
| **K1** ([`K1_leak_excision/`](K1_leak_excision/RESULTS.md)) | Patch ground-truth overlap (L1) & gust flag (L2) | Touch-grid `K1b` beat leaked Demo 10 on 16 fresh seeds (`7.06` vs `6.13`); blind pose proxy `K1a` collapsed to `0.00` | **PASS** |
| **K2** ([`K2_pymunk_port/`](K2_pymunk_port/RESULTS.md) + [`K2-thru-K5/`](K2-thru-K5/RESULTS.md)) | Excise wrench sensor & clear `≥50%` at strict `>95%` overlap on native `Chipmunk2D` within `≤200k` steps | **80.0% frozen** (`5,576` steps) / **88.0% online** (`12,487` steps) on 50 held-out `PushT-v0` eps (5D state, 0 demos, 0 NNs) | **PASS** |
| **K3** ([`K2-thru-K5/`](K2-thru-K5/RESULTS.md)) | Zero-edit unseen shapes (`L, C, U, I`) from blank slate | **4/4 unseen shapes** mapped `63–79` solid cells, reached Ch.`3.75–4.25`, solved `4.00–6.33` multi-regime goals (12 fresh seeds) | **PASS** |
| **K4** ([`K2-thru-K5/`](K2-thru-K5/RESULTS.md)) | Make coasting-bounded `joltEscape` beat Demo 09 on S1, S2 Total, & Ice | Trailed Demo 09 across 30 fresh seeds (`S1 6.70 vs 7.10`, `S2 6.97 vs 7.83`, `Ice 1.03 vs 1.23`); Demo 10's 8-seed lift was variance | **KILL** |
| **K5** ([`K2-thru-K5/`](K2-thru-K5/RESULTS.md)) | 30-seed held-out factorial ablation (516 runs, 95% CIs) | **Keep (p < 0.0001):** Multi-Slot Physics Bank (`+6.70*` / `+6.13*`) & Boredom+Focus (`+5.07*` / `+4.83*`). **Prune / Neutral:** Frustration, Reconsolidation, Procedural Skill Macros | **AUDITED** |

---

## Evaluate It Yourself (Reproduction Commands)

All benchmarks, leak guards, figures, and derived docs regenerate cleanly from the repository root:

```bash
# 1. Run K2-thru-K5 Static Leak Guard + 516-run K3/K4/K5 benchmark (Node 18+, ~8 min on 2 cores)
node K2-thru-K5/verify.js

# 2. Run K2 Native Chipmunk2D PushT-v0 Static Leak Guard & 50-ep eval (requires libchipmunk + shapely)
python3 K2_pymunk_port/verify.py

# 3. Run K1 Leak Excision Static Leak Guard & 16-seed benchmark
node K1_leak_excision/verify.js

# 4. Regenerate hero progression strip & all PNG data figures
node tools/capture_hero_snapshots.js && python3 tools/generate_figures.py

# 5. Regenerate the narrated ~3-minute MP4 video, WebVTT captions & poster frame
node tools/capture_video_tracks.js && python3 tools/generate_narration.py && python3 tools/render_video.py

# 6. Regenerate the 4 looping signature behavior GIFs
node tools/capture_gif_moments.js && python3 tools/generate_gifs.py

# 7. Regenerate PERSPECTIVE.md from index.html (or check sync with --check)
python3 tools/page_to_md.py
```

---

## Repository Map

| Path | What it is |
| :--- | :--- |
| [`index.html`](index.html) & [`site/`](site/) | Open Perspective v3 progressive-depth page (`01 / Surface`, `02 / Verification`, `03 / Formalism`) + data-rendered `figures/`, narrated `media/curious_manipulator.mp4` + `.vtt`, and `media/gifs/`. |
| [`archive/v2_perspective/`](archive/v2_perspective/) | Live-browseable archive of the previous v2 Open Perspective frontend (`index.html`, `site/`), `PERSPECTIVE_V2.md`, and `OPEN_PERSPECTIVE_TEMPLATE_V2.md`. |
| [`PERSPECTIVE.md`](PERSPECTIVE.md) | Full text version of all 3 depths of the Open Perspective page, auto-generated by `tools/page_to_md.py`. |
| [`paper/`](paper/) | Dense 11-page companion technical paper (`curious_manipulator_paper.pdf`, `.tex`, `.bbl`). |
| [`survey/`](survey/) | 69-source literature & leak audit survey (`curious_manipulator_survey.pdf`, `refs.bib`, `SUMMARY.md`, `REFERENCES_AUDIT.md`). |
| [`K2-thru-K5/`](K2-thru-K5/) | Unified zero-oracle 60 FPS organism (`sim.js`, `index.html`, `verify.js`, `benchmark_results.json`, `RESULTS.md`). |
| [`K2_pymunk_port/`](K2_pymunk_port/) | Native `libchipmunk.so.7` + `Shapely` `PushT-v0` port (`agent.py`, `pusht_chipmunk_env.py`, `verify.py`, `replays.json`, `index.html`). |
| [`K1_leak_excision/`](K1_leak_excision/) | K1 leak-excision experiment (`K1a` blind pose vs. `K1b` touch-grid self-IoU). |
| [`demos/`](demos/) | Frozen exploratory stepping-stone prototypes (`01_manipulation_dynamics` through `10_frustration_cycle_breaker`). |
| [`tools/`](tools/) | Deterministic generators: `capture_hero_snapshots.js`, `generate_figures.py`, `capture_video_tracks.js`, `generate_narration.py`, `render_video.py`, `capture_gif_moments.js`, `generate_gifs.py`, `page_to_md.py`. |
| [`OPEN_PERSPECTIVE_TEMPLATE.md`](OPEN_PERSPECTIVE_TEMPLATE.md) | Carried-forward Open Perspective Template **v3** (Warm Archival Survey progressive-depth spec + v2 scientific/media rigor). |

## Authors & Licenses

Von Simmons (independent researcher; questions & critique: [open an issue](https://github.com/CorelliaLab/curious_tpush/issues)) provided the research direction, framing, and judgments; Gemini (Google DeepMind, AI collaborator) built the simulations, verification harnesses, survey, LaTeX paper, and interactive site. Code is MIT ([`LICENSE`](LICENSE)); text, figures, and papers are CC BY 4.0 ([`LICENSE-DOCS.md`](LICENSE-DOCS.md)).

# The Curious Manipulator Survey

**Mathematical Anatomy, Cross-Field Alignment, and Push-T Standing of a Zero-Demo Adaptive Pushing Agent.**

An Open Perspective Survey (format: [`PERSPECTIVE_TEMPLATE.md`](https://github.com/CorelliaLab/slugbot/blob/main/PERSPECTIVE_TEMPLATE.md); continuation of [`five_fields`](https://github.com/CorelliaLab/five_fields) and [`mode_switch_g`](https://github.com/CorelliaLab/mode_switch_g)). December 6, 2026.

**Summary:** We audit Demo 10 (`demos/10_frustration_cycle_breaker/sim.js`) completely untouched as an honest snapshot across 69 verified sources. We extract its exact discrete-time dynamics, uncover six code-level leaks/hidden priors (including direct calls to `computeTIoU` and `world.gustActive`), align all seven mechanism families against 15--40 years of robotics, control, RL, and cognitive literature, stress-test whole-system novelty against developmental robotics and active inference, position it honestly against modern Push-T benchmarks (Diffusion Policy, VQ-BeT, DINO-WM, and 2026 online Diffusion RL), and specify five pre-registerable kill criteria (K1--K5) required to turn *Conditional Architectural Novelty* into a verified result.

| Path | What it is |
| --- | --- |
| `paper/curious_manipulator_survey.tex` | LaTeX source (with TikZ architecture + leak diagram) |
| `paper/refs.bib` | Bibliography (69 entries); every entry records `readstatus` (`full` / `partial` / `abstract` / `metadata`) and `verifynote` where applicable |
| `paper/tools/check_refs.py` | Deterministic reference checker (offline; `--online` queries `doi.org` handle registry and URLs) |
| `paper/curious_manipulator_survey.bbl` | Generated BibTeX bibliography (`unsrtnat`) |
| `paper/curious_manipulator_survey.pdf` | Compiled survey paper (20 pages including references) |
| `REFERENCES_AUDIT.md` | Full 69-source audit table, read provenance, verification notes, and search waves |
| `SUMMARY.md` | Concise technical executive summary of mathematical anatomy, leaks, benchmark standing, verdict, and kill criteria |
| `../PLAIN_SUMMARY.md` | Plain-language overview for general readers (zero jargon, leaks, verdict, and kill tests) |
| `LICENSE` | MIT license for code and tools (`check_refs.py`) |
| `LICENSE-DOCS.md` | CC BY 4.0 license for paper, audit, and documentation text |

## Build

```bash
cd survey/paper
python3 tools/check_refs.py            # deterministic offline checks (0 errors, 0 warnings)
python3 tools/check_refs.py --online   # requires direct network access to doi.org
pdflatex curious_manipulator_survey && bibtex curious_manipulator_survey && pdflatex curious_manipulator_survey && pdflatex curious_manipulator_survey
```

## Credits

Von Simmons (independent researcher; contact: [open an issue](https://github.com/CorelliaLab/curious_tpush/issues)) and **Gemini** (Google DeepMind), AI collaborator: code forensics, mathematical extraction, literature search, verification, reference checking, and drafting at medium reasoning effort.

Code: MIT (`LICENSE`). Paper, audit, and text: CC BY 4.0 (`LICENSE-DOCS.md`). `check_refs.py` is adapted from `slugbot` / `five_fields` (MIT, same authors).

# Open Perspective Template v3 (`OPEN_PERSPECTIVE_TEMPLATE.md`)

*A reusable specification for building **progressive-depth, interactive Open Perspective research artifact pages**. Version 3 adopts the **Warm Archival Survey** visual design and three-layer depth architecture (`01 / Surface`, `02 / Verification`, `03 / Formalism`) while carrying forward all scientific, epistemic, reproducibility, agent-readability, media, and attribution standards established in v1–v2 ([Five Fields in 2D](https://corellialab.github.io/five_fields/), [Slugbot](https://github.com/CorelliaLab/slugbot/blob/main/PERSPECTIVE_TEMPLATE.md), and [Curious Manipulation in 2D](https://corellialab.github.io/curious_tpush/)).*

**For agents: read this entire file before you start, and follow it.**

---

## 0. Carry This Template Forward (Required)

Every new Open Perspective must ship with this template so the next project—or another coding agent—can build and extend the format consistently:

1. Copy **this file** (`OPEN_PERSPECTIVE_TEMPLATE.md`) into the root of the new repository, unchanged except for adding an entry under **Changes to the template** at the bottom if you improve the format.
2. Include the text-version builder (`tools/page_to_md.py`), the GitHub Pages workflow (`.github/workflows/pages.yml`), and both licence files (`LICENSE` for code, `LICENSE-DOCS.md` for prose/figures/media).
3. If you archive an older skin or frontend, place it in `archive/` (e.g., `archive/v2_perspective/`) with its corresponding archived template file intact.
4. Link to `OPEN_PERSPECTIVE_TEMPLATE.md` in the page colophon footer and `README.md`.

---

## 1. Core Philosophy, Epistemic Framing & Progressive Depth

An **Open Perspective** shares an early research idea as a runnable, inspectable package that another person—or their AI agent—can poke, verify, fork, or refute. It is **not** a polished preprint and makes no exaggerated claims of novelty.

### Guiding Principles
- **Honest epistemic framing ("evaluate it for yourself"):** Multi-field and AI-assisted codebases can hide subtle bugs or interactions. Frame the work as **what we intended to build and test**—never as settled truth—and place every automated leak guard, negative result, kill test, and raw output in plain sight.
- **Plain language on the surface; full density where it belongs:** Lead with clear, jargon-free sentences on `01 / Surface`, defining technical terms in brackets on first use (e.g., *"keep learning while they work (online learning)"*). Reserve equations, statistical tables, and literature lineage for `03 / Formalism` and any companion PDF paper.
- **The live simulation is the evidence:** Whenever possible, let readers interact directly with the **real shared model** (`sim.js` / `*_model.js`) rather than a mocked toy animation.
- **Honest results:** Pre-register pass (*whiff*) and fail (*kill*) criteria before running held-out seeds. Report killed hypotheses and neutral modules as plainly as wins.
- **Zero-build page shell:** All page layout, Tailwind styling config, custom CSS, and UI wiring live inside one self-contained `index.html` with no bundler or build step.

### Three-Layer Progressive Depth Architecture

Visitors land on a calm, visual, interactive surface and can switch depths without losing context via the sticky top bar or desktop right-margin scrubber:

| Depth | Label | Purpose | Target Audience |
| :--- | :--- | :--- | :--- |
| **01** | `01 / Surface` | **Visual abstract:** epistemic framing, chapter-synced narrated summary video, 4 clickable behavior/finding cards (with optional toggleable GIF previews), and a live interactive "Feel-It" sandbox. | Everyone (first 60 seconds) |
| **02** | `02 / Verification` | **Technical rigor ("Did it cheat?"):** falsifiable kill-gate ledger (including at least one honest `KILLED` dead end), static leak & generalization audits, links to full-screen labs, and honest discussion (*What we learned* / *What would come next*). | Skeptical reviewers & engineers |
| **03** | `03 / Formalism` | **Academic specification:** white-box pipeline & control block diagram, formal objective equation (every symbol defined), 95%-CI evaluation & ablation tables with data-rendered figures, plain-language glossary, literature lineage, verified references with read-status tags, PDF link, and one-click BibTeX. | Researchers & replicators |

---

## 2. Visual Design System (Warm Archival Survey)

### Palette (Light & Warm Archival Dark via CSS RGB Tokens)
Bind Tailwind color tokens to CSS RGB custom properties (`rgb(var(--c-...) / <alpha-value>)`) so opacity modifiers (`/60`, `/45`, `/[0.08]`) automatically switch between Light Warm Linen and Warm Archival Dark without duplicating utility classes:

| Token | Light (`:root`) | Dark (`html[data-theme="dark"]`) | Role |
| :--- | :--- | :--- | :--- |
| `linen` | `#F6F1E7` (`246 241 231`) | `#181512` (`24 21 18`) | Page background |
| `linenCard` | `#FDFBF7` (`253 251 247`) | `#211D19` (`33 29 25`) | Elevated card / canvas ground |
| `linenAlt` | `#EFE8DA` (`239 232 218`) | `#2B2520` (`43 37 32`) | Secondary bands, table headers, active pills |
| `sand` | `#E3D9C6` (`227 217 198`) | `#3B332B` (`59 51 43`) | Hairline borders & dividers |
| `espresso` | `#26211B` (`38 33 27`) | `#F2ECE1` (`242 236 225`) | Primary ink, active nav pills, primary CTAs |
| `umber` | `#6E655A` (`110 101 90`) | `#BDB2A3` (`189 178 163`) | Body copy & secondary labels |
| `umberFaint` | `#9B8F80` (`155 143 128`) | `#8D8274` (`141 130 116`) | Metadata dividers, crosshairs, muted captions |
| `terracotta` | `#C8643B` (`200 100 59`) | `#E27C54` (`226 124 84`) | Primary accent, active chapter, killed gates |
| `ochre` | `#B58438` (`181 132 56`) | `#D9A959` (`217 169 89`) | Secondary accent, fine alignment / formalism |
| `sage` | `#4D7A62` (`77 122 98`) | `#70A98A` (`112 169 138`) | Positive status (`PASSED`), goal states |

*Light/Dark Mode rules:*
- Run a tiny synchronous `<head>` script before paint that reads `localStorage.getItem('op-theme')` (falling back to `prefers-color-scheme: dark`) and sets `document.documentElement.dataset.theme = 'dark' | 'light'` (zero flash of wrong theme).
- Place the signature **12×12 pixel-art Moon/Sun toggle button** (`#btn-theme-toggle`, carried forward from *Five Fields in 2D*) right next to the depth pills in the sticky top header.
- Keep video letterboxes explicitly dark (`bg-[#161310]`) in both themes, read `dataset.theme === 'dark'` live inside interactive canvas `render()` loops, and add `html[data-theme="dark"]` rules for inline SVG diagrams so every chart, block, and canvas reads cleanly in both modes.

### Typography (Google Fonts with graceful system fallbacks)
- **Display / Headings (`font-serif`)**: `'Newsreader', Georgia, serif` (400, 500, italic)
- **Body / UI (`font-sans`)**: `'Plus Jakarta Sans', system-ui, sans-serif` (400, 500, 600)
- **Metadata / Telemetry / Code (`font-mono`)**: `'JetBrains Mono', ui-monospace, monospace` (400, 500)

### Signature Surface Treatments
- **`.survey-grid`**: 32 px × 32 px faint coordinate grid (`rgba(38, 33, 27, 0.04)` light / `rgba(242, 236, 225, 0.045)` dark) for interactive canvases.
- **`.crosshair-box`**: Subtle monospace `+` registration ticks at top-left (`top: -6px; left: -4px`) and bottom-right (`bottom: -6px; right: -4px`) on major media and instrument containers.
- **`.layer-section`**: Gentle `0.26s ease-out` fade-and-slide (`translateY(6px) -> 0`) when switching depths.

---

## 3. Page Shell & Navigation

1. **Sticky Top Header (`<header>`)**:
   - Left: `{{AUTHORS_OR_LAB}} // {{ARCHIVE_ID}}` (e.g., `V. SIMMONS & GEMINI // ARCHIVE 04`).
   - Right: Three depth pill buttons (`01 / Surface`, `02 / Verification`, `03 / Formalism`) using `data-depth-target="surface|verification|formalism"`, followed by the compact circular **pixel-art Moon/Sun light/dark toggle** (`#btn-theme-toggle`).
2. **Desktop Right-Margin Depth Scrubber (`<aside class="hidden xl:flex">`)**:
   - Fixed vertical rail on the right edge mirroring the 3 depths with animated tick widths (`w-4 h-[1.5px]` active vs. `w-2 h-[1px]` inactive).
3. **Shared Hero Header (Persistent above all 3 depths)**:
   - Coordinate line: `{{FULL_DATE}} • ARTIFACT: {{ARTIFACT_SLUG}} / DEPTH 0X // {{DEPTH_SUBTITLE}}` (updates dynamically on depth switch).
   - `<h1>` Title + 1-sentence driving **plain-language question** (matching `<title>`).
   - **Direct Resource Pills** (3–5 crisp rounded pills fitting cleanly on one desktop row):
     - `Paper` (`PDF ↗`) → companion PDF (`target="_blank" rel="noopener noreferrer"`).
     - `{{ORG}}/{{REPO}}` → GitHub repo link.
     - `Live Lab ({{SIM_LABEL}})` → full-screen interactive technical lab.
     - Optional: `Survey`, `Agent Text (MD ↗)`.
   - *Keep technical kill-test jargon out of the shared hero*—put the kill-gate status line at the top of `02 / Verification` so general visitors landing on `01 / Surface` are not met with unexplained terms like `K4 KILLED`.
4. **Deep-Linking via URL Hash**:
   - Support `#surface`, `#verification`, `#formalism` (plus any section anchor like `#k4` or `#video`) so links from `README.md`, papers, or issues open the right depth automatically.
5. **Colophon Footer (`<footer>`)**:
   - Authors & AI collaborator role/model, full release date, GitHub Issues contact link, MIT (`LICENSE`) + CC BY 4.0 (`LICENSE-DOCS.md`), link to `PERSPECTIVE.md` ("Text version for AI agents"), link to `OPEN_PERSPECTIVE_TEMPLATE.md`, and link to archived earlier skins if present.

---

## 4. Section-by-Section Blueprint & Swap-In Guide

### Depth 01: `01 / Surface` (`#layer-surface`)

1. **Compact Epistemic Note**:
   - A warm `bg-linenAlt/55 border border-sand` callout stating plainly that the work is presented as *what we intended to build and test — evaluate it for yourself*, alongside a concise 3–4 sentence **In Short** summary.
2. **Top Hero Summary Video Module (`#summary-video-section`)**:
   - **Metadata Bar**: Terracotta dot + `SUMMARY // {{VIDEO_SUBTITLE}}` on the left; dynamic `#reel-chapter-badge` + link to `site/media ↗` on the right.
   - **HTML5 `<video id="summaryVideo">`**:
     - `controls playsinline preload="metadata" poster="site/media/poster.jpg"`
     - Provide relative `site/media/<name>.mp4` (and optional raw GitHub fallback `<source>`) plus a synced English `<track kind="captions" src="site/media/<name>.vtt" srclang="en" label="English" default>`.
     - Include `#video-error-banner` (hidden by default) shown only if all sources fail, linking to the repo's media folder.
   - **4 Always-Visible Chapter Jump Buttons**:
     - Grid (`grid-cols-2 sm:grid-cols-4`) directly below the video with `data-video-chap="0..3"` and `id="chap-pill-0..3"`.
     - Clicking seeks `summaryVideo.currentTime` to `VIDEO_CHAPTERS[idx].start` and plays; native `timeupdate` keeps the active pill and header badge in sync.
3. **4-Card Breakdown ("What Emerged...")**:
   - 2×2 grid (`grid-cols-1 sm:grid-cols-2`) explaining the 4 key behaviors/findings in plain language.
   - Each card has `data-card-chap="0..3"`, `role="button"`, `tabindex="0"`, and a subtle `MM:SS • Jump to video ↗` cue; clicking or pressing `Enter`/`Space` smoothly scrolls to `#summary-video-section` and seeks to that chapter.
   - *Looping Behavior GIF Previews:* When the project ships 4 looping behavior GIFs (Section 8), embed each GIF uncropped (`w-full h-auto block`) at the top of its matching clickable card.
4. **Interactive "Feel-It" Sandbox (`#sandbox-wrapper`)**:
   - **Header**: Title + 1-sentence instruction + **3–4 compact controls max** (e.g., `Trigger Gust / Nudge`, `Touch-Only / Blindfold Toggle`, `Shape Toggle`, `Reset`).
   - **Honest Warm-Start Rule (for online learners):** If an online-learning agent spends its first several seconds calibrating or wandering before discovering the goal, honestly fast-forward the real engine on init through its initial coaching/first 1–2 solves (disclosing this in the caption and linking the full lab for `t = 0` blank-slate runs) so visitors immediately see purposeful behavior instead of assuming the demo is broken.
   - **Canvas (`#sandboxCanvas`)**: Wrapped in `.crosshair-box` + `.survey-grid` with `data-src="..."` naming its source files for `PERSPECTIVE.md`. Must support mouse and touch (`touch-action: none`).
   - **Floating Status Pill**: Top-left micro-note showing the live regime/mode (and a clear `REAL ENGINE` or `ILLUSTRATIVE SANDBOX` badge—see Section 5).
   - **Minimal Telemetry Footer**: 2–4 live metrics on the left + 1-line interaction hint on the right.
5. **Bottom Transition Card**:
   - Warm `bg-linenAlt/45` card introducing `02 / Verification` ("Did it cheat?...") with direct buttons to `02 / Verification →` and `03 / Formalism →`.

---

### Depth 02: `02 / Verification` (`#layer-verification`)

1. **Header**: Title (`Did it cheat? Kill criteria, audits & dead ends`), 2-sentence framing on instrumental rigor and pre-registration, the compact **kill-test status summary line** (e.g., `516 HELD-OUT RUNS (K1–K5) • K1, K2 & K3 PASSED • K4 KILLED • K5 AUDITED`), and a primary CTA button to the full-screen technical sim or evaluation suite.
2. **Kill-Gate Ledger (`grid-cols-1 md:grid-cols-2`)**:
   - Document every pre-registered kill test (K1..KN):
     - **Passed / Verified gates (`PASSED` / `VERIFIED` in `text-sage`)**: `bg-linenCard border-sand` cards showing the hypothesis, pre-registered rule, and 2 monospace proof metrics (with 95% CIs or exact counts) in the card footer.
     - **Killed dead-end gates (`KILLED` in `text-terracotta`)**: Tinted `border-terracotta/40 bg-terracotta/[0.04]` cards explicitly documenting refuted hypotheses or archived branches. *Always include at least one honest dead end or pruned candidate if any failed.*
     - **Audited / Mixed gates (`AUDITED` in `text-ochre`)**: Clearly separate load-bearing pillars from statistically neutral prune candidates.
3. **Static Leak, Oracle & Generalization Audit Box**:
   - Structured `AUDIT 01 // ...`, `AUDIT 02 // ...` rows detailing excised simulator leaks, automated static token guards, seed isolation (tuning vs. held-out), and explicit remaining assumptions (what the simulator *cannot* prove).
4. **Full-Screen Interactive Labs & Exploratory Archive**:
   - Compact 2×2 card grid linking to the full-screen live labs (`K2-thru-K5/`, `K2_pymunk_port/`, `K1_leak_excision/`, frozen `demos/`). **Never nest `<a>` inside `<a>`.**
5. **Honest Discussion ("What We Learned" & "What Would Come Next")**:
   - Concise synthesis of what held up, what failed, how far to trust the numbers (clearly framed as a discussion, not a final verdict), plus numbered open questions explicitly marked *not run, not approved*.
6. **Layer Navigation Footer**: `← 01 / Surface` and `03 / Formalism →`.

---

### Depth 03: `03 / Formalism` (`#layer-formalism`)

1. **Header**: Title, 1-sentence summary, and two action buttons: `Read Paper (PDF) ↗` and `Copy BibTeX & Spec` (`#btn-copy-bib`).
2. **White-Box Architecture Card & Control Block Diagram**:
   - 4-column (`lg:grid-cols-4`) pipeline breakdown (`01 // ...` through `04 // ...` with the final action/output stage styled in inverted `bg-espresso text-linenCard`).
   - **Formal Objective / Update Block**: Monospace formula box (`bg-linenAlt`) with **every symbol defined** right below it.
   - **Textbook Inline SVG Block Diagram (optional, recommended for multi-module controllers)**: Clean rounded boxes colored in archival tones, labeled signal arrows, dashed agent boundary, kill-test tags on each block, plus a hidden `<div class="md-only">` text description so `PERSPECTIVE.md` captures every block and arrow.
3. **Evaluation & Ablation Tables + Data-Rendered Figures**:
   - Header bar stating exact held-out seed range, run count, and runner/JSON path (`benchmark_results.json`).
   - Clean monospace tables reporting 95% *t*-confidence intervals and paired differences (`Full − Arm ± 95% CI`). Highlight proven load-bearing rows in `bg-sage/[0.08]` and killed/pruned rows in `text-terracotta`.
   - Embed data-rendered PNG figures (`site/figures/*.png`) directly generated by scripts in `tools/` (never hand-edited numbers) with `<div class="md-only">` summaries.
4. **Plain-Language Cross-Disciplinary Glossary**:
   - Compact table translating every key term into everyday words—always including **whiff**, **kill** (noting it is not *"skill"*), **seed**, and **oracle / leak**.
5. **Literature Lineage, Novelty Check, References & Citation**:
   - **Lineage & Novelty Check card**: Plainly state what prior work the project descends from and explicitly note which mechanisms are classic rather than novel.
   - **BibTeX card**: `<pre id="bibtex-source">` wired to the `Copy BibTeX & Spec` button.
   - **Verified References list**: Numbered list with DOIs/URLs and read-status tags (`[full]`, `[partial]`, `[abstract]`, `[survey]`, `[memory]`, `[direct predecessor]`). Zero invented entries.
6. **Layer Navigation Footer**: `← 02 / Verification` and `01 / Surface ↑`.

---

## 5. Shared Engine & Simulation Rules

- **Prefer the real shared UMD model:** If the project has a JS/WASM model (`sim.js` or `*_model.js` using UMD `module.exports` / `window.X`), load that **exact** script in `index.html` so the `01 / Surface` interactive sandbox runs the identical controller and physics verified by the Node benchmark runner.
- **Explicitly label illustrative sandboxes:** If the real backend is Python/C-only and cannot run in the browser, you may build a lightweight 60 FPS toy sandbox on `01 / Surface`, **provided** it carries a visible badge/caption saying `ILLUSTRATIVE SANDBOX` and links directly to the real verification code or recorded replays.
- **Performance & lifecycle:** Pause or skip `requestAnimationFrame` work whenever `activeDepth !== 'surface'` (or when off-screen). Size canvases cleanly to `devicePixelRatio` on init, on `window.resize`, and via `requestAnimationFrame` whenever switching back to `surface`.
- **No hidden schedules:** Use seeded PRNGs and randomized regime schedules for all evaluation metrics so an agent cannot memorize fixed switch timings.

---

## 6. Pre-Registration & Honest Reporting

1. **Write rules first:** Commit each test's question, arms, metrics, whiff (pass) rule, and kill rule before running held-out seeds.
2. **Strict seed isolation:** Tuning seeds and held-out evaluation seeds must never overlap. Freeze code and hyperparameters in a commit before running held-out seeds, and name the runner and JSON output on the page.
3. **Equal tuning budget & strong baselines:** Tune baselines with the same rigor as the proposed method; include an oracle upper bound when helpful.
4. **Statistical intervals:** Report 95% *t*-intervals over seeds and paired differences. Claim a lift only when the 95% CI excludes zero.
5. **Label exploratory numbers:** Mark any post-hoc or non-pre-registered metric as *"exploratory, not pre-registered"*.
6. **Zero invented facts:** Every number on the page must trace to a runner script and JSON file in the repo. Use `TODO(author)` for missing human-only details; never fabricate metrics, dates, affiliations, or citations.
7. **Honest novelty double-check:** Explicitly acknowledge prior literature when components are classic rather than new.

---

## 7. Text Version for AI Agents (`PERSPECTIVE.md`, Required)

A browser page with interactive canvases and hidden depth tabs is awkward for AI agents and terminal readers. Every Open Perspective **must** ship `PERSPECTIVE.md` at the repository root—auto-generated from `index.html`, never written by hand.

- **Regenerate after every edit to `index.html`:** Run `python3 tools/page_to_md.py` (standard library only) and verify with `python3 tools/page_to_md.py --check`.
- **Required HTML markup for complete extraction:**
  - `<meta name="op:site" content="https://...">` and `<meta name="op:repo" content="https://...">` in `<head>`.
  - `data-src="path/to/sim.js ..."` on every interactive sandbox/simulation container so `PERSPECTIVE.md` emits a link to the live page and source files.
  - `<div class="md-only">` next to every SVG diagram or data figure describing its blocks, arrows, or key numbers in plain text (hidden on screen via CSS, preserved in `PERSPECTIVE.md`).
- **v3 multi-depth requirement:** `tools/page_to_md.py` **must** traverse all three depth sections (`#layer-surface`, `#layer-verification`, `#layer-formalism`) even though two carry `class="hidden"` in the browser DOM, outputting structured Markdown headings for all three depths, all kill-gate cards, all tables, all glossary rows, all references, and the BibTeX block.
- Link `PERSPECTIVE.md` from both the page footer and the top of `README.md` ("AI agents, start here").

---

## 8. Narrated Walkthrough Videos, Clean Voiceover & Looping Behavior GIFs (Optional)

An Open Perspective can pair `01 / Surface` with a calm, ~2–3 minute narrated video (`#summary-video-section`) plus 4 short looping GIFs of standout agent behaviors (used in the 4-card breakdown and near the top of `README.md`).

### Visual & Editorial Style (Disney Research / ETH Zürich pattern)
- **Audio-first timeline locking:** Synthesize every spoken segment *first*, measure its exact duration, and size each scene from those durations plus natural pauses (`0.5–0.8 s` between sentences, `1.8 s` for quiet chapter title cards). Never rush narration to fit fixed clip lengths.
- **Calm, measured voiceover:** Use a warm, steady neural voice slightly slowed down (e.g., `edge-tts` `en-US-BrianNeural` at `--rate="-6%"`, with ~1 s polite pause + retry backoff between calls). State kills, neutral ablations, and caveats as calmly and plainly as passes.
- **Uncluttered motion & dense trails:** Capture states at `2×–3×` real time with dense ring-buffer trails (every 2–3 ticks) so curves stay smooth. Separate acts with clean chapter divider cards and crisp side-by-side labels.
- **Web-streamable MP4 + captions:** Encode as `1280×720` @ `30 FPS` `H.264` (`yuv420p`, `crf 22–23`) + `48 kHz` stereo `AAC` (`128 kbps`) with `movflags=+faststart`, a crisp `poster.jpg`, and synced English WebVTT captions (`<track kind="captions" ... default>`).

### Ensuring Clean, Pop-Free Voiceover Audio (Critical PyAV / FFmpeg Checklist)
When assembling narrated videos programmatically with `PyAV` (`av`) and `Pillow`, one FFmpeg memory-alignment quirk will corrupt the voiceover if overlooked:

1. **Slice resampled PCM planes to exact byte counts (`[: out_f.samples * 2]`).** FFmpeg aligns audio buffers to SIMD boundaries, so `bytes(out_f.planes[0])` is often longer than `out_f.samples * bytes_per_sample` (e.g., 128 trailing zero bytes per 24 ms MP3 frame). Appending the un-sliced buffer injects ~40 short silence dropouts per second—making the narrator sound like they are speaking through a spinning fan. Always slice strictly to `bytes(out_f.planes[0])[: out_f.samples * 2]` (for `s16` mono).
2. **Apply 5 ms anti-pop micro-fades on every clip.** Linearly ramp the first and last `240` samples (5 ms at 48 kHz) of each synthesized segment from/to zero so joins never click.
3. **Feed exact `frame_size` chunks into AAC.** Pad the master PCM buffer with trailing silence to a multiple of `astream.codec_context.frame_size` (`1024` samples), increment `af.pts` cleanly by `chunk_samples`, and zero-pad only if `af.planes[0].buffer_size > len(chunk)`.
4. **Run a post-encode audio continuity audit before shipping.** Decode the final `.mp4` back via `PyAV` and verify:
   - `|video_duration − audio_duration| < 0.05 s`,
   - active speech RMS energy is healthy (~65–80% of chunks active), and
   - there are **zero** periodic short zero-runs (`20–300` samples spaced every `~1024–1152` samples) during active speech.

### Looping Behavior GIFs
- Capture 4 short (4–6 s) real clips showing distinct qualitative behaviors (e.g., sweeping transport, nimble fine-alignment, touch mapping of an unseen object, recovery from an abrupt dynamics shift).
- Render at `560 px` width, `15–20 FPS`, quantized to a shared `96`-color adaptive palette (`dither=NONE`, `optimize=True`, ~1 s hold on the final frame) so each GIF stays sharp and `< 250 KB`.
- Embed them in the 4-card breakdown on `01 / Surface` (optionally toggleable) and in a 2×2 Markdown table near the top of `README.md`.

---

## 9. Engineering & Accessibility Rules

1. **Single-File Page Shell:** All HTML, Tailwind config, custom CSS, and UI JS live in `index.html` (no build step, no bundler). Loading a shared UMD engine (`<script src="K2-thru-K5/sim.js">`) and static media/figures is encouraged so simulations stay real.
2. **Centralized Video Chapter Config:** Place `VIDEO_CHAPTERS` at the very top of the page `<script>`:
   ```js
   const VIDEO_CHAPTERS = [
     { start: 0,   timeLabel: '01 // 00:00', label: '...', badge: '01 / 04 • ...' },
     { start: 23,  timeLabel: '02 // 00:23', label: '...', badge: '02 / 04 • ...' },
     { start: 81,  timeLabel: '03 // 01:21', label: '...', badge: '03 / 04 • ...' },
     { start: 118, timeLabel: '04 // 01:58', label: '...', badge: '04 / 04 • ...' }
   ];
   ```
3. **Safe Vanilla JS:**
   - Wrap scripts in `(function () { 'use strict'; ... })();`.
   - Bind listeners inside `initApp()` triggered on `DOMContentLoaded` (or immediately if `readyState !== 'loading'`).
   - Null-guard every DOM lookup (`if (!el) return;`).
   - Pause/skip `requestAnimationFrame` canvas work when `activeDepth !== 'surface'`; re-run `resizeCanvases()` via `requestAnimationFrame` when returning to `surface` and on `window.resize`.
4. **Touch, HTML Validity & Mobile Check:**
   - Add `.nav-tap` (`touch-action: manipulation`) to interactive buttons and clickable cards.
   - Give clickable `<div>` cards `role="button"`, `tabindex="0"`, and `Enter`/`Space` keyboard handlers.
   - **Never nest `<a>` inside `<a>`.**
   - Use `target="_blank" rel="noopener noreferrer"` on external links.
   - Verify **zero horizontal overflow at 390 px** mobile viewport width and **zero console errors** across all 3 depths.

---

## 10. Credit, Contact, References & Licences

- **Byline & AI credit:** Name the human author(s) and AI collaborator clearly (e.g., `Von Simmons with Gemini`). State who did what in the footer and `README.md`: the human brings direction, framing, and judgments; the AI brings implementation, harnesses, drafting, and site engineering. Include model name and role.
- **Contact:** If the author is an independent researcher, say so and make the repository's **GitHub Issues** page the contact point.
- **Full release date:** Month, day, and year in the hero metadata and colophon footer.
- **Licences:** Code under MIT (`LICENSE`); prose, figures, papers, and media under CC BY 4.0 (`LICENSE-DOCS.md`).
- **References:** Every reference must exist (verify DOIs/URLs). Tag each entry with how it was read (`[full]`, `[partial]`, `[abstract]`, `[survey]`, `[memory]`, `[direct predecessor]`).

---

## 11. Repo Layout & Workflow

```
<project>/
├── OPEN_PERSPECTIVE_TEMPLATE.md   # this file (carried forward, required)
├── PERSPECTIVE.md                 # auto-generated text version for AI agents (required)
├── README.md                      # quick links, 2×2 GIF table, kill scoreboard, repro commands
├── index.html                     # self-contained v3 progressive-depth Open Perspective page
├── LICENSE, LICENSE-DOCS.md       # MIT (code) + CC BY 4.0 (text/figures/media)
├── site/
│   ├── figures/*.png              # script-generated data figures
│   └── media/                     # narrated .mp4, .vtt captions, poster.jpg, gifs/*.gif
├── <experiment_or_sim>/           # shared UMD sim.js, full-screen lab, verify runner, JSON results
├── paper/ or survey/              # optional dense companion PDF(s), LaTeX, verified bib
├── tools/                         # page_to_md.py, figure/video/GIF generators, verification runners
├── archive/                       # optional archived earlier skins/templates (e.g. v2_perspective/)
└── .github/workflows/pages.yml    # GitHub Pages deploy on push to main
```

| Step | What the agent does | What the human does |
| :--- | :--- | :--- |
| 1. Pitch & Rules | Proposes falsifiable kill gates and evaluation protocol | Brings the question, approves rules |
| 2. Build & Verify | Implements shared UMD model, leak guards, frozen runners, held-out sweeps | Pokes live sims, questions shortcuts, steers |
| 3. Media & Paper | Renders real-trajectory video (clean PyAV audio), GIFs, figures, optional PDF | Reviews clarity, tone, and visual pacing |
| 4. v3 Page & Docs | Populates all 3 depths with 100% verified data, generates `PERSPECTIVE.md`, updates `README.md` | Checks framing, aesthetics, and honest caveats |
| 5. Release | Verifies all 3 depths, 390 px mobile, zero console errors, and green Pages deploy | Approves release |

---

## 12. Unified Agent Swap-In & Release Checklist

Before shipping a page built from this template, verify every item:

- [ ] `OPEN_PERSPECTIVE_TEMPLATE.md` is carried forward at repo root (and any archived older skin is preserved cleanly in `archive/`).
- [ ] **Zero placeholder metrics or mockup copy** remain — every number traces to a runner and JSON file in the repo, and honest epistemic framing ("what we intended to build — evaluate it for yourself") is visible on `01 / Surface`.
- [ ] `<title>`, header/footer attribution, full release date, artifact slug, and plain-question subtitle match.
- [ ] Direct resource pills link to valid **Paper (PDF)**, **Repository**, **Live Lab**, and **Agent Text (`PERSPECTIVE.md`)**.
- [ ] `VIDEO_CHAPTERS` timestamps, badges, `#chap-pill-0..3`, `[data-card-chap="0..3"]`, `<source>` URLs, `poster.jpg`, and `.vtt` captions all match and load cleanly; if newly rendered, decoded audio passed the PyAV continuity audit.
- [ ] `01 / Surface` interactive sandbox runs the **real shared UMD engine** (or is explicitly badged `ILLUSTRATIVE SANDBOX`), has 3–4 compact controls, supports mouse + touch, pauses `rAF` when off `surface`, and carries `data-src`.
- [ ] `02 / Verification` includes all kill gates (with at least one honest `KILLED` dead end or pruned candidate), static leak & generalization audits, valid non-nested lab cards, and honest *What we learned* / *What would come next* discussion.
- [ ] `03 / Formalism` includes the 4-stage white-box pipeline, formal equation with every symbol defined, inline SVG block diagram (with `.md-only` text), 95%-CI evaluation/ablation tables, data-rendered figures, plain-language glossary (*whiff*, *kill*, *seed*, *oracle*), literature lineage + novelty check, verified references with read-status tags, and working `Copy BibTeX & Spec`.
- [ ] `PERSPECTIVE.md` is regenerated via `python3 tools/page_to_md.py` (`--check` passes) and captures all 3 depth layers (`#layer-surface`, `#layer-verification`, `#layer-formalism`).
- [ ] Light/dark mode toggle (`#btn-theme-toggle`) works cleanly with zero flash of wrong theme, and the live canvas, inline SVG diagram, cards, and tables all read clearly in both light and Warm Archival Dark modes.
- [ ] Zero console errors across all 3 depths, zero horizontal overflow at 390 px mobile width, and GitHub Pages deploy is green.

---

## Changes to the Template

- **2026-12-04 (v1–v2):** First interactive Open Perspective template from *Five Fields in 2D* (Von Simmons with Claude Opus 5.5); added pixel-art light/dark toggle (`lib/theme.js`) and required auto-generated `PERSPECTIVE.md` (`tools/page_to_md.py`).
- **2026-12-06 (v2.1):** Added Disney-Research-style narrated walkthrough video guide, critical PyAV/FFmpeg clean-audio checklist (SIMD plane slicing, 5 ms anti-pop micro-fades, continuity audit), WebVTT captions, and looping behavior GIFs (from *Curious Manipulation in 2D*, Von Simmons with Gemini).
- **2026-12-07 (v3):** Adopted the **Warm Archival Survey** visual design system (`Newsreader` / `Plus Jakarta Sans` / `JetBrains Mono`, warm linen palette + Warm Archival Dark Mode via CSS RGB tokens and the carried-forward 12×12 pixel-art Moon/Sun toggle, `.survey-grid`, `.crosshair-box`) and **Three-Layer Progressive Depth Architecture** (`01 / Surface`, `02 / Verification`, `03 / Formalism`) with chapter-synced hero video, 4-card GIF breakdown, warm-started real-engine Feel-It sandbox, sticky depth bar + desktop right-margin scrubber, and one-click BibTeX—while merging and preserving all v2 scientific rigor (carry-forward rule, epistemic framing, shared UMD engine mandate, pre-registration & 95% CIs, multi-depth `PERSPECTIVE.md` extraction, cross-disciplinary glossary, verified read-status references, and clean narrated video/GIF engineering). Previous v2 spec archived at `archive/v2_perspective/OPEN_PERSPECTIVE_TEMPLATE_V2.md`.

*Template derived from Five Fields in 2D, Slugbot, and Curious Manipulation in 2D (Von Simmons with Claude Opus 5.5 and Gemini, 2026). CC BY 4.0.*

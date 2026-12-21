<p align="center">
  <img src="assets/banner.svg" alt="Day 05 · Stack Analysis Studio, tested on my real biofilm" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/tests-44%20passed-7c3aed?style=for-the-badge" alt="44 tests passed">
  <img src="https://img.shields.io/badge/real%20data-P.%20aeruginosa%20biofilm-8b5cf6?style=for-the-badge" alt="Real data: P. aeruginosa biofilm">
  <img src="https://img.shields.io/badge/full%20ND2-23%C3%97%20faster-a78bfa?style=for-the-badge" alt="Full ND2 23x faster">
  <img src="https://img.shields.io/badge/desktop%20%2B%20web-tested-c4b5fd?style=for-the-badge" alt="Desktop and web tested">
</p>

> 💜 **In one sentence:** I wrote a real test suite for my Day 03/04 app. It checks **reliability**, **accuracy** (repeated over random samples) and **run time (Big O)**. It also tests the app on **my own confocal z-stack of a *Pseudomonas aeruginosa* biofilm**, in both the **desktop** and the **web** interface.

---

## 🟣 The assignment

> Write more elaborate tests for the Day 03/04 project. One test must use a real image: my bacterial biofilm z-stack (`.nd2`). The tests should cover reliability, time complexity, and accuracy (taking randomness into account), and show clearly what was tested and what the result was. Test both the local and the web interface.

✅ Real ND2 · ✅ Reliability · ✅ Accuracy with randomness · ✅ Big O, measured · ✅ Desktop + web · ✅ Readable report

👉 **The full test report, test by test: [TEST_REPORT.md](TEST_REPORT.md)** (or open [test_report.html](test_report.html) in a browser)

---

## 🦠 My data

| | |
|:--|:--|
| **Organism** | *Pseudomonas aeruginosa* PAO1, GFP from the native **lasI** promoter (a quorum-sensing reporter) |
| **Experiment** | Overnight starter diluted to OD 0.001, biofilm grown for 24 h in a deep (15 mm) chamber |
| **File** | `OD0.001_24h_deep_001.nd2` · 433 MB · 27 slices × 2 channels (A488 + DIC) × 2048 × 2048 |
| **Voxel** | 0.5 µm (z) × 0.108 × 0.108 µm (60× oil objective, NA 1.4), read from the file |
| **Imaged** | The tallest, most structured biofilm in the sample, with the z-stack centred on its height |

The full ND2 is too large for GitHub, so it stays on my computer (`.gitignore`). The repository holds a **27 × 512 × 512 crop** of the densest region, saved as an **OME-TIFF** ([tests/data](stack_analysis_studio/tests/data/)). Fiji, Bio-Formats and BiofilmQ can read this format. A test checks that the crop is **pixel-identical** to the ND2.

> 🟪 lasI-GFP is not a constant label: it is brightest where quorum sensing is on. So "biovolume" here means the **biovolume of las-active biomass**.

---

## 🔮 What I added to the app

| | |
|:--|:--|
| 📂 **Open my own files** | `.nd2` and OME-TIFF, in the desktop app (file dialog) and on the web (upload). Voxel size comes from the file. Optional 2×2 / 4×4 binning for big stacks |
| 🧫 **Biofilm tab (COMSTAT-style)** | Biovolume, biomass per area, mean / max thickness, roughness Ra\*, coverage, surface-to-volume, and a coverage-per-slice chart. It warns when biomass reaches the edge of the stack (thickness is then a lower bound) |
| ⚡ **23× faster on big stacks** | A new way to find the watershed seeds (explained below). The whole 2048² ND2 now takes **67 s** instead of **26 minutes** |
| 🧬 **cells3d sample removed (Day 06)** | Its nuclei are about 11 µm across, five times bigger than bacteria, so the bacterial default settings cut them into pieces (38 objects instead of about 25). The app is for bacterial biofilms, so it now offers only the synthetic sample and your own files |
| 🧪 **Test suite + report** | `tests/` (44 tests, incl. the Day 06 hover-callout tests) and `run_validation.py`, which writes [TEST_REPORT.md](TEST_REPORT.md) with charts |

---

## 🧪 What was tested, and the results

| Category | What it checks | Result |
|:--|:--|:--|
| 🛡️ **Reliability** | 15 kinds of bad input, empty / constant / one-voxel / two-slice stacks, damaged and truncated files, same input → same output | ✅ All refused with a clear message, nothing crashed, results bit-for-bit repeatable |
| 🎯 **Accuracy** | Exact shapes, then **30 random synthetic biofilms × 4 noise levels** with known truth, touching objects scored with F1, voxel-size invariance | ✅ Biovolume within **±2.5 %**, Dice **0.93**, F1 **0.98–1.0** (all as mean ± 95 % CI) |
| ⏱️ **Time complexity** | Run time and memory while the stack doubles 5 times; seed-search cost vs `min_distance` | ✅ Growth exponent **1.04** (linear); memory **62 bytes / voxel** |
| 🦠 **Real data** | ND2 metadata, crop = ND2, plausibility, stability under noise, binning, settings, regression baseline | ✅ Variation **< 0.6 %** under noise; binning changes results **≤ 0.3 %** |
| 🖥️ **Interfaces** | Desktop window with napari, Flask API, and a **real Chromium browser** (Playwright), each with the biofilm + synthetic | ✅ Desktop, web and direct analysis give **identical** results |

Plus the 14 unit tests and the desktop end-to-end test from Days 03/04: ✅ all still pass.

### 🎯 Accuracy, taking randomness into account

Every synthetic biofilm is random: colony positions and sizes, single rod-shaped cells, uneven reporter brightness, blur and noise. One lucky image proves nothing, so each check runs over **30 random seeds**. It passes only if the whole **95 % confidence interval** of the error is inside the tolerance.

<p align="center"><img src="assets/accuracy.png" width="720" alt="Error vs ground truth at four noise levels"></p>

What this shows honestly:
- **Biovolume is accurate**, within about 2 %, even in very noisy images.
- **Thickness is about 7 % too high**, because blur along z makes colonies look taller.
- **Coverage is about 19 % too low**: dim single cells and the thin edges of colonies fall below the Otsu threshold.

### 🦠 Results for my biofilm

| | Crop (densest 55 × 55 µm, full resolution) | Whole field (222 × 222 µm, 4×4 binned) |
|:--|--:|--:|
| Biovolume | 12 222 µm³ | 119 600 µm³ |
| Biomass per area | 3.97 µm³/µm² | 2.43 µm³/µm² |
| Mean thickness (all / covered columns) | 4.03 / 6.24 µm | 2.50 µm |
| Max thickness | 13.5 µm ⚠️ = whole stack | 13.5 µm ⚠️ |
| Roughness Ra\* | 1.02 | 1.24 |
| Coverage | 64.6 % | 46.2 % |
| Run time | 2.8 s | 4.8 s (full resolution: 67 s) |

⚠️ Biomass reaches the top and bottom slices because the stack was centred on the biofilm. So thickness values are **lower bounds**, and the app says so.

🟪 Choosing **Li instead of Otsu** changes biovolume by **+37 %**, while smoothing changes it by only ±2 %. So samples must always be compared **with the same settings**.

### 🧬 Training data (desktop and web)

| Sample | Objects | Mean volume | Notes |
|:--|--:|--:|:--|
| Synthetic blobs | 20 | 93.2 µm³ | 22 blobs generated; overlapping blobs can merge into one |

---

## ⏱️ Big O: how long does it take?

**N** = number of voxels (z · y · x), **F** = voxels in the watershed-seed footprint.

| Step | Big O | Why |
|:--|:--|:--|
| Read the stack, z-profile, Otsu threshold | O(N) | Each voxel is looked at a fixed number of times |
| Gaussian smoothing | O(N · σ) | Three 1-D passes, each as wide as the blur |
| Labelling, size filter, distance transform | O(N) | Linear-time algorithms |
| **Watershed** | **O(N log N)** | Floods from the seeds using a priority queue |
| **Seed search, Day 04** | **O(N · F)** | Checks every footprint voxel for every voxel. F ∝ (min_distance ÷ voxel size)³ |
| **Seed search, Day 05** | **O(N)** | A box-shaped maximum filter splits into three 1-D passes that don't depend on the window size |
| Biofilm metrics | O(N) | One pass over the columns |
| Object statistics | ≈ O(N) | Each object only looks at its own bounding box |
| **Memory** | **O(N)** | About 62 bytes per voxel (several full-size copies) |

**So the whole analysis is O(N log N). In practice it is close to linear, because log N barely changes.**

<p align="center"><img src="assets/scaling.png" width="720" alt="Run time vs stack size on log-log axes"></p>

Measured: the slope on the log-log plot is **1.04** for the whole analysis and **1.16** for the watershed, the N log N step. Every other step is about 1.0.

**Why Day 04 took 26 minutes on my ND2:** the seed-search footprint is 2 µm across, measured *in pixels*. My pixels are 0.108 µm, so the footprint held about 6 400 voxels for each of 113 million voxels. Shrinking the pixels 4× makes N 16× larger **and** F 16× larger, so the time grows about 256×. I measured 211×.

<p align="center"><img src="assets/seed_search.png" width="720" alt="Seed search time vs min_distance"></p>

| Whole ND2, 113 M voxels | Day 04 | Day 05 |
|:--|--:|--:|
| Analysis time | 1 551 s (26 min) | **67 s** |
| Peak memory | 7.1 GB | 6.7 GB (predicted by the test: 7.0 GB) |

The trade-off: with **30 % overlapping** objects, the fast method merges a few more pairs (F1 0.979 vs 0.992). At 0–15 % overlap both are perfect. The old method is still available in the settings ("Watershed seeds: Exact").

---

## 🔬 How similar tools test themselves (ideas I used)

| Tool | How they test | What I took from it |
|:--|:--|:--|
| **BoneJ** (ImageJ/Fiji) | Phantoms with exact answers: spheres, plates, rods | Exact-shape tests for COMSTAT and object volume / area |
| **scikit-image** | Unit tests of `regionprops`, `marching_cubes` on analytic shapes | Sphere volume / surface tests |
| **COMSTAT** (Heydorn et al. 2000) | The standard definitions of biofilm structure | Biovolume, thickness, roughness, coverage |
| **BiofilmQ** (Hartmann et al. 2021) | Validated on synthetic and hand-annotated biofilms | Synthetic biofilm phantoms with known truth |
| **Cell Tracking Challenge** | SEG / DET scores, F1 after matching objects | F1 for counting touching objects |
| **CytoPacq-style simulation** | Simulated microscopy: PSF blur, noise | Blur + noise + depth dimming in my phantoms |
| **napari plugins** | `pytest-qt` with a real viewer: check layers, `scale`, colours | Desktop test checks the napari layer scale in µm and the colour |
| **Fiji / Bio-Formats** | Read metadata from the original file | ND2 voxel size and channels tested; crop saved as OME-TIFF |

---

## 🐞 Bugs the tests found (and I fixed)

- 🟪 **The Day 04 desktop test wrote into my real app preferences.** `QSettings(org, app)` ignores the test's temporary folder on macOS. Fixed with a separate settings file for tests.
- 🟪 **The Markdown report could not be exported for an opened file.** It only accepted the built-in sample names.
- 🟪 **A damaged upload showed the server's temporary path** in the error message. It now names only the user's file.
- 🟪 **The size-limit error always said "2 GB"**, whatever the real limit was.

---

## 🚀 Run it

```bash
cd day05_tests
python -m venv .venv && source .venv/bin/activate
pip install -r stack_analysis_studio/requirements-test.txt
python -m playwright install chromium          # only for the browser tests
cd stack_analysis_studio
python run_validation.py                       # all tests + TEST_REPORT.md (≈ 4 min)
```

<details>
<summary>💜 <b>More ways to run</b></summary>

```bash
python run_validation.py --full                 # also analyse the whole ND2 at full resolution
python -m pytest tests/test_accuracy.py -v      # one group of tests
python -m pytest tests -m "not browser and not desktop"   # skip the window and browser tests
BIOFILM_ND2=/path/to/file.nd2 python -m pytest tests      # use an ND2 stored elsewhere
python web_app.py        # web app → http://127.0.0.1:5000, then "Open file"
python run_app.py        # desktop app → "Open .nd2 / OME-TIFF…"
```

The tests that need the original ND2 are **skipped** (with a message) on computers that don't have it. The crop always runs.
</details>

---

## 🧠 My train of thought: the prompts I gave

<table>
<tr><td>1️⃣</td><td><i>"For the assignment of days 03 and 04 we need to make more elaborate tests, which will be assignment folder day 05. One of the tests should include a real image of my bacteria biofilm z-stack as an nd2 file. Tests should cover reliability, time complexity assessment, accuracy (with account to randomness) and be clear to the user of the app what was tested and what the result is. Add a suggestion for tests that were made for similar napari and ImageJ image analysis of z-stacks. The tests should cover the local interface and the web interface. First let's decide strategically for day 05 and then execute, so please ask me the strategic decision questions. Let's also discuss calculation time (the Big O, because I'm sure in class I'll be asked about it)."</i><br><sub>→ Claude asked 7 strategy questions. I chose: add ND2 import to the app, commit a crop, synthetic truth + consistency for real data, a generated report, a real browser, copy Day 04.</sub></td></tr>
<tr><td>2️⃣</td><td><i>"I've copied my experimental result to the day 05 folder. See that you can locate the nd2 file and that it opens with the program we've made."</i><br><sub>→ It opened. The full-resolution analysis took 26 minutes, the starting point for the Big-O story.</sub></td></tr>
<tr><td>3️⃣</td><td><i>"So what else needs to be prepared for the code writing?"</i></td></tr>
<tr><td>4️⃣</td><td><i>"1. What should be measured? Biofilm-level (COMSTAT-style). 2. It is Pseudomonas aeruginosa PAO1 with GFP from the native lasI promoter… 3. Put the slice you suggested into git as a BiofilmQ-compatible file… 5. Cropping and binning sound like an appropriate solution. 6. I ran napari through my Anaconda… 7. Yes, a README explaining the day's solution, the Big-O assessment and the test results for my real experiment and my training data, all working locally and in the web interface."</i></td></tr>
<tr><td>5️⃣</td><td><i>"Fix the cells3d with the fallback in the app. 'Deep' means the chamber in which the biofilm was grown was deep (15 mm). Slice 0 is not the glass: we centred around the middle of the biofilm height and used the z-stack to image along its height. It's the highest and most structured biofilm seen in the sample."</i><br><sub>→ So thickness is measured from the first slice with biomass, and the app warns when it may be cut off.</sub></td></tr>
<tr><td>6️⃣</td><td><i>"Now make me the summary for the assignment, like in day 04: a human-readable README, with colour and a purple touch… present the main prompts… and how many tokens and how much time each task needed."</i></td></tr>
</table>

<sub>Prompts lightly edited for typos.</sub>

### ⏳ Time and tokens per task

Measured from the Claude Code session log on 22 Nov 2026. **Time** = how long Claude worked on each prompt, not counting my thinking time. **Tokens written** = code and text Claude produced. **Tokens read** = what Claude read, mostly the conversation re-read from cache at each step.

| # | Task | ⏱️ Time | ✍️ Tokens written | 📖 Tokens read | Steps |
|:--|:--|--:|--:|--:|--:|
| 1️⃣ | Strategy questions + Big-O discussion | 9 min | 10 095 | 0.44 M | 8 |
| 2️⃣ | Find the ND2 and open it (incl. the 26-min full-resolution run) | 12 min | 8 078 | 0.92 M | 12 |
| 3️⃣ | List what is still needed | 12 min | 3 851 | 0.36 M | 4 |
| 4️⃣ | My answers → environment, `.gitignore` | 2 min | 9 184 | 0.81 M | 8 |
| 5️⃣ | **Build:** ND2/OME-TIFF import, COMSTAT, speed-up, both UIs, 40 tests | 24 min | 89 342 | 8.67 M | 51 |
| 6️⃣ | Test report, charts and this README | ≈ 15 min | ≈ 35 000 | ≈ 6 M | ≈ 25 |
| | **Total** | **≈ 1 h 15 min** | **≈ 156 000** | **≈ 17 M** | |

<sub>Row 6 was still running while this was written, so it is an estimate. The exact session total is shown by <code>/cost</code> in Claude Code.</sub>

---

## ⚠️ Good to know

- These are **estimates from classical image analysis**: no deconvolution, and a global threshold. The accuracy tests show the size of the errors.
- **Compare samples with the same settings.** The threshold method alone changes biovolume by about 37 %.
- The full-resolution ND2 needs about **7 GB of RAM**. Use 2×2 binning: it is 4× faster and the results stay within 0.3 %.
- The real-data baseline ([biofilm_crop_baseline.json](stack_analysis_studio/tests/data/biofilm_crop_baseline.json)) catches any future change to the numbers.

---

## 📚 More

- 📊 Every test with its numbers: [TEST_REPORT.md](TEST_REPORT.md)
- 🧪 The tests: [stack_analysis_studio/tests/](stack_analysis_studio/tests/)
- 🌐 Day 04 (web app): [../day04_website_interface](../day04_website_interface/) · 🧬 Day 03 (desktop app): [../day03_initial_design](../day03_initial_design/)

<p align="center"><sub>💜 Built with Claude (Opus 5.5) in VS Code. I made the scientific and design decisions; Claude wrote and tested the code.</sub></p>

# Day 05 – Class presentation: testing Stack Analysis Studio on my real biofilm

**10 minutes.** Each part follows one point from the instructions.
**Say** = what to say (in your own words). **Show** = what to open on screen.

| Part | Time |
|:--|--:|
| 1. What it is and my data | 1 min |
| 2. Live demo | 2 min |
| 3. How I wrote it (AI, VS Code, git, GitHub) | 1.5 min |
| 4. How the code works | 2 min |
| 5. The tests | 2 min |
| 6. My choices + Big O | 1.5 min |

---

## 0. Before you share your screen (15 minutes before)

**Privacy**
- [ ] Turn on **Do Not Disturb / Focus** on the Mac (stops WhatsApp, Mail, Calendar and Teams popups).
- [ ] Quit Mail, WhatsApp, Slack, Zotero, and any browser tabs that are private.
- [ ] **Don't open Finder in your home folder** and don't run `ls ~`. It shows unrelated lab files (qPCR exports, structure files).
- [ ] `git log` shows your e-mail address. On screen, only use **`git log --oneline`**.
- [ ] In VS Code, close every tab you don't need. Keep these open, in this order:
  1. `day05_tests/README.md` (Markdown preview: right-click the tab → *Open Preview*)
  2. `stack_analysis.py`
  3. `analysis_service.py`
  4. `web_app.py`
  5. `tests/phantoms.py`
  6. `tests/test_accuracy.py`
- [ ] Share **one window** if you can (the browser or VS Code), not the whole screen.

**Prepare the demo** (so nothing is slow or surprising live)
- [ ] Terminal 1 (start the web app):
  ```bash
  cd "day05_tests/stack_analysis_studio" && source ../.venv/bin/activate
  python web_app.py
  ```
- [ ] Open http://127.0.0.1:5000 in the browser.
- [ ] Terminal 2: `cd day05_tests/stack_analysis_studio && source ../.venv/bin/activate`, ready to run a test.
- [ ] Browser tab 2: your GitHub repo → `day05_tests` folder (after `git push`).
- [ ] Browser tab 3: `day05_tests/test_report.html` (double-click it in Finder **inside the day05_tests folder**, or drag it into the browser).
- [ ] Do one practice run of the demo below (Part 2). The second time is faster because everything is cached.

> 💡 **Don't run the whole test suite live**: it takes ~4 minutes. Run one small test (Part 5) and show the report for the rest.

---

## 1. What it is and my data (≈1 min)

**Show:** `day05_tests/README.md` preview: the banner and the "My data" table.

**Say:**
> "On Day 03 I built a desktop app that analyses 3D microscopy stacks, and on Day 04 I gave it a web interface.
> For Day 05 the task was to test it properly: is it reliable, is it accurate, and how long does it take?
> I tested it on my own data: a confocal z-stack of a *Pseudomonas aeruginosa* PAO1 biofilm, with GFP
> driven from the lasI promoter, after 24 hours. It's a 433 MB Nikon .nd2 file with 27 slices of 2048 × 2048 pixels.
> To do that, the app first had to learn to open real microscope files, and to measure the biofilm itself, not only single objects."

---

## 2. Live demo (≈2 min)

**Show:** the browser at http://127.0.0.1:5000

1. Under **Load a stack**, click **Choose file** → pick `day05_tests/stack_analysis_studio/tests/data/biofilm_crop.ome.tif`
   (or the original `.nd2` with **Bin x/y = 4×4**, which takes ~4 s) → **Open file**.
2. Point at the **calibration**: *"0.5 µm in z, 0.108 µm in x/y: read from the microscope file, not typed in."*
3. Move the slice **slider**: the green is the lasI-GFP signal.
4. Click **Analyse stack** → point at the progress message.
5. Open the **Biofilm** tab: biovolume, thickness, roughness, coverage, and the coverage-per-slice chart.
   Point at the ⚠️ warning:
   > "The biomass reaches the top and bottom slices, because we centred the stack on the biofilm.
   > So the thickness is a lower bound, and the app says so instead of hiding it."
6. *(Optional, if time allows)* Show that the same works in the desktop app: `python run_app.py` → **Open .nd2 / OME-TIFF…** → napari shows the stack in µm.

---

## 3. How I wrote it (≈1.5 min)

**Show:** README → section **"🧠 My train of thought"** (the 6 prompts) and the **time and tokens** table.

**Say:**
> "I used Claude (Opus 5.5) inside VS Code. The first thing I did was **not** ask for code. I asked it to ask *me*
> the strategic questions first: how to get my .nd2 into the project, whether the big file goes into git,
> how to measure accuracy when a real image has no 'true' answer, and how to show the results.
> I made those decisions. For example, I chose a small crop in git rather than the 433 MB file, and biofilm-level
> COMSTAT metrics rather than counting single cells.
> I also gave it the biological context: the stack is centred on the biofilm, so slice 0 is not the glass.
> That changed how thickness is measured."

**Show:** the table of time and tokens.
> "The build itself took about 24 minutes of AI work. Most of the 'tokens read' is the AI re-reading the conversation."

**Show git/GitHub.** In terminal 2:
```bash
git log --oneline -4
```
> "One commit per day. The 433 MB file is in `.gitignore`, because GitHub refuses files over 100 MB.
> The repository only has an 11 MB crop, and a test proves the crop is pixel-identical to the original."

Then switch to the GitHub tab and show the `day05_tests` folder.

---

## 4. How the code works (≈2 min)

**Say first:**
> "There are three layers: getting the data, processing it, and the interfaces.
> Both interfaces call the same processing code, so they always give the same numbers."

```
 .nd2 / OME-TIFF ──▶ stack_analysis.py ──▶ analysis_service.run_analysis ──▶ web_app.py (Flask, browser)
  (get the data)      (process it)          (shared by both apps)        └─▶ app.py (desktop, napari)
```

| Layer | Show in VS Code | Say |
|:--|:--|:--|
| **Get the data** | `stack_analysis.py` → `load_nd2` (line ~215) | "Reads the ND2 with the `nd2` library. The voxel size comes from the metadata. A488 is chosen automatically, not DIC." |
| **Process** | `segment_3d` (line ~419) | "Smooth → threshold (Otsu) → label 3D objects → watershed to split touching ones." |
| | `biofilm_metrics` (line ~603) | "COMSTAT-style: for every (y, x) column, thickness is measured from the first slice with biomass to the highest one. Then biovolume, roughness and coverage." |
| **Shared** | `analysis_service.py` → `run_analysis` (line ~148) | "The one function both apps call." |
| **UI – web** | `web_app.py` → `upload_file` (line ~230) | "The browser uploads the file. The server saves it to a temporary file and loads it in a background job, so the page never freezes." |
| **UI – browser** | `static/app.js` → `renderBiofilm` (line ~949) | "JavaScript only draws tables and charts. All the maths runs in Python." |

---

## 5. The tests (≈2 min)

**Show:** the `tests/` folder in VS Code:
```
tests/
  test_reliability.py    bad input, odd stacks, damaged files, repeatability
  test_accuracy.py       known answers + 30 random biofilms per noise level
  test_complexity.py     run time and memory while the stack doubles
  test_real_biofilm.py   my ND2: metadata, stability, binning, baseline
  test_web_api.py        Flask API
  test_browser.py        a real Chrome clicks through the page
  test_desktop.py        the real desktop window with napari
  phantoms.py            fake biofilms where I know the true answer
```

**Show:** `tests/phantoms.py` → `synthetic_biofilm` (line 48).
> "For a real image there's no 'right answer'. So I generate **fake biofilms where I know the truth**:
> dome-shaped colonies, rod-shaped cells, uneven GFP brightness, microscope blur and noise.
> Each one is random, so I generate **30 per noise level** and report the mean error with a **95 % confidence interval**.
> A test only passes if the whole interval is inside the tolerance."

**Run live** in terminal 2 (takes ~1 s):
```bash
python -m pytest tests/test_accuracy.py -k comstat -v
```

**Show:** browser tab 3 (`test_report.html`) or `TEST_REPORT.md`. Scroll to the **accuracy chart**.
> "39 passed, 0 failed. Biovolume is within 2.5 % of the truth. But coverage is about 19 % too low,
> because dim single cells fall below the threshold. The tests show the app's weak points too, not only that it works."

Mention that the tests **found 4 real bugs**. The best example:
> "My Day 04 desktop test was secretly writing into my real app settings."

---

## 6. My choices + Big O (≈1.5 min)

**Show:** README → **"⏱️ Big O"** section with the scaling chart.

**Say:**
> "The pipeline is **O(N log N)**, where N is the number of voxels. The watershed is the N log N part; everything else
> is linear. I measured it: doubling the stack 5 times gives a slope of **1.04** on a log-log plot,
> so it's practically linear. Memory is linear too, about 62 bytes per voxel, so 7 GB for my full stack."

**Then the story (the best part):**
> "On Day 04 my full ND2 took **26 minutes**. The Big-O analysis showed why: finding the watershed seeds
> was **O(N × F)**, where F is the size of a search window measured in *pixels*. My pixels are tiny (0.108 µm),
> so both N and F grew 16×, and the time grew about 250×. I replaced it with a separable box filter, which is **O(N)**.
> Now the full stack takes **67 seconds**, 23× faster."

**Show:** the `seed_search.png` chart (purple line shoots up, teal stays flat).

**Choices, in one sentence each:**
- **Crop in git, ND2 local:** GitHub's 100 MB limit, and the tests that need the ND2 skip themselves on other computers.
- **COMSTAT metrics, not cell counting:** biofilm cells are too dense to separate reliably; biovolume is stable (< 0.6 % with noise).
- **Synthetic truth + real-data consistency:** the only honest way to measure accuracy without a hand-annotated image.
- **Trade-off I accepted:** the fast method merges slightly more heavily overlapping objects (F1 0.979 vs 0.992). The old method is still in the settings.

---

## Questions you may get (and short answers)

| Question | Answer |
|:--|:--|
| *What is N log N, in simple words?* | Doubling the data a bit more than doubles the time. With N = millions, log N barely changes, so in practice it's close to linear. |
| *Why is the watershed N log N?* | It floods from the seeds in order of height using a **priority queue** (heap). Each voxel enters the queue once, and each insert costs log N. |
| *Why is a box filter O(N) but an ellipsoid O(N·F)?* | A box splits into 3 separate 1-D passes, and a 1-D running maximum costs the same whatever its width. An ellipsoid can't be split, so it checks every voxel of the window. |
| *How do you know the results are correct on real data?* | I can't, exactly. So I test what can be tested: the file is read correctly, the results are stable, they match across resolutions and interfaces, and accuracy is measured on synthetic data with known truth. |
| *Why the 95 % confidence interval?* | Each fake biofilm is random. The CI says how sure we are about the *average* error, not just one lucky run. |
| *What does the lasI reporter mean for the result?* | GFP is brightest where quorum sensing is on, so it measures **las-active** biomass, not all cells. A constitutive label would be needed for total biomass. |
| *Otsu vs Li?* | Li gives 37 % more biovolume on my data. The rule is to compare samples with the **same settings**. |
| *Did the AI write everything?* | It wrote the code. I made the scientific and design decisions, gave the biological context, and checked the results. The README shows my prompts. |

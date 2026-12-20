<p align="center"><img src="assets/report_banner.svg" alt="Day 05 test report" width="100%"></p>

> 💜 **Generated** 2026-12-20 20:46 by `run_validation.py` · Python 3.12.10 · Darwin arm64 · full-resolution run 2026-11-22 11:04

## 🟣 Summary

| Category | ✅ Passed | ❌ Failed | ⏭️ Skipped |
|:--|--:|--:|--:|
| 🛡️ Reliability | 7 | 0 | 0 |
| 🎯 Accuracy | 10 | 0 | 0 |
| ⏱️ Time complexity | 4 | 0 | 0 |
| 🦠 Real data | 9 | 0 | 0 |
| 🖥️ Interface | 17 | 0 | 0 |

Day 03/04 tests, kept and re-run: unit tests **14 passed, 165 warnings in 4.87s**, desktop end-to-end **WARNING: Failed to make OpenGL context current for clean-up, OpenGL resources will not be destroyed.**.

| Interface | Datasets tested through it |
|:--|:--|
| desktop |  |
| desktop (PySide6 + napari) | Real biofilm crop, Training data: cells3d, Training data: synthetic |
| desktop + web |  |
| web |  |
| web (Flask API) | Damaged files, Real biofilm ND2, Real biofilm crop, Training data: cells3d, Training data: synthetic |
| web (real Chromium) |  |
| web (real browser) | Damaged files, Real biofilm crop, Training data: cells3d, Training data: synthetic |

---

## 🛡️ Reliability

### ✅ Browser: a damaged file gives a readable message

<sub>🟪 Damaged files · web (real browser) · 0.8 s</sub>

- **What:** Chromium uploads a text file renamed to broken.nd2.
- **Why:** A user who picks the wrong file must see what went wrong, and the page must keep working.
- **Result:** Status line shows: “Could not read the ND2 file: file 'broken.nd2' not recognized as ND2.  First 4 bytes: b'not '” — no server paths, no JavaScript errors.

### ✅ Bad settings are refused with a clear message

<sub>🟪 core · 0.0 s</sub>

- **What:** 15 invalid inputs: unknown methods, missing or non-numeric thresholds, negative/NaN/infinite values, wrong types and units.
- **Why:** Both interfaces send user input through the same parser; it must never crash or silently use a wrong value.
- **Result:** All 15 refused, each with a message that names the field.

### ✅ Unusual stacks are analysed without crashing

<sub>🟪 Edge-case stacks · core · 0.0 s</sub>

- **What:** Empty, constant, single-voxel, two-slice, fully bright and extremely anisotropic stacks through the whole analysis.
- **Why:** Real data can be blank (wrong channel), saturated or very thin; the app must give a sensible empty result, not an error page.
- **Result:** All 6 finish and give valid JSON (no NaN): empty (all zero): 0 objects, biovolume 0.0; constant: 0 objects, biovolume 0.0; one bright voxel: 0 objects, biovolume 0.0; two slices only: 3 objects, biovolume 27.94; all foreground: 1 objects, biovolume 7.52; very anisotropic 1×64×64: 8 objects, biovolume 239.45

### ✅ Damaged and unsupported files are refused

<sub>🟪 Damaged files · core · 0.0 s</sub>

- **What:** Random bytes, a text file, a TIFF without voxel size, a single-slice stack, a wrong file type and a truncated copy of the real ND2; also an invalid binning factor.
- **Why:** A file that cannot be measured correctly must be refused with a reason, never analysed with a guessed voxel size.
- **Result:** All 6 refused with a readable message.

### ✅ Repeatability: same input, identical result

<sub>🟪 Real biofilm crop · core · 25.1 s</sub>

- **What:** The real biofilm crop analysed 3 times (fast seed search) and a 192² window of it twice (exact, Day 04 method); synthetic data generated twice with the same random seed.
- **Why:** Classical image analysis has no hidden randomness, so results must be bit-for-bit repeatable; random test data must be reproducible from its seed.
- **Result:** Identical results (SHA-256 of the whole analysis: fast 4e5da689ab1b5e5e…, exact 7b4f6a3059468685…); same seed → same synthetic stack, different seed → different stack.

### ✅ File formats: units, default channel, crop integrity, report round trip

<sub>🟪 Real biofilm crop + generated files · core · 2.7 s</sub>

- **What:** An OME-TIFF with voxel size in nm, a DIC + GFP channel order, the committed crop's pixel checksum, and the exported Markdown report read back in.
- **Why:** Wrong units would scale every volume by 10⁹; DIC must not be segmented by default; the test data and the reports must stay trustworthy.
- **Result:** nm converted to µm; GFP chosen over DIC; crop checksum matches; report contains the biofilm section and its embedded data is identical after reading back.

### ✅ Web: bad uploads are refused

<sub>🟪 Damaged files · web (Flask API) · 0.1 s</sub>

- **What:** Upload without a file, a .jpg, an invalid binning factor, a damaged .nd2 and a file over the size limit.
- **Why:** The browser must always get a JSON error it can show, never a server crash or a half-loaded stack.
- **Result:** no file → 400: Choose a .nd2 or OME-TIFF file to upload.; wrong type (.jpg) → 400: Only .nd2 and OME-TIFF (.ome.tif) files can be opened.; binning 3 → 400: Binning must be 1, 2 or 4.; damaged .nd2 (job) → job error: Could not read the ND2 file: file 'broken.nd2' not recognized as ND2.  First 4 bytes: b'_\x82\xc2\xd9'; larger than the limit → 413: The file is larger than the upload limit (1000 bytes).


---

## 🎯 Accuracy

<p align="center"><img src="assets/accuracy.png" width="720" alt="Accuracy chart"></p>

### ✅ COMSTAT formulas give exact answers on known shapes

<sub>🟪 Analytic shapes · core · 0.0 s</sub>

- **What:** Biovolume, thickness, roughness, coverage and surface area on slabs and steps whose values can be worked out by hand; also the substrate-side choice and an empty stack.
- **Why:** Before testing the image analysis, the measuring formulas themselves must be right.
- **Result:** All 14 values exact; 'auto' found the substrate side; empty stack gives 0 and no roughness.

### ✅ Object volume and surface area of spheres

<sub>🟪 Analytic spheres · core · 0.0 s</sub>

- **What:** Spheres of radius 1–4 µm on an anisotropic grid (0.4 × 0.2 × 0.2 µm), compared with 4/3·π·r³ and 4·π·r².
- **Why:** Volume and area are the basis of object size, diameter and sphericity.
- **Result:** Within 5 % (volume) and 10 % (area) once an object is ≥ 7 voxels in radius; smaller objects are less accurate, as listed.

### ✅ Biofilm metrics vs ground truth, SNR 20

<sub>🟪 Synthetic biofilm phantoms · core · 3.7 s</sub>

- **What:** 30 random synthetic biofilms (microcolonies + single rods, reporter heterogeneity, PSF blur, noise at SNR 20) analysed with the app's pipeline and compared with the exact answer.
- **Why:** Shows how far the measured biofilm structure is from the truth, and how much this varies between random samples.
- **Result:** Biovolume +2.3 ± 0.9 %, mean thickness +7.6 ± 0.9 %, coverage -18.7 ± 1.4 %, Dice 0.926 ± 0.006 (mean ± 95 % CI). Tolerance: |error| < 10% / 15% / 25%, Dice > 0.88.

### ✅ Biofilm metrics vs ground truth, SNR 8

<sub>🟪 Synthetic biofilm phantoms · core · 3.2 s</sub>

- **What:** 30 random synthetic biofilms (microcolonies + single rods, reporter heterogeneity, PSF blur, noise at SNR 8) analysed with the app's pipeline and compared with the exact answer.
- **Why:** Shows how far the measured biofilm structure is from the truth, and how much this varies between random samples.
- **Result:** Biovolume +2.1 ± 0.8 %, mean thickness +7.5 ± 0.9 %, coverage -18.7 ± 1.4 %, Dice 0.927 ± 0.006 (mean ± 95 % CI). Tolerance: |error| < 10% / 15% / 25%, Dice > 0.88.

### ✅ Biofilm metrics vs ground truth, SNR 4

<sub>🟪 Synthetic biofilm phantoms · core · 3.2 s</sub>

- **What:** 30 random synthetic biofilms (microcolonies + single rods, reporter heterogeneity, PSF blur, noise at SNR 4) analysed with the app's pipeline and compared with the exact answer.
- **Why:** Shows how far the measured biofilm structure is from the truth, and how much this varies between random samples.
- **Result:** Biovolume +0.7 ± 0.8 %, mean thickness +6.5 ± 0.9 %, coverage -19.2 ± 1.5 %, Dice 0.926 ± 0.006 (mean ± 95 % CI). Tolerance: |error| < 10% / 15% / 25%, Dice > 0.88.

### ✅ Biofilm metrics vs ground truth, SNR 2

<sub>🟪 Synthetic biofilm phantoms · core · 3.2 s</sub>

- **What:** 30 random synthetic biofilms (microcolonies + single rods, reporter heterogeneity, PSF blur, noise at SNR 2) analysed with the app's pipeline and compared with the exact answer.
- **Why:** Shows how far the measured biofilm structure is from the truth, and how much this varies between random samples.
- **Result:** Biovolume -2.4 ± 0.9 %, mean thickness +4.6 ± 1.0 %, coverage -20.2 ± 1.7 %, Dice 0.924 ± 0.007 (mean ± 95 % CI). Tolerance: |error| < 25% / 30% / 40%, Dice > 0.75.

### ✅ Counting touching objects (overlap 0%)

<sub>🟪 Touching-sphere phantoms · core · 10.4 s</sub>

- **What:** 20 random layouts of 6 single spheres + 6 touching pairs (overlap 0% of the radii), segmented with watershed seeds found by the fast and the exact (Day 04) method; detections scored with F1.
- **Why:** Biofilm cells and colonies touch; the watershed must split them, and the new fast seed search must not count worse than the old one.
- **Result:** F1 fast 1.000 ± 0.000, exact 1.000 ± 0.000; mean count error fast +0.00, exact +0.00 objects.

### ✅ Counting touching objects (overlap 15%)

<sub>🟪 Touching-sphere phantoms · core · 10.6 s</sub>

- **What:** 20 random layouts of 6 single spheres + 6 touching pairs (overlap 15% of the radii), segmented with watershed seeds found by the fast and the exact (Day 04) method; detections scored with F1.
- **Why:** Biofilm cells and colonies touch; the watershed must split them, and the new fast seed search must not count worse than the old one.
- **Result:** F1 fast 1.000 ± 0.000, exact 1.000 ± 0.000; mean count error fast +0.00, exact +0.00 objects.

### ✅ Counting touching objects (overlap 30%)

<sub>🟪 Touching-sphere phantoms · core · 10.6 s</sub>

- **What:** 20 random layouts of 6 single spheres + 6 touching pairs (overlap 30% of the radii), segmented with watershed seeds found by the fast and the exact (Day 04) method; detections scored with F1.
- **Why:** Biofilm cells and colonies touch; the watershed must split them, and the new fast seed search must not count worse than the old one.
- **Result:** F1 fast 0.979 ± 0.013, exact 0.992 ± 0.006; mean count error fast -0.70, exact -0.10 objects.

### ✅ Results do not depend on voxel size

<sub>🟪 Synthetic biofilm phantom · core · 0.7 s</sub>

- **What:** One synthetic biofilm analysed at its own voxel size and resampled to a 2× finer grid (8× more voxels) with half the voxel size.
- **Why:** Smoothing, minimum volume and distances are set in µm; the answer must not change because the microscope sampled more finely.
- **Result:** biovolume -1.2 %; meanThickness +0.0 %; projectedCoverage +0.1 %; maxThickness +0.0 %


---

## ⏱️ Time complexity

<p align="center"><img src="assets/scaling.png" width="720" alt="Time complexity chart"></p>

<p align="center"><img src="assets/seed_search.png" width="720" alt="Seed search chart"></p>

### ✅ Run time vs stack size (Big-O check)

<sub>🟪 Real biofilm crop (tiled) · core · 17.4 s</sub>

- **What:** Full analysis of the real biofilm, mirror-tiled to 5 sizes from 442,368 to 7,077,888 voxels (each doubling N); median of 3 runs per size; growth exponent = slope of log(time) vs log(N).
- **Why:** Confirms the Big-O analysis by measurement: exponent ≈ 1 means doubling the stack doubles the time.
- **Result:** Whole pipeline exponent 1.05 (≈ linear; N log N gives ≈ 1.05–1.1 over this range). 7,077,888 voxels took 3.1 s. Slowest-growing step: watershed (1.18).

### ✅ Watershed seed search: O(N·F) vs O(N)

<sub>🟪 Real biofilm crop · core · 23.9 s</sub>

- **What:** The seed-search step on a fixed real stack (1,769,472 voxels) with min_distance 0.5–2 µm; the footprint F grows from 243 to 12,321 voxels (bounding box).
- **Why:** Explains why the full-resolution ND2 took 26 minutes in Day 04: the exact method visits every footprint voxel for every image voxel.
- **Result:** Exact (Day 04): 0.14 s → 13.39 s (×93); fast (Day 05): 0.05 s → 0.06 s (×1.0).

### ✅ Memory vs stack size

<sub>🟪 Real biofilm crop (tiled) · core · 2.8 s</sub>

- **What:** Peak memory allocated by Python/NumPy during one analysis (tracemalloc) at four stack sizes.
- **Why:** Memory is O(N) too, and for real microscope stacks it is the limit you hit first.
- **Result:** 62 bytes per voxel at every size (exponent 1.00); predicts ≈ 7.0 GB for one 27 × 2048 × 2048 channel.

### ✅ Whole field at full resolution (113 M voxels)

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 67.6 s</sub>

- **What:** The complete ND2 channel at 2048 × 2048 × 27 with the fast seed search.
- **Why:** Day 04 needed 1 542 s for the segmentation of this stack because of the O(N·F) seed search.
- **Result:** 67 s for the whole analysis (Day 04: 1 551 s); peak memory 6.7 GB; biovolume 1.19e+05 µm³, mean thickness 2.50 µm.


---

## 🦠 Real data

### ✅ Committed crop opens with the right voxel size

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 0.0 s</sub>

- **What:** tests/data/biofilm_crop.ome.tif (27 × 512 × 512, A488) read with the app's OME-TIFF reader.
- **Why:** The crop is what anyone cloning the repository can test with; its calibration must equal the microscope's.
- **Result:** Shape (27, 512, 512), voxel 0.5 × 0.1083 × 0.1083 µm, channel A488 — as in the ND2.

### ✅ Original ND2 opens correctly; crop is pixel-identical

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 1.1 s</sub>

- **What:** OD0.001_24h_deep_001.nd2 (433 MB) read with the app's ND2 reader: dimensions, channel names, voxel size from the metadata, and the crop region compared pixel by pixel.
- **Why:** Everything downstream depends on reading the microscope file right; the committed crop must be exactly the original data.
- **Result:** 27 × 2 × 2048 × 2048, channels A488 + DIC, voxel 0.5 × 0.1083 × 0.1083 µm, A488 chosen by default; read in 1.1 s; crop identical.

### ✅ Biofilm structure of the real crop (COMSTAT-style)

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 2.7 s</sub>

- **What:** The crop analysed with default settings (Otsu threshold, sigma 0.5 µm, substrate side auto).
- **Why:** These are the numbers the app reports for the experiment; the checks make sure they are physically possible.
- **Result:** Biovolume 12222 µm³ (3.97 µm³/µm²), mean thickness 4.03 µm (covered columns 6.24 µm), max 13.5 µm = whole stack depth, roughness 1.02, coverage 64.6 %, surface/volume 0.70 µm⁻¹. Biomass touches the stack edges, so thicknesses are lower bounds (flagged in the app).

### ✅ Stable when the image gets a little extra noise

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 11.1 s</sub>

- **What:** 10 copies of the crop, each with different random noise (2 % of the display range) added, analysed separately.
- **Why:** A second image of the same biofilm would never be identical; a reliable metric must not jump because of noise.
- **Result:** Coefficient of variation: biovolume 0.56 %, meanThickness 0.56 %, projectedCoverage 0.27 %, roughness 0.31 % (all < 5 %).

### ✅ How much the results depend on the settings

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 4.7 s</sub>

- **What:** The crop analysed with half and double the smoothing, and with the Li instead of the Otsu threshold.
- **Why:** Shows which numbers are robust and which depend on the user's choices — needed to compare samples fairly (always use the same settings).
- **Result:** sigma 0.25 µm: biovolume +2 %, thickness +4 %; sigma 1.0 µm: biovolume +2 %, thickness +1 %; Li threshold: biovolume +37 %, thickness +36 %

### ✅ Binning on import keeps the results

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 1.5 s</sub>

- **What:** The crop opened at full resolution and binned 2×2 and 4×4 in x/y (the app's import option for large files).
- **Why:** Binning makes big ND2 files fast enough to analyse; it is only acceptable if the biofilm metrics stay the same.
- **Result:** 2×2: biovolume +0.0 %, thickness +0.0 %, coverage +0.0 %, 0.24 s vs 1.03 s; 4×4: biovolume +0.3 %, thickness +0.3 %, coverage +0.1 %, 0.08 s vs 1.03 s

### ✅ Results unchanged since the stored baseline

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 2.8 s</sub>

- **What:** Key results of the crop compared with tests/data/biofilm_crop_baseline.json, saved when Day 05 was finished.
- **Why:** Catches any future code change that silently alters the numbers of a finished experiment.
- **Result:** All key results equal to the baseline (±0.1 %).

### ✅ Whole field of view, binned 4×4

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 5.4 s</sub>

- **What:** The complete 2048 × 2048 field (27 × 512 × 512 voxels after binning) loaded from the ND2 and analysed.
- **Why:** The real-world use case: one call from file to biofilm metrics, with its run time.
- **Result:** 5.4 s in total. Biovolume 1.196e+05 µm³ (2.43 µm³/µm²), mean thickness 2.50 µm, roughness 1.24, coverage 46.2 %, 550 objects.

### ✅ Whole field of view, binned 2×2

<sub>🟪 Real biofilm (PAO1 lasI-gfp, 24 h) · core · 15.2 s</sub>

- **What:** The complete 2048 × 2048 field (27 × 1024 × 1024 voxels after binning) loaded from the ND2 and analysed.
- **Why:** The real-world use case: one call from file to biofilm metrics, with its run time.
- **Result:** 15.2 s in total. Biovolume 1.179e+05 µm³ (2.39 µm³/µm²), mean thickness 2.47 µm, roughness 1.25, coverage 45.8 %, 473 objects.


---

## 🖥️ Interface

### ✅ Browser: open the real biofilm and read the Biofilm tab

<sub>🟪 Real biofilm crop · web (real browser) · 5.5 s</sub>

- **What:** Chromium chooses tests/data/biofilm_crop.ome.tif in the file picker, opens it, waits for the 512 × 512 slice image, analyses, opens the Biofilm tab and downloads the report.
- **Why:** Proves the whole web user journey works in a real browser, including the JavaScript the API tests cannot reach.
- **Result:** Opened in 0.5 s with voxel z 0.5 µm and channel A488 filled in; analysed in 3.4 s; tabs Overview, Z-axis profile, Calibration, Segmentation, Objects, Biofilm; Biofilm tab shows the metrics and the 'lower bounds' warning; report downloaded; no JavaScript errors.

### ✅ Browser: synthetic sample (training data)

<sub>🟪 Training data: synthetic · web (real browser) · 1.6 s</sub>

- **What:** Chromium loads the synthetic sample from the list and analyses it with default settings.
- **Why:** The course samples must keep working in the browser after the Day 05 changes.
- **Result:** 20 objects · 48 × 160 × 160 voxels · otsu threshold; 9 result cards; analysed in 0.8 s; no JavaScript errors.

### ✅ Browser: cells3d sample (training data)

<sub>🟪 Training data: cells3d · web (real browser) · 2.8 s</sub>

- **What:** Chromium loads the cells3d sample from the list and analyses it with default settings.
- **Why:** The course samples must keep working in the browser after the Day 05 changes.
- **Result:** 38 objects · 60 × 256 × 256 voxels · otsu threshold; 9 result cards; analysed in 1.9 s; no JavaScript errors.

### ✅ Web: hover callouts on every analysis setting

<sub>🟪 web (real Chromium) · 2.2 s</sub>

- **What:** Hover the (i) of each setting in a real browser; check the bubble's name, link, sentence, font and position; click a name; click an (i) inside a switch; repeat a hover at font size 18.
- **Why:** The callouts are for first-time users: they must appear, stay on screen, link to the method and never change a setting by accident.
- **Result:** All 8 bubbles appeared on screen in the system font with the right text and link (Binning (downscaling), Thresholding, Manual threshold, Gaussian smoothing, Removing small objects, Peak detection, Watershed seeds (local maxima), Watershed segmentation); 'Thresholding' opened the scikit-image page; the switch was not toggled; at font size 18 the bubble stays next to its (i); no JavaScript errors.

### ✅ Desktop: open the real biofilm in napari and analyse

<sub>🟪 Real biofilm crop · desktop (PySide6 + napari) · 8.9 s</sub>

- **What:** The desktop window's 'Open .nd2 / OME-TIFF…' button (file dialog answered with the crop), napari layer checks, analysis and the Biofilm tab.
- **Why:** The local interface is what you use at the microscope computer; napari must show the stack in µm with the right colour.
- **Result:** napari layer A488 in green with scale 0.5 × 0.108 × 0.108 µm; analysed in 3.3 s; objects shown as a labels layer; result identical to the direct call (and therefore to the web); tabs Overview, Z-axis profile, Calibration, Segmentation, Objects, Biofilm; no JavaScript errors.

### ✅ Desktop: synthetic sample (training data)

<sub>🟪 Training data: synthetic · desktop (PySide6 + napari) · 1.2 s</sub>

- **What:** The synthetic sample loaded and analysed in the desktop window.
- **Why:** The course samples must keep working locally after the Day 05 changes.
- **Result:** 20 objects, mean volume 93.2016 µm³; analysed in 0.4 s; identical to the direct call.

### ✅ Desktop: cells3d sample (training data)

<sub>🟪 Training data: cells3d · desktop (PySide6 + napari) · 3.1 s</sub>

- **What:** The cells3d sample loaded and analysed in the desktop window.
- **Why:** The course samples must keep working locally after the Day 05 changes.
- **Result:** 38 objects, mean volume 371.5288 µm³; analysed in 1.4 s; identical to the direct call.

### ✅ Desktop: hover callouts on every analysis setting

<sub>🟪 desktop (PySide6 + napari) · 2.5 s</sub>

- **What:** In the desktop window, move the mouse onto each setting's (i); check that the bubble appears on screen with the right name, link, sentence and font; click a name.
- **Why:** The desktop app is the core of the project; its first-time users need the same explanations as on the web.
- **Result:** All 8 bubbles appear with the right text and scikit-image link in the system font; clicking 'Thresholding' opens the scikit-image page in the browser; unknown pages are refused; no JavaScript errors.

### ✅ Callouts: a name, one sentence and a scikit-image link each

<sub>🟪 desktop + web · 0.0 s</sub>

- **What:** The 8 callout texts in FEATURE_HELP: fields, one sentence each, link to scikit-image.
- **Why:** A first-time user should learn in one sentence why a setting matters, and find the method's documentation in one click.
- **Result:** All 8 callouts complete: Binning (downscaling), Thresholding, Manual threshold, Gaussian smoothing, Removing small objects, Peak detection, Watershed seeds (local maxima), Watershed segmentation.

### ✅ Callouts: every analysis setting has one (desktop)

<sub>🟪 desktop · 0.0 s</sub>

- **What:** The desktop page's labels with a data-help attribute, compared with the list of image-analysis settings.
- **Why:** A setting without a callout would be the one nobody understands; an unused text would be dead content.
- **Result:** All 8 settings (binSelect, methodSelect, manualThreshold, sigmaInput, minVolumeInput, minDistanceInput, peakSearchSelect, splitToggle) are wired to their callout; no callout is unused.

### ✅ Callouts: every analysis setting has one (web)

<sub>🟪 web · 0.0 s</sub>

- **What:** The web page's labels with a data-help attribute, compared with the list of image-analysis settings.
- **Why:** A setting without a callout would be the one nobody understands; an unused text would be dead content.
- **Result:** All 8 settings (binSelect, methodSelect, manualThreshold, sigmaInput, minVolumeInput, minDistanceInput, peakSearchSelect, splitToggle) are wired to their callout; no callout is unused.

### ✅ Callouts: the web server sends the texts to the browser

<sub>🟪 web (Flask API) · 0.0 s</sub>

- **What:** GET /api/state → config.featureHelp.
- **Why:** The browser builds the bubbles from this, so both interfaces show the same words.
- **Result:** The server sends all 8 callouts, identical to FEATURE_HELP.

### ✅ Callouts: every scikit-image link opens

<sub>🟪 desktop + web · 3.1 s</sub>

- **What:** Each callout link is downloaded; for links to a section (#...), that section must exist on the page.
- **Why:** A link that leads nowhere is worse than no link.
- **Result:** All 8 pages open and every linked section exists.

### ✅ Web: upload the real biofilm, analyse, export

<sub>🟪 Real biofilm crop · web (Flask API) · 5.7 s</sub>

- **What:** The OME-TIFF crop uploaded through POST /api/upload, analysed as a background job, then the Markdown report and the objects CSV downloaded.
- **Why:** This is the new Day 05 path for your own data in the browser; it must give the same numbers as the desktop app.
- **Result:** Upload + load 0.1 s; calibration read from the file; temporary upload deleted; analysis identical to the direct call (web 2.7 s vs direct 2.8 s, so the web adds ≈ 0.0 s); report has the biofilm section.

### ✅ Web: upload the original 433 MB ND2 (binned 4×4)

<sub>🟪 Real biofilm ND2 · web (Flask API) · 3.1 s</sub>

- **What:** OD0.001_24h_deep_001.nd2 uploaded through the API with 4×4 binning.
- **Why:** Shows the web can take a real microscope file of this size and keeps its calibration (scaled by the binning).
- **Result:** Uploaded and loaded in 3.1 s; 27 × 512 × 512, voxel x/y 0.433 µm (= 4 × 0.108), A488 default.

### ✅ Web: synthetic sample (training data)

<sub>🟪 Training data: synthetic · web (Flask API) · 1.1 s</sub>

- **What:** The synthetic sample loaded and analysed through the web API with default settings.
- **Why:** The training data used during the course must keep working in the web interface and match the desktop logic.
- **Result:** 20 objects, mean volume 93.2016 µm³, mean diameter 5.4387 µm, mean sphericity 0.9555; foreground 4.854 %; identical to the direct call.

### ✅ Web: cells3d sample (training data)

<sub>🟪 Training data: cells3d · web (Flask API) · 2.8 s</sub>

- **What:** The cells3d sample loaded and analysed through the web API with default settings.
- **Why:** The training data used during the course must keep working in the web interface and match the desktop logic.
- **Result:** 38 objects, mean volume 371.5288 µm³, mean diameter 7.816 µm, mean sphericity 0.8209; foreground 18.315 %; identical to the direct call.


<p align="center"><sub>💜 Every number above was measured by the tests on this computer; re-run with <code>python run_validation.py</code>.</sub></p>

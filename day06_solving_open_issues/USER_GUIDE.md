# Stack Analysis Studio – User Guide

A step-by-step guide for first-time users. You do not need to know Python: you
copy a few commands into the Terminal, then everything happens in the app window.

**What the app does:** it opens a 3D microscope image (a *z-stack*, for example a
confocal stack of a biofilm), shows it in **napari**, and measures it:
intensity along the depth (z), 3D objects (volume, surface, shape) and
biofilm structure (biovolume, thickness, roughness, coverage, as in COMSTAT).

<p align="center"><img src="tutorial/img/05_overview.png" width="820" alt="The app after an analysis: results on the left, the stack with coloured objects in napari on the right"></p>

**How every step is written**

> 🎯 **Goal** – what the step is for
> 👉 **Do** – exactly what to click or type
> ✅ **You should see** – how you know it worked
> 🛟 **If not** – what to try

---

## Contents

1. [Install (once)](#1-install-once)
2. [Start the app](#2-start-the-app)
3. [A tour of the window](#3-a-tour-of-the-window)
4. [Your first analysis (10 minutes)](#4-your-first-analysis-10-minutes)
5. [Reading the results, tab by tab](#5-reading-the-results-tab-by-tab)
6. [Working with napari](#6-working-with-napari)
7. [Analysing your own data](#7-analysing-your-own-data)
8. [Changing the analysis settings](#8-changing-the-analysis-settings)
9. [Saving your work](#9-saving-your-work)
10. [App settings and appearance](#10-app-settings-and-appearance)
11. [The web version (no napari)](#11-the-web-version-no-napari)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. Install (once)

🎯 **Goal:** get the app and everything it needs onto your Mac (Windows works the same way, with the small changes noted).

👉 **Do:**

1. Check that you have **Python 3.11 or newer**. Open the **Terminal** app and type:
   ```bash
   python3 --version
   ```
   If it prints `Python 3.11` or higher, go on. If not, install Python from [python.org](https://www.python.org/downloads/).
2. Download the project. Either click **Code → Download ZIP** on the GitHub page and unzip it, or:
   ```bash
   git clone https://github.com/oshritgeller-bit/Python-assignments.git
   ```
3. Go into the Day 05 folder and make a private Python environment for the app (it keeps the app's libraries separate from the rest of your computer):
   ```bash
   cd Python-assignments/day05_tests
   python3 -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r stack_analysis_studio/requirements.txt
   ```
   This downloads PySide6 (the window), napari (the viewer) and the analysis libraries. It takes a few minutes the first time.

✅ **You should see:** the last line says `Successfully installed …`, and your Terminal prompt now starts with `(.venv)`.

🛟 **If not:** see [Troubleshooting](#12-troubleshooting). The most common cause is an older Python.

---

## 2. Start the app

🎯 **Goal:** open the app window.

👉 **Do:** every time you want to use the app, open the Terminal and type:

```bash
cd Python-assignments/day05_tests
source .venv/bin/activate
cd stack_analysis_studio
python run_app.py
```

`run_app.py` first checks that all libraries are installed (and installs any that are missing), then opens the window.

✅ **You should see:** the Terminal prints `Requirements are already installed.` and, a few seconds later, the **Stack Analysis Studio** window opens, maximised.

<p align="center"><img src="tutorial/img/01_start.png" width="820" alt="The app right after it starts: empty napari viewer on the right"></p>

🛟 **If not:** the first start can take 10–20 seconds while napari loads. Keep the Terminal open: closing it closes the app.

---

## 3. A tour of the window

The window has **three areas**:

| Area | Where | What it is for |
|:--|:--|:--|
| **Sidebar** | thin strip on the far left | Switch between the main screen and the results, search, export, appearance, settings. Click **›** to open it, **‹** to close it |
| **Control panel** | left half | Load a stack, set the calibration, choose the analysis settings, and read the results |
| **napari viewer** | right half | The image itself. Below it is the **z slider**; on the far right are napari's **Layer controls** and **Layers** list |

<p align="center"><img src="tutorial/img/02_sidebar_open.png" width="820" alt="The sidebar opened, showing Main screen, Analysis data, Import, Export report, Export CSV, Appearance and Settings"></p>

The sidebar buttons:

| Button | What it does |
|:--|:--|
| ⌂ **Main screen** | Back to loading and settings |
| ▤ **Analysis data** | The results (available after an analysis) |
| ⇧ **Import** | Re-open an exported report of a sample (cells3d or synthetic) and run it again |
| ⇩ **Export report** | Save the full analysis as a Markdown report |
| ▦ **Export CSV** | Save the table of objects for Excel |
| **Appearance** | Dark, Light, or follow the system |
| ⚙ **Settings** | Font size, window mode, which result tabs appear |

At the top right of the control panel, a small badge always shows the **current slice**, for example `Slice 13 / 26 · z 6.5 µm`.

---

## 4. Your first analysis (10 minutes)

For your first try, use the **real biofilm crop that comes with the project**. It is small (27 slices of 512 × 512 pixels), it opens in a second, and you can compare your numbers with the ones in this guide.

> 🦠 **The practice data:** *Pseudomonas aeruginosa* PAO1 biofilm, 24 h, GFP from the lasI promoter. A 55 × 55 µm window cut from the original confocal `.nd2` file.
> File: `day05_tests/stack_analysis_studio/tests/data/biofilm_crop.ome.tif`

### Step 4.1 – Open the file

🎯 **Goal:** load the z-stack into the app and into napari.

👉 **Do:**
1. In the **Load a stack** card, leave **Bin x/y on import** at **1× (full)**.
2. Click **Open .nd2 / OME-TIFF…**.
3. In the file window, go to `Python-assignments/day05_tests/stack_analysis_studio/tests/data/` and choose **biofilm_crop.ome.tif**. Click **Open**.
   *Tip:* in the macOS file window, press **⌘ Shift G** and paste the folder path to jump straight there.

✅ **You should see:**
- Under the buttons: `biofilm_crop.ome.tif · 27 × 512 × 512 voxels · channels: A488`
- In napari: the biofilm in **green**, a **10 µm scale bar** at the bottom right, and the slider on slice **13** (the middle).
- In **Layers** (far right): one layer called **A488**.
- The green message at the bottom: *File opened. Check the calibration (read from the file), then select Analyse stack.*

<p align="center"><img src="tutorial/img/03_file_opened.png" width="820" alt="The biofilm crop opened: green biofilm in napari, voxel size filled in"></p>

🛟 **If not:** if the file window shows nothing, check that the file type filter says *Microscope z-stacks*. If you see a red message, read it: it says what is wrong with the file.

### Step 4.2 – Check the calibration

🎯 **Goal:** make sure the app knows the real size of one voxel (3D pixel). Every physical number (µm, µm³) depends on it.

👉 **Do:** look at the **Calibration and display** card. For this file it was read from the file's metadata:

| Field | Value | Meaning |
|:--|:--|:--|
| Voxel z | **0.5** | Distance between two slices (0.5 µm) |
| Voxel y / Voxel x | **0.108333** | Pixel size in the image plane (60× objective) |
| Unit | **µm** | |

These are correct, so **do not change anything** and do not click Apply.

✅ **You should see:** the values above. The scale bar in napari reads 10 µm.

🛟 **When to change it:** only if your own file has no calibration, or the values are clearly wrong. Type the correct numbers and click **Apply**. Changing the calibration **clears any analysis**, because all physical values would change.

### Step 4.3 – Look at the analysis settings

🎯 **Goal:** know what the app will do. For the first run, keep the defaults.

👉 **Do:** scroll down to **Analysis settings**. Leave everything as it is:

| Setting | Default |
|:--|:--|
| Channel | A488 |
| Threshold method | Otsu |
| Smoothing sigma | 0.5 µm |
| Minimum volume | 5 µm³ |
| Minimum distance | 2 µm |
| Watershed seeds | Fast (box filter, O(N)) |
| Substrate side | Auto (most biomass) |
| Split touching objects | on |

<p align="center"><img src="tutorial/img/04_settings.png" width="820" alt="The Analysis settings card with the default values and the Analyse stack button"></p>

💡 **Not sure what a setting does?** Move the mouse over the small **ⓘ** next to its name. A bubble explains in one sentence why it matters; click the **blue name** in the bubble to open the scikit-image page about that method in your browser. Clicking the ⓘ never changes the setting.

(Each setting is explained in [section 8](#8-changing-the-analysis-settings).)

### Step 4.4 – Analyse

🎯 **Goal:** run the measurement.

👉 **Do:** click the blue **Analyse stack →** button.

✅ **You should see,** after about 3 seconds:
- The control panel switches to **Analysis data** with the title **biofilm_crop.ome.tif · A488** and the line `18 objects · 27 × 512 × 512 voxels · otsu threshold`.
- Six tabs: **Overview, Z-axis profile, Calibration, Segmentation, Objects, Biofilm**.
- In napari, a new layer **Objects** on top of A488: every object found has its own colour.

<p align="center"><img src="tutorial/img/05_overview.png" width="820" alt="Overview tab with nine result cards"></p>

### Step 4.5 – Check your numbers

🎯 **Goal:** confirm the app works on your computer.

👉 **Do:** compare the **Overview** cards with this table. They should match exactly.

| Card | Expected |
|:--|:--|
| Objects | **18** |
| Total object volume | **1.222e+04 µm³** (12,220 µm³) |
| Mean equivalent diameter | **6.57 µm** |
| Brightest slice | **0 · z 0 µm** |
| Best-focus slice | **10 · z 5 µm** |
| Biomass per area | **3.97 µm³/µm²** |
| Mean thickness ⚠ may be truncated | **4.03 µm** |
| Roughness (Ra\*) | **1.02** |
| Half-intensity depth | **4 µm** |

✅ If they match, the installation is correct. 🎉

🛟 **If not:** the numbers depend on the settings. Click **← Settings**, check that they are the defaults from step 4.3, and analyse again.

> ⚠ **"may be truncated"** appears because biomass touches the first and last slice of this crop: the biofilm may continue above or below the imaged range, so thickness is a lower bound. With your own data, centre the z-stack on the biofilm to avoid it.

---

## 5. Reading the results, tab by tab

Click the tab names to switch. **Almost everything is clickable**: clicking a chart point or a table row moves napari to that slice.

### Overview

Nine summary cards (see step 4.5), a table about the stack (file, channel, shape, voxel size), and a chart of **mean intensity along z**. Click a point on the chart to jump to that slice; the dashed line shows the current slice.

### Z-axis profile

<p align="center"><img src="tutorial/img/06_zprofile.png" width="820" alt="Z-axis profile tab"></p>

How the image changes with depth. Use the **Metric** menu at the top right of the tab to choose:

| Metric | What it tells you |
|:--|:--|
| Mean / Maximum intensity | How bright each slice is |
| Standard deviation | How much contrast there is |
| Focus (Laplacian variance) | How sharp the slice is: the peak is the best-focused slice |
| Foreground % | How much of the slice is above the threshold |
| Signal-to-noise ratio | Signal compared with the background |

Below: **Objects per slice**, a **Depth summary** and a **Per-slice values** table (the current slice is highlighted). Drag across a chart to zoom in.

### Calibration

<p align="center"><img src="tutorial/img/07_calibration.png" width="820" alt="Calibration tab"></p>

The voxel size used for the analysis, the stack size in µm, and the voxel size stored in the file. Use it to check that the physical units are right.

### Segmentation

<p align="center"><img src="tutorial/img/08_segmentation.png" width="820" alt="Segmentation tab"></p>

How the objects were found: smoothing → threshold → connected 3D regions → remove small ones → split touching ones (watershed). Shows the parameters, the **threshold value** that was used, and a **histogram of object volumes**.

### Objects

<p align="center"><img src="tutorial/img/09_objects_row_clicked.png" width="820" alt="Objects tab; clicking a row moved napari to slice 10"></p>

A summary (count, total / mean / median volume, mean sphericity) and **one row per object**:

| Column | Meaning |
|:--|:--|
| Label | The object's number (its colour in the napari **Objects** layer) |
| Volume | µm³ |
| Surface area | µm² (from a 3D mesh) |
| Equivalent diameter | Diameter of a sphere with the same volume |
| Sphericity | 1 = a perfect sphere; lower = more irregular |
| Slices / Z extent | Which slices the object spans, and its height |
| Centroid z, y, x | Its centre, in µm |
| Mean intensity | Its average brightness |

👉 **Click a row:** napari jumps to that object's **centre slice**. In this crop the two largest colonies (about 6,190 and 4,140 µm³) are centred on slice 10.

### Biofilm

<p align="center"><img src="tutorial/img/10_biofilm.png" width="820" alt="Biofilm tab with COMSTAT-style metrics and the coverage-by-slice chart"></p>

Structure measurements in the style of **COMSTAT**, the standard tool for biofilm images:

| Metric | Meaning | This crop |
|:--|:--|--:|
| Biovolume | Total volume of biomass | 12,220 µm³ |
| Biomass per area | Biovolume ÷ field area: the "average height if the biomass were spread flat" | 3.97 µm³/µm² |
| Mean thickness (all columns) | Average height; empty spots count as 0 | 4.03 µm |
| Mean thickness (covered columns) | Average height where there is biomass | 6.24 µm |
| Maximum thickness | The tallest point | 13.5 µm |
| Roughness Ra\* | 0 = flat layer; higher = more uneven (towers and gaps) | 1.02 |
| Projected coverage | % of the area with biomass in any slice | 64.6 % |
| Surface to biovolume | Surface ÷ volume: higher means more exposed to the medium | 0.70 µm⁻¹ |

The **Area coverage by slice** chart shows how much of each slice is covered. For a biofilm grown on the bottom, coverage is highest near the substrate and decreases with height.

> 🟢 Because the GFP reporter is driven by the lasI (quorum-sensing) promoter, "biomass" here means **las-active biomass**.

### Searching the results

<p align="center"><img src="tutorial/img/12_search.png" width="820" alt="Global search for 'thickness' showing four matches"></p>

Press **⌘ K** (Windows: **Ctrl K**), or open the sidebar and use **Search results**. Type a word, for example `thickness`. Every matching value from all tabs is listed. Click a row to go to it. **Clear search** returns to the tabs.

---

## 6. Working with napari

napari is the image viewer on the right. The essentials:

| To… | Do this |
|:--|:--|
| Move through slices | Drag the **z slider** under the image, or use ← / → keys while the mouse is over the image |
| Zoom | Scroll with the mouse or trackpad over the image |
| Move the image | Click and drag |
| Fit the image again | **Reset view** in the Calibration and display card |
| Hide a layer | Click the 👁 eye next to it in **Layers** |
| Change brightness / contrast | Select the **A488** layer, then move **contrast limits** in **Layer controls** |
| See the objects more or less | Select the **Objects** layer and move **opacity** |
| Show / hide the scale bar | **Scale bar** switch in the control panel |
| See the stack in 3D | Click **3D** (next to 2D) in the control panel. Drag to rotate, scroll to zoom. Click **2D** to go back |
| Save the current view as an image | **Save screenshot** (PNG) |

<p align="center"><img src="tutorial/img/11_view_3d.png" width="820" alt="3D view of the biofilm with the objects overlaid"></p>

> The analysis does not change when you change the display (contrast, opacity, 2D/3D). Only the calibration and the analysis settings change the numbers.

---

## 7. Analysing your own data

👉 **Do:**
1. On the main screen (⌂), choose **Bin x/y on import**:
   - **1× (full)**: full resolution. Best for crops and normal-size stacks.
   - **2×2** or **4×4**: averages blocks of pixels in x and y. Use it for **very large stacks**, such as a whole 2048 × 2048 field. 4×4 makes the stack 16 times smaller. In our tests, binning changed the biofilm results by at most 0.3 %.
2. Click **Open .nd2 / OME-TIFF…** and choose your file. Supported: Nikon **.nd2** and **OME-TIFF** (`.tif`, `.tiff`).
3. Check the **calibration** (step 4.2). The app reads it from the file; if the file has none, enter it yourself.
4. Choose the **Channel** to measure (for example the GFP channel, not DIC/brightfield).
5. Click **Analyse stack →**.

**How long does it take?** The crop takes about 3 seconds. The full 433 MB ND2 (27 × 2048 × 2048) takes about 1 minute at full resolution. While it runs, the window does not respond. Wait for the result.

**Other ways to practise:** the **sample** menu has *Synthetic blobs · offline* (works without internet) and *cells3d* (fluorescent cells, downloaded once). Choose one and click **Load sample**. **Clear stack** removes the loaded stack.

---

## 8. Changing the analysis settings

After an analysis, click **← Settings** (or ⌂ in the sidebar), change a value, and click **Analyse stack →** again.

🛈 **Help inside the app:** every image-analysis setting has an **ⓘ** after its name. Hover over it for a one-sentence explanation; the blue name in the bubble links to the method on scikit-image (the image-analysis library the app uses):

| ⓘ next to… | Bubble name (link) |
|:--|:--|
| Bin x/y on import | [Binning (downscaling)](https://scikit-image.org/docs/0.25.x/auto_examples/transform/plot_rescale.html) |
| Threshold method | [Thresholding](https://scikit-image.org/docs/0.25.x/auto_examples/segmentation/plot_thresholding.html) |
| Manual threshold | [Manual threshold](https://scikit-image.org/docs/0.25.x/auto_examples/applications/plot_thresholding_guide.html) |
| Smoothing sigma | [Gaussian smoothing](https://scikit-image.org/docs/0.25.x/api/skimage.filters.html#skimage.filters.gaussian) |
| Minimum volume | [Removing small objects](https://scikit-image.org/docs/0.25.x/api/skimage.morphology.html#skimage.morphology.remove_small_objects) |
| Minimum distance | [Peak detection](https://scikit-image.org/docs/0.25.x/auto_examples/segmentation/plot_peak_local_max.html) |
| Watershed seeds | [Watershed seeds (local maxima)](https://scikit-image.org/docs/0.25.x/api/skimage.feature.html#skimage.feature.peak_local_max) |
| Split touching objects | [Watershed segmentation](https://scikit-image.org/docs/0.25.x/auto_examples/segmentation/plot_watershed.html) |

*Channel* and *Substrate side* have no ⓘ: they are choices about your data, not image-analysis methods.

The table below goes into more detail:

| Setting | What it does | Change it when… |
|:--|:--|:--|
| **Channel** | Which channel is measured | The stack has more than one channel |
| **Threshold method** | How the app decides what is "object" and what is background. **Otsu**: automatic, good for clear signal. **Li**: automatic, includes more dim signal. **Manual**: you type the intensity | Dim cells are missed (try **Li**), or you want the same threshold for all samples in an experiment (**Manual**) |
| **Manual threshold** | The intensity cut-off (only with Manual) | – |
| **Smoothing sigma** (µm) | Blurs a little before thresholding, to reduce noise | Noisy image → larger (1.0); very fine structures → smaller (0.2) |
| **Minimum volume** (µm³) | Objects smaller than this are ignored (noise, debris) | Many tiny specks → larger; you want single bacteria (≈1–2 µm³) → smaller |
| **Minimum distance** (µm) | Smallest distance between the centres of two objects when splitting touching ones | Colonies are cut into too many pieces → larger; touching colonies are not split → smaller |
| **Watershed seeds** | How object centres are found. **Fast** is 23× faster on big stacks; **Exact** is the original method | Keep **Fast**; use **Exact** only to compare with older results |
| **Substrate side** | Which end of the stack is the bottom (the glass) for thickness | **Auto** finds the side with most biomass. Set **Slice 0** or **Last slice** if you know the orientation |
| **Split touching objects** | Separates objects that touch (watershed) | Turn **off** to treat a connected biofilm as one object |

> 💡 Change **one setting at a time** and compare the results. To compare samples in an experiment, use **the same settings for all of them**.

---

## 9. Saving your work

| What | How | You get |
|:--|:--|:--|
| **Full report** | Sidebar → ⇩ **Export report**, choose a folder, **Save** | A Markdown (`.md`) file with the file name, calibration, settings, all results and the methods. Opens in any text editor, VS Code or GitHub |
| **Objects table** | Sidebar → ▦ **Export CSV** | A `.csv` with one row per object. Opens in Excel |
| **Image** | **Save screenshot** in the Calibration and display card | A PNG of the current napari view, with the scale bar |

A small message at the bottom confirms where the file was saved.

**Import** (⇧) re-opens a report made from a **sample** (cells3d or synthetic) and runs it again. For your own files, open the file again and use the settings written in the report.

---

## 10. App settings and appearance

<p align="center"><img src="tutorial/img/13_app_settings.png" width="820" alt="The App settings window"></p>

- **Appearance** (sidebar): Dark, Light, or System. napari follows the same theme.
- ⚙ **Settings**:
  - **Result categories**: hide tabs you don't need.
  - **Font size**: 8–24 pt. Use 14–16 when presenting on a projector.
  - **Start maximized** / **Use full-screen mode** (F11 also switches full screen).
  - **Enable reference links in section titles**: the section titles then link to the method papers and documentation (Otsu, watershed, COMSTAT…).
- Click **Save settings**. They are remembered for the next time.

---

## 11. The web version (no napari)

The same analysis also runs in a browser, for example on a computer without napari:

```bash
cd Python-assignments/day05_tests
source .venv/bin/activate
cd stack_analysis_studio
python web_app.py --port 5001
```

Wait until the Terminal shows `Running on http://127.0.0.1:5001`. That Terminal tab is now busy running the server: leave it open. Then type **127.0.0.1:5001** in your browser's address bar (not in the Terminal). The number after `--port` and the number after the colon in the browser must be the same. (Without `--port`, the server uses 5000, which macOS AirPlay sometimes occupies.)

Everything works as above, including the ⓘ bubbles (their links open in a new browser tab), with these differences:

| Desktop | Web |
|:--|:--|
| napari viewer | A simple **slice viewer** with a z slider (2D only) |
| **Open .nd2 / OME-TIFF…** | Choose the file, then **Open file** (it is uploaded to the server) |
| Save screenshot | **Download PNG** of the current slice |
| Import, 3D view | Not available |

The results are **identical**: both versions use the same analysis code (this is tested). Press **Ctrl C** in the Terminal to stop the server.

---

## 12. Troubleshooting

| Problem | Solution |
|:--|:--|
| `python3: command not found`, or a version below 3.11 | Install Python 3.11+ from python.org, then repeat [section 1](#1-install-once) |
| `No module named …` | You forgot `source .venv/bin/activate`. The prompt must start with `(.venv)` |
| The window opens but stays white / empty | Wait 10–20 s on the first start. If it stays empty, close it and run `python run_app.py` again |
| **Analyse stack** is grey | Load a stack first |
| A red message under the buttons | Read it: it says what is wrong (for example a value that must be a positive number) |
| The window does not respond | An analysis is running. Large stacks can take a minute. Use 2×2 or 4×4 binning |
| A big file fails with a memory error | Use **4×4** binning |
| **cells3d** does not load | It is downloaded on first use: check your internet connection, or use *Synthetic blobs · offline* |
| "may be truncated" next to thickness | Biomass touches the top or bottom slice. Image a taller z-range next time |
| The web version says "Address already in use" | Another program uses that port. Pick another number, e.g. `python web_app.py --port 5002`, and open `127.0.0.1:5002` |
| Browser: "This site can't be reached" | The server isn't running, or the port numbers differ. Check the Terminal shows `Running on http://127.0.0.1:5001` and the browser address is `127.0.0.1:5001` |
| Terminal: `unrecognized arguments: http://...` | The web address was typed in the Terminal. Type only `python web_app.py --port 5001` there; the address goes in the browser |
| My numbers differ from section 4.5 | Check the settings are the defaults (step 4.3) and the bin is 1× |

---

*Screenshots are made automatically from the real app by [tutorial/capture_screenshots.py](tutorial/capture_screenshots.py), so they always match the current version.*

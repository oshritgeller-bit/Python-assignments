# Day 06 – Issues solution: tutorials for Stack Analysis Studio

## The issue

Stack Analysis Studio (built in [Day 03–05](../day05_tests/)) works and is well tested, but a **first-time user** had no way to learn it: the READMEs explain how the code works, not how to *use* the app. This folder solves that with two tutorials:

| | For | What it is |
|:--|:--|:--|
| 📖 **[USER_GUIDE.md](USER_GUIDE.md)** | Anyone using the app | A written, step-by-step guide: install, start, a first analysis on real data with expected results, every tab and setting explained, napari, saving, troubleshooting |
| 🎬 **[VIDEO_SCRIPT.md](VIDEO_SCRIPT.md)** | Me, to record the video | A shot-by-shot script for a 4-minute "first analysis" video: what to click, how long to pause, what should appear, and the voiceover text to read afterwards |
| 🎥 **Video** | Anyone using the app | *Link here after recording* |

<p align="center"><img src="tutorial/img/05_overview.png" width="820" alt="Stack Analysis Studio after analysing the biofilm crop"></p>

## How the tutorials are designed

- **One shared example.** Both use the real biofilm crop that is already in the repository (`day05_tests/stack_analysis_studio/tests/data/biofilm_crop.ome.tif`). Every user sees the same screens and can check their numbers against the guide (18 objects, mean thickness 4.03 µm, …). If they match, the installation works.
- **The video is short, the guide is complete.** The video shows only the first analysis (steps 2–5 and 9 of the guide). Everything else, such as each setting, your own data and troubleshooting, is in the guide, and the video points to it.
- **Every step has the same shape:** 🎯 Goal → 👉 Do → ✅ You should see → 🛟 If not.
- **Desktop first.** The desktop app with napari is the core of the project, so the guide and the video use it. The web version has its own short section.

## Screenshots are generated, not hand-made

[tutorial/capture_screenshots.py](tutorial/capture_screenshots.py) opens the real desktop app, loads the crop, runs the analysis and clicks through every tab, saving a screenshot at each step into [tutorial/img/](tutorial/img/). When the app changes, run it again and the guide's pictures are up to date:

```bash
cd day05_tests
source .venv/bin/activate
python ../day06_solving_open_issues/tutorial/capture_screenshots.py
```

It uses a temporary settings file, so your own app preferences are not changed.

## Help inside the app: hover callouts

The guide helps before you start; the app should also help while you work. Every image-analysis setting now has an **ⓘ** after its name, in the desktop app and in the web app. Hovering over it shows a bubble with:

- the **method's name**, linked to its scikit-image page (opens in your browser), and
- **one sentence** on why the setting matters, e.g. *Thresholding: "Thresholding is used to create a binary image from a grayscale image."*

| ⓘ next to… | Callout |
|:--|:--|
| Bin x/y on import | Binning (downscaling) |
| Threshold method | Thresholding |
| Manual threshold | Manual threshold |
| Smoothing sigma | Gaussian smoothing |
| Minimum volume | Removing small objects |
| Minimum distance | Peak detection |
| Watershed seeds | Watershed seeds (local maxima) |
| Split touching objects | Watershed segmentation |

The texts and links are written **once**, in `FEATURE_HELP` in [analysis_service.py](../day05_tests/stack_analysis_studio/analysis_service.py), and both interfaces build the bubbles from it. The bubble uses the system font and always stays on screen, also at larger font sizes. Clicking the ⓘ never changes the setting next to it.

**Tested** ([test_feature_help.py](../day05_tests/stack_analysis_studio/tests/test_feature_help.py), plus one test each in `test_browser.py` and `test_desktop.py`):
- every callout has a name, exactly one sentence, and a scikit-image link, and every link (and section) opens;
- every analysis setting in **both** pages has its callout, and no callout text is unused;
- in a real browser and in the real desktop window, hovering each ⓘ shows the right bubble on screen, and clicking a name opens its page.

## Another issue found while preparing the class: larger font cut off labels

Setting a bigger font for the projector cut off the sidebar labels and the dropdowns, because only the text grew, not the boxes around it. The font setting now zooms the whole page (desktop: Qt's page zoom; web: CSS zoom), and the web app's file rows wrap instead of squeezing their controls.

## The cells3d sample is removed

cells3d (human cell nuclei, from scikit-image) was a training sample since Day 03. Looking at its segmentation showed a real issue: the nuclei are about **11 µm** across, while the app's default settings (minimum distance 2 µm, minimum volume 5 µm³) are made for **bacteria** (1–2 µm). So the watershed cut most nuclei into pieces along straight lines: **38 objects** instead of about 25, with fragments from 22 µm³. With a minimum distance of 5 µm every inner object was nucleus-sized again.

The tests could not catch this: cells3d has no correct answer to compare with, so its tests only checked that it loads, analyses, and gives the same result on desktop and web. The accuracy tests use bacterial-size synthetic objects. Because the app is built for bacterial biofilms, cells3d is removed completely (sample list, download code, tests, guide). The app now offers the **synthetic blobs** sample and **your own ND2 / OME-TIFF files**; the biofilm metrics (biovolume, thickness, roughness, coverage) come from the thresholded mask and don't depend on the splitting settings.

**Lesson:** the segmentation settings encode the expected object size. Rule of thumb for other data: minimum distance ≈ the object radius, minimum volume ≈ a small fraction of one object's volume.

## Files

```
day06_solving_open_issues/
├── README.md                     this page
├── USER_GUIDE.md                 the written tutorial
├── VIDEO_SCRIPT.md               recording + voiceover script
└── tutorial/
    ├── capture_screenshots.py    drives the app and saves the screenshots
    └── img/                      13 screenshots used by the guide
```

## AI-assisted development

Claude (Opus 5.5) in Visual Studio Code planned the two tutorials with me. I chose English, recording the video myself with a voiceover, and a full walkthrough of the desktop app. Claude read the app's code to get every button name right, ran the analysis on the crop to get the expected numbers, and wrote the guide, the video script and the screenshot script.

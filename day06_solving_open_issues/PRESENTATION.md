# Class presentation – Days 05 and 06

**About 11 minutes.** Day 05: I tested my app on my real biofilm. Day 06: I made it usable for someone who has never seen it.

**Say** = what to say (in your own words, not read aloud). **Show** = what to put on screen. **Do** = what to click.

| Part | Topic | Time |
|:--|:--|--:|
| 1 | The app and my data | 1 min |
| 2 | Live demo (desktop app) | 2.5 min |
| 3 | Day 05 – the tests | 2.5 min |
| 4 | Day 05 – Big O: 26 minutes → 67 seconds | 1.5 min |
| 5 | Day 06 – the issue and the tutorials | 2 min |
| 6 | How I worked (AI, git, GitHub) | 1 min |
| 7 | What I learned | 0.5 min |

> ⏱ **Shorter slot?** For **7 minutes**, skip Part 6 and the test run in Part 3. For **5 minutes**, do Parts 1, 2 (steps 1–4 only), 4 and 5.

---

## 0. Before class (20 minutes before)

### Privacy
- [ ] **Do Not Disturb** on (Control Center → Focus).
- [ ] Quit Mail, WhatsApp, Slack and private browser tabs.
- [ ] Don't open Finder in your home folder. On screen, use `git log --oneline` only (plain `git log` shows your e-mail).

### Windows to open (in this order)
- [ ] **Terminal 1**, the app:
  ```bash
  cd ~/Documents/"python assignments"/Python-assignments/day05_tests
  source .venv/bin/activate
  cd stack_analysis_studio
  python run_app.py
  ```
  When it opens, sidebar → ⚙ Settings → **Font size 14 pt** → Save (readable on the projector).
- [ ] **Terminal 2**, same folder and environment, for the live test. Type `clear`. Make the text big (**⌘ +** three times).
- [ ] **Browser**, four tabs:
  1. GitHub → `day05_tests` (the README with the banner)
  2. `day05_tests/test_report.html` (drag the file into the browser)
  3. GitHub → `day06_solving_open_issues/USER_GUIDE.md`
  4. The video on YouTube, *if you recorded it*
- [ ] **VS Code**, close all other tabs, keep:
  1. `day05_tests/stack_analysis_studio/tests/phantoms.py`
  2. `day06_solving_open_issues/tutorial/capture_screenshots.py`
- [ ] The practice file is in `Desktop/tutorial/biofilm_crop.ome.tif` (step A1 of `VIDEO_SCRIPT.md`; if not, copy it now).
- [ ] Do the demo (Part 2) **once** before class. It is the same as scenes 3–8 of your video script.

---

## 1. The app and my data (1 min)

**Show:** browser tab 1, the `day05_tests` README: the banner and the **My data** table.

**Say:**
> "In Day 03 and 04 I built Stack Analysis Studio: an app that analyses 3D microscope stacks, as a desktop app with napari and as a web app.
> My data is a confocal z-stack of a *Pseudomonas aeruginosa* PAO1 biofilm after 24 hours, with GFP from the lasI quorum-sensing promoter. It's a 433 MB Nikon ND2 file: 27 slices of 2048 by 2048 pixels.
> In Day 05 I tested whether the app is reliable, accurate and fast enough on this real data. In Day 06 I solved a different issue: nobody except me knew how to use it."

---

## 2. Live demo – desktop app (2.5 min)

**Show:** the app window (it's already open from Terminal 1).

| # | Do | Say |
|--:|:--|:--|
| 1 | **Open .nd2 / OME-TIFF…** → Desktop → tutorial → **biofilm_crop.ome.tif** → Open | "This is a 55-micron crop of my biofilm. The app reads ND2 and OME-TIFF." |
| 2 | Point at **Voxel z 0.5** and **0.108333** | "The voxel size is read from the microscope file. Every volume depends on it." |
| 3 | Drag the **z slider** under the image from left to right | "Moving through the depth of the biofilm." |
| 4 | Scroll down → **Analyse stack →** | "Default settings: Otsu threshold, then a 3D watershed. …Three seconds, 18 objects. Each has its own colour in napari." |
| 5 | **Objects** tab → click the row **Label 7** | "Tables are linked to napari: this jumps to the centre of the biggest colony, 6,000 cubic microns." |
| 6 | **Biofilm** tab → point at the ⚠ warning | "COMSTAT-style biofilm metrics: biovolume, thickness, roughness, coverage. The warning says the biomass touches the top and bottom slice, so thickness is a lower bound. The app tells you instead of hiding it." |
| 7 | *(if time)* **← Settings** → **3D**, drag to rotate → **2D** | "And the whole biofilm in 3D." |

> 🛟 If something goes wrong live, say *"this is exactly why I wrote a user guide"* 🙂 and show the screenshot in the guide instead (browser tab 3).

---

## 3. Day 05 – the tests (2.5 min)

**Show:** VS Code → `tests/phantoms.py` → `synthetic_biofilm` (line 48).

**Say:**
> "Testing on a real image has a problem: there's no 'right answer' to compare with. So I did two things.
> First, I generate **fake biofilms where I know the truth**: colonies, single rod-shaped cells, uneven GFP, blur and noise. Each one is random, so I make **30 per noise level**, and a test only passes if the whole 95 % confidence interval of the error is inside the tolerance.
> Second, for the real biofilm I test what *can* be tested: the file is read correctly, the results are stable when I add noise or bin the image, the desktop and web versions give identical numbers, and a baseline catches any future change."

**Do** (Terminal 2, takes 2 seconds):
```bash
python -m pytest tests/test_accuracy.py -k comstat -v
```
> "This one checks the biofilm formulas on shapes where I can calculate the answer by hand."

**Show:** browser tab 2, `test_report.html` → scroll to the **accuracy chart**.

**Say:**
> "All tests pass. Biovolume is within 2.5 % of the truth. But the tests also show the weak points: coverage is about 19 % too low, because dim single cells fall below the threshold, and thickness is 7 % too high because of blur in z. And the tests found four real bugs, for example my old desktop test was writing into my real app settings."

---

## 4. Day 05 – Big O: 26 minutes → 67 seconds (1.5 min)

**Show:** browser tab 1 → README → **⏱️ Big O** section, then the **seed search** chart.

**Say:**
> "The whole pipeline is O(N log N), where N is the number of voxels. I measured it: when the stack doubles five times, the slope on a log-log plot is 1.04, so in practice linear.
> But on Day 04 my full ND2 took **26 minutes**. Big O explained why: finding the watershed seeds was O(N × F), where F is the size of the search window in *pixels*. My pixels are tiny, so a 2-micron window is thousands of pixels.
> I replaced it with a box filter, which is **O(N)**, because it splits into three 1-D passes. Now the full stack takes **67 seconds**: 23 times faster. The trade-off: it merges slightly more touching objects, so the old method is still in the settings."

---

## 5. Day 06 – the issue and the tutorials (2 min)

**Say:**
> "After Day 05 the app worked and was tested, but the READMEs explain the *code*. A biologist who opens it for the first time has no idea where to click. That was the issue for Day 06, and I solved it with two tutorials: a written guide and a video."

**Show:** browser tab 3, `day06_solving_open_issues/USER_GUIDE.md` on GitHub. Scroll slowly through section 4.

**Say**, pointing at each:
> - "Every step has the same four parts: **Goal, Do, You should see, If not**. 'You should see' is what makes it work for beginners: you always know if you're on track."
> - "Everyone uses the **same example**, the biofilm crop that's in the repository. So the guide can list the **exact expected numbers**: if you get 18 objects and 4.03 microns, your installation is correct."
> - "Then every tab and every setting is explained in biological terms, *when* to change it, not only what it is. And there's a troubleshooting table."

**Show:** VS Code → `day06_solving_open_issues/tutorial/capture_screenshots.py`.

**Say:**
> "The 13 screenshots are not made by hand. This script opens the real app, loads the file, analyses it and clicks through every tab, saving a screenshot at each step. When the app changes, I run it again and the guide is up to date. It's the same idea as the tests: let the computer check what a person would forget."

**The video:**
- **If recorded:** browser tab 4 → play **30 seconds** (scene 3, opening the file).
  > "The video shows only the first analysis, four minutes. The guide has everything else. Short videos get watched."
- **If not recorded yet:** show `day06_solving_open_issues/VIDEO_SCRIPT.md` → one scene.
  > "I'm recording a four-minute video. I wrote a script with what to click, how long to pause, and the voiceover text. I record the screen silently and add my voice afterwards, so mistakes are just cut out."

---

## 6. How I worked (1 min)

**Do** (Terminal 2):
```bash
git log --oneline -6
```

**Say:**
> "One commit per day, all on GitHub. I worked with Claude in VS Code, and I always started by asking it to ask **me** the decisions before writing any code.
> For Day 05 I decided: a small crop in git instead of the 433 MB file, COMSTAT metrics instead of counting cells, and synthetic truth to measure accuracy.
> For Day 06 I decided: English, desktop app first because it's the core, and that I record the video myself.
> The AI wrote the code and the text. I made the scientific decisions and checked the results."

---

## 7. What I learned (30 s)

**Say:**
> "Three things. A test on one image proves nothing: you need randomness and a confidence interval. Big O is not theory: it explained a real 26-minute wait. And software isn't finished when it works. It's finished when someone else can use it."

---

## Questions you may get

### Day 05

| Question | Short answer |
|:--|:--|
| *What is N log N, in simple words?* | Doubling the data a bit more than doubles the time. With millions of voxels, log N hardly changes, so it's almost linear. |
| *Why is the watershed N log N?* | It floods from the seeds in order of brightness using a priority queue. Each voxel enters once, and each insert costs log N. |
| *Why is a box filter O(N)?* | A box splits into three 1-D passes, and a 1-D running maximum costs the same whatever its width. An ellipsoid can't be split. |
| *How do you know it's correct on real data?* | I can't, exactly. I measure accuracy on synthetic data with known truth, and on the real data I test stability, consistency between resolutions and interfaces, and a baseline. |
| *Why 30 random biofilms and a 95 % CI?* | Each fake biofilm is random; one lucky run proves nothing. The CI says how sure we are about the *average* error. |
| *What does the lasI reporter mean for the result?* | GFP is brightest where quorum sensing is on, so it measures **las-active** biomass, not all cells. |
| *Otsu or Li?* | Li gives 37 % more biovolume on my data. The rule: compare samples with the **same settings**. |

### Day 06

| Question | Short answer |
|:--|:--|
| *Why a guide and a video, not just one?* | The video is for the first 5 minutes (seeing it work). The guide is for later: looking up a setting or fixing a problem. |
| *Why use a crop that's in the repository?* | Everyone gets the same screens and can compare their numbers with the guide. It also loads in 1 second. |
| *Why generate the screenshots with a script?* | Hand-made screenshots get outdated as soon as the app changes. The script makes all 13 again in about 30 seconds. |
| *Why the desktop app and not the web app?* | The desktop app with napari is the core of the project: 3D view, layers, contrast. The web version has a short section of its own. |
| *Who is the guide for?* | A biologist who has never used the app and may not code. That's why it explains *when* to change a setting, not how the code works. |
| *How did you test the guide?* | Every number and button name in it comes from running the app on the crop. The screenshots prove each step works. *(If true: "and I followed it myself when recording the video.")* |
| *Did the AI write everything?* | It wrote the text and the scripts. I decided the audience, the language, the format, and that the desktop app comes first. |

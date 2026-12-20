# Video script – "Your first analysis in Stack Analysis Studio"

**Length:** about 4 minutes · **Data:** the biofilm crop from the repository · **App:** the desktop app (napari)

You will make the video in **two passes**:

1. **Record the screen, silently.** Follow the 👉 **DO** steps below, slowly, one scene at a time.
2. **Add your voice afterwards.** In iMovie, read the 🎙 **SAY** text while the video plays.

Because the voice comes later, **mistakes don't matter while recording**. If you click the wrong thing, stop moving, wait 3 seconds, and do the step again. You will cut the mistake out in iMovie.

---

## Part A – Prepare (the day before, 20 minutes)

### A1. Make the practice file easy to find

In the Terminal:

```bash
mkdir -p ~/Desktop/tutorial
cp ~/Documents/"python assignments"/Python-assignments/day05_tests/stack_analysis_studio/tests/data/biofilm_crop.ome.tif ~/Desktop/tutorial/
```

Now the file dialog in the video only shows one clean folder, **tutorial**, with one file in it.

### A2. Do a full practice run without recording

Do every scene of Part C once, without recording. Check that your numbers match the ✅ boxes. This is the most important step for feeling confident.

### A3. Set up the app for filming

Start the app (scene 1), then:
- Sidebar **›** → **Appearance: Dark**.
- Sidebar → ⚙ **Settings** → **Font size: 14 pt** (easier to read in a video) → **Save settings**.
- Close the app.

---

## Part B – Set up the Mac (10 minutes before recording)

**Privacy and tidiness**
- [ ] **Do Not Disturb** on (Control Center → Focus). No WhatsApp, Mail or Calendar pop-ups.
- [ ] Quit every app you don't need (Mail, WhatsApp, browsers with private tabs).
- [ ] Hide desktop icons: in Terminal run `defaults write com.apple.finder CreateDesktop false; killall Finder` (undo afterwards with `true` instead of `false`).
- [ ] Battery charged or plugged in.

**Terminal**
- [ ] Open the Terminal and make the text large: press **⌘ +** three or four times.
- [ ] Go to the folder and activate the environment, **before** recording:
  ```bash
  cd ~/Documents/"python assignments"/Python-assignments/day05_tests
  source .venv/bin/activate
  cd stack_analysis_studio
  clear
  ```

**QuickTime recording**
- [ ] Press **⌘ Shift 5**. In the bar at the bottom:
  - choose **Record Entire Screen** (the icon with the solid rectangle and a circle),
  - **Options** → **Microphone: None** (you add the voice later) and ✔ **Show Mouse Clicks** (a circle appears at each click),
  - **Options → Save to: Desktop**.
- [ ] Press **Esc** to close the bar for now.

**How to record each scene**
1. Press **⌘ Shift 5** → **Record**. Wait **2 seconds** without moving.
2. Do the scene. Move the mouse **slowly**. After each click, **keep still for 2–3 seconds**: the voiceover needs that time.
3. Wait **2 seconds**, then stop: click **⏹** in the menu bar (or **⌘ Control Esc**).

Record **one file per scene** (or a few scenes together). Short clips are easier to redo than one long one.

---

## Part C – The scenes

The ⏱ times are for the finished video. The **SAY** text is about 130 words per minute, a calm speaking pace.

---

### Scene 0 – Title card · ⏱ 0:00–0:08

*Not recorded: you make it in iMovie (Part D).*

**Title:** Stack Analysis Studio – your first analysis
**Subtitle:** Measuring a bacterial biofilm z-stack in 3D

🎙 **SAY:**
> "Hi! In this video I'll show you how to analyse a 3D microscope image with Stack Analysis Studio, from opening the file to the final report."

---

### Scene 1 – Start the app · ⏱ 0:08–0:25

**Before:** the Terminal is open, large text, in the `stack_analysis_studio` folder, screen cleared.

👉 **DO:**
1. Click inside the Terminal.
2. Type slowly: `python run_app.py` and press **Enter**.
3. Wait. The line `Requirements are already installed.` appears, then the app window opens maximised (10–20 s).
4. Keep still for 3 seconds on the empty app.

✅ **On screen:** the Stack Analysis Studio window: control panel on the left, black napari viewer on the right.

🎙 **SAY:**
> "The app runs from the Terminal. Inside the project folder, with the environment activated, I type python run_app.py. It checks that everything is installed, and then the window opens."

*(In iMovie, speed up the waiting part, or cut it.)*

---

### Scene 2 – Tour of the window · ⏱ 0:25–0:55

👉 **DO:**
1. Move the mouse slowly in a circle over the **left half** (the control panel). Pause 2 s.
2. Move the mouse slowly over the **black area on the right** (napari). Pause 2 s.
3. Move to the far right, over **Layer controls** and **Layers**. Pause 2 s.
4. Click the small **›** at the top left to open the sidebar. Pause 3 s.
5. Point at **Export report**, then **Appearance**, then **Settings** (don't click). Pause 1 s on each.
6. Click **‹** to close the sidebar. Pause 2 s.

✅ **On screen:** the sidebar opens with Main screen, Analysis data, Import, Export report, Export CSV, Appearance, Settings, then closes again.

🎙 **SAY:**
> "The window has three parts. On the left is the control panel, where you load a stack, set the calibration and read the results. On the right is napari, the image viewer, with its layer controls on the far side. And this small arrow opens the sidebar, with the results, export, appearance and settings."

---

### Scene 3 – Open the file · ⏱ 0:55–1:25

👉 **DO:**
1. In the **Load a stack** card, check that **Bin x/y on import** shows **1× (full)**. Point at it for 2 s.
2. Click **Open .nd2 / OME-TIFF…**.
3. In the file window, click **Desktop** in the left column, double-click **tutorial**, click **biofilm_crop.ome.tif** once, and click **Open**.
4. Keep still for **4 seconds** while the green image appears.
5. Point at the grey line under the buttons: `biofilm_crop.ome.tif · 27 × 512 × 512 voxels · channels: A488`. Pause 2 s.
6. Point at the **scale bar** (bottom right of the image). Pause 2 s.

✅ **On screen:** the green biofilm in napari, the slider at slice 13, a 10 µm scale bar, a layer called **A488**.

🎙 **SAY:**
> "I'll open a real confocal stack: a Pseudomonas aeruginosa biofilm after 24 hours, with GFP from the lasI quorum-sensing promoter. The app reads Nikon ND2 files and OME-TIFF. I click Open and choose the file. It has 27 slices of 512 by 512 pixels, and napari shows it in green, with a scale bar."

---

### Scene 4 – Calibration and moving through z · ⏱ 1:25–1:55

👉 **DO:**
1. Point at **Voxel z: 0.5**. Pause 2 s.
2. Point at **Voxel y** and **Voxel x: 0.108333**. Pause 2 s.
3. Move to napari. Drag the **z slider** under the image slowly all the way **left** (slice 0), then slowly all the way **right** (slice 26), then back to the middle. Take about 8 seconds.
4. Point at the badge at the top of the control panel, `Slice … / 26 · z … µm`. Pause 2 s.

✅ **On screen:** the badge changes as you move the slider. Bright and dense at the bottom slices, sparser higher up.

🎙 **SAY:**
> "The voxel size was read from the file: half a micron between slices, and about a tenth of a micron per pixel. Every volume and thickness depends on these numbers, so always check them. With the slider under the image I move through the depth of the biofilm, from the glass at the bottom to the top. The badge shows the current slice and its depth in microns."

---

### Scene 5 – Settings and analyse · ⏱ 1:55–2:20

👉 **DO:**
1. Scroll down the control panel slowly until you see the whole **Analysis settings** card. Pause 2 s.
2. Point at **Threshold method: Otsu**, then **Minimum volume: 5**, then **Split touching objects**. Pause 1 s on each. **Don't change anything.**
3. Click **Analyse stack →**.
4. Keep still for **4 seconds** while the results appear.

✅ **On screen:** the panel changes to **Analysis data**: `biofilm_crop.ome.tif · A488`, `18 objects`. In napari, coloured objects appear on the biofilm, and a new layer **Objects**.

🎙 **SAY:**
> "These are the analysis settings. For a first run, I keep the defaults: an automatic Otsu threshold, objects smaller than five cubic microns are ignored, and touching objects are split. I click Analyse stack… and after three seconds, it found 18 objects. In napari, each object now has its own colour."

---

### Scene 6 – Overview · ⏱ 2:20–2:45

👉 **DO:**
1. Point at the cards one by one, about 1 s each: **Objects 18**, **Total object volume**, **Best-focus slice 10**, **Mean thickness 4.03 µm**, **Roughness 1.02**.
2. Scroll down to the **Mean intensity along z** chart. Click a point near the **left end** of the line. Pause 3 s (napari jumps to that slice).

✅ **On screen:** the slider in napari moves to the slice you clicked. The dashed line on the chart moves too.

🎙 **SAY:**
> "The Overview shows the key numbers: 18 objects with a total volume of about twelve thousand cubic microns, a mean thickness of four microns, and a roughness of about one. Charts are connected to napari: when I click a point, the viewer jumps to that slice."

---

### Scene 7 – Objects: click a row · ⏱ 2:45–3:10

👉 **DO:**
1. Scroll back to the top. Click the **Objects** tab. Pause 2 s.
2. Scroll down to the table **18 objects**. Find the row with **Label 7** (volume **6,187**, the largest). Click that row.
3. Pause 3 s. Point at the large coloured colony in napari.

✅ **On screen:** napari jumps to **slice 10**. The large colony is in the middle of the image.

🎙 **SAY:**
> "The Objects tab has one row per object: its volume, surface area, sphericity and position. When I click a row, napari jumps to the centre of that object. This is the largest colony: more than six thousand cubic microns."

---

### Scene 8 – Biofilm structure · ⏱ 3:10–3:35

👉 **DO:**
1. Scroll to the top. Click the **Biofilm** tab. Pause 2 s.
2. Point at the yellow **⚠ warning** line. Pause 2 s.
3. Point at **Biovolume**, **Mean thickness**, **Maximum thickness 13.5**, **Roughness**, **Projected coverage 64.6 %**. About 1 s each.
4. Scroll down to the **Area coverage by slice** chart. Pause 2 s.

✅ **On screen:** the COMSTAT-style table and the coverage chart.

🎙 **SAY:**
> "The Biofilm tab gives the classic COMSTAT measurements: biovolume, thickness, roughness and coverage. Here the biofilm covers about 65 percent of the area and reaches thirteen and a half microns. The warning tells me the biomass touches the top or bottom slice, so the thickness is a lower bound. The chart shows coverage at each height."

---

### Scene 9 – 3D view · ⏱ 3:35–3:55

👉 **DO:**
1. Scroll to the top. Click **← Settings**.
2. In the **Calibration and display** card, click **3D**. Pause 3 s.
3. In napari, **click and drag slowly** to rotate the biofilm, about 5 seconds. Then scroll once to zoom in a little.
4. Click **2D** to go back. Pause 2 s.

✅ **On screen:** the biofilm as a 3D block, with the coloured objects inside, turning as you drag.

🎙 **SAY:**
> "With the 3D button, napari shows the whole stack as a volume. I can rotate it with the mouse to see the shape of the colonies, then go back to 2D."

---

### Scene 10 – Save the results · ⏱ 3:55–4:15

👉 **DO:**
1. Open the sidebar (**›**). Click **Export report**.
2. In the save window, choose **Desktop → tutorial**, keep the suggested name, click **Save**. Pause 2 s (a message confirms where it was saved).
3. Click **Export CSV**. Choose **tutorial**, click **Save**. Pause 2 s.
4. Close the sidebar (**‹**).

✅ **On screen:** a message at the bottom, `Analysis exported to …`, then `Objects exported to …`.

🎙 **SAY:**
> "Finally, I save my work. Export report writes everything, the settings, the calibration and all the results, into one readable report. Export CSV saves the objects table for Excel."

---

### Scene 11 – Closing · ⏱ 4:15–4:30

👉 **DO:** Click the **Overview** tab. Keep still for 5 seconds on the result.

🎙 **SAY:**
> "That's it: open a stack, check the calibration, analyse, and explore the results with napari. The full step-by-step guide, with every setting explained, is in the user guide on GitHub. Thanks for watching!"

**End card** (in iMovie): `User guide: github.com/oshritgeller-bit/Python-assignments → day06_solving_open_issues/USER_GUIDE.md`

---

## Part D – Edit and add your voice in iMovie

1. Open **iMovie** → **Create New → Movie**.
2. **Import Media** → select your clips from the Desktop → drag them into the timeline **in scene order**.
3. **Cut mistakes and waiting:** move the playhead to the start of a mistake, press **⌘ B** (split), move to its end, **⌘ B** again, select the piece and press **Delete**.
   To speed up the app-loading wait in scene 1: select that piece → the speedometer icon above the viewer → **Fast 4×**.
4. **Title card and end card:** **Titles** (top) → drag a simple title (for example *Standard*) to the very start, type the title from scene 0. Do the same at the end.
5. **Record your voice:**
   - Put on headphones (so the computer sound isn't recorded), sit in a quiet room with soft things around (a bedroom is better than a kitchen).
   - Click the **microphone** icon under the viewer. Place the playhead at the start of a scene, click the red **record** button, and read the 🎙 SAY text while the video plays.
   - Record **one scene at a time**. If you stumble, press stop, **⌘ Z**, and record that scene again.
   - If the voice is longer than the video, select the video clip and slow it down, or add a **freeze frame** (Modify → Add Freeze Frame).
6. **Optional – zoom in on small things:** select a clip → the **crop** icon above the viewer → **Ken Burns** → set the end frame on the part of the screen you are talking about.
7. **Export:** **File → Share → File…** → **Resolution 1080p**, **Quality High** → **Next** → save.

**Before exporting, watch the whole video once** and check: no notifications, no private files, the numbers are readable, the voice matches the screen.

---

## Part E – Publish

- **YouTube (recommended):** upload as **Unlisted** (only people with the link can watch). Add the link to `day06_solving_open_issues/README.md`.
- **GitHub directly:** if the exported file is under **10 MB**, edit `day06_solving_open_issues/README.md` on github.com and drag the `.mp4` into the editor. GitHub uploads it and shows a video player. (A 4-minute 1080p video is usually larger; then use YouTube, or export at 720p.)

---

## Quick reference card (print this and keep it next to the keyboard)

| # | Scene | Main clicks | Check |
|--:|:--|:--|:--|
| 1 | Start | `python run_app.py` | window opens |
| 2 | Tour | › open sidebar, ‹ close | – |
| 3 | Open file | **Open .nd2 / OME-TIFF…** → Desktop/tutorial/biofilm_crop.ome.tif | green image, A488 layer |
| 4 | Calibration | point at 0.5 / 0.108333, drag z slider | badge changes |
| 5 | Analyse | scroll to settings → **Analyse stack →** | 18 objects |
| 6 | Overview | point at cards, click a chart point | slider moves |
| 7 | Objects | **Objects** tab → row **Label 7** (6,187 µm³) | slice 10 |
| 8 | Biofilm | **Biofilm** tab, point at the table, scroll to chart | coverage 64.6 % |
| 9 | 3D | **← Settings** → **3D**, drag to rotate → **2D** | 3D block |
| 10 | Save | › → **Export report**, **Export CSV** | "exported to" message |
| 11 | End | **Overview** tab, keep still | – |

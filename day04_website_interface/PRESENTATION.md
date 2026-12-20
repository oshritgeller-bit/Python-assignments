# Day 04 – Class presentation: Stack Analysis Studio on the web

About 7–8 minutes. Each part follows one point from Gabor's instructions.
**Say** = what to say. **Show** = what to open on screen.

---

## 0. Before you share your screen (do this 5 minutes before)

- [ ] Turn on **Do Not Disturb / Focus** on the Mac (stops WhatsApp, Mail, Calendar popups).
- [ ] Quit Mail, WhatsApp, Slack and any browser tabs that are private.
- [ ] Close VS Code tabs you don't need. Keep these open:
  `PROMPT.md`, `web_app.py`, `analysis_service.py`, `static/app.js`, `stack_analysis.py`
- [ ] In a terminal, start the server: `cd day04_website_interface/stack_analysis_studio && python web_app.py`
- [ ] Open http://127.0.0.1:5000 in the browser and load the **synthetic** sample once
  (it works offline, so no surprises).
- [ ] Open the GitHub repo page in a second tab.
- [ ] Share **one window** (the browser or VS Code), not the whole screen, if you can.
- [ ] Careful: `git log` shows your work email in the commit author. Use `git log --oneline` on screen.

---

## 1. What I built (≈1 min)

**Say:**
> "On Day 03 I built a desktop app that analyses 3D microscopy stacks: calibration and
> scale bar, a z-axis profile, and 3D segmentation with object statistics. The Day 04
> task was to take a previous project and give its business logic a web interface.
> So I wrote a Flask web app. Now the same analysis runs in two ways: the old desktop
> app and a new website. Both use exactly the same Python code."

**Show:** the browser at http://127.0.0.1:5000 (live demo, short):
1. Load the **synthetic blobs** sample.
2. Show the calibration (voxel size z/y/x and unit).
3. Click **Analyse** – point at the progress message ("Segmenting 3D objects…").
4. Open the result tabs: Overview → Z-axis profile → Objects.
5. Click a row in the Objects table → the slice viewer jumps to that slice.
   Move the slider / press ← → keys.
6. Download the Markdown report (or CSV).

> "And the old desktop version still works." – optionally run `python run_app.py`
> for a few seconds, or just say it and show the test results in part 5.

---

## 2. How I wrote it: AI, VS Code, git, GitHub (≈1.5 min)

**Say:**
> "I worked in VS Code with Claude (Opus 5.5) as an AI assistant. I did not just say
> 'write me a web app'. I wrote a detailed instruction file first."

**Show:** `day04_website_interface/STACK_ANALYSIS_STUDIO_PROMPT.md`
> "This is the prompt from Day 03. It has the request, the file layout, the analyses,
> known pitfalls, and steps where Claude must stop and wait for my approval.
> For Day 04 I continued in the same way: Claude proposed a plan for the web version,
> I chose the options (more about the choices in part 4), and then Claude wrote and
> tested the code."

**Show:** the Claude chat panel in VS Code (scroll a little through the conversation,
only if it has nothing private), to show the back-and-forth.

**Say about git / GitHub:**
> "I copied the Day 03 folder into `day04_website_interface`, then committed the work and pushed it to GitHub."

**Show:** terminal: `git log --oneline -5`, then the GitHub repo page → `day04_website_interface` folder → the README.

> "What I learned: the AI writes code fast, but I have to decide *what* to build,
> check that it really works, and understand it well enough to explain it."

---

## 3. How the code works (≈2.5 min)

**Say:**
> "There are three layers: the business logic, the server, and the user interface in the browser."

Draw / show this (it's also in `day04_website_interface/README.md`):

```
  BROWSER (UI)                          SERVER (Flask, Python)
  page, charts, tables, slider  ──fetch()──▶  web_app.py routes /api/...
                                ◀─JSON/PNG──    ├─ analysis_service.py  (shared with desktop)
                                                ├─ stack_analysis.py    (the analysis, unchanged)
                                                ├─ reporting.py         (report + CSV, unchanged)
                                                └─ slice_render.py      (one slice → PNG)
```

> "The browser never does the maths. It sends what you typed, and the server sends back
> numbers and pictures."

### a) Getting the data
**Show:** [stack_analysis.py](stack_analysis_studio/stack_analysis.py) – `load_cells3d()` (line 95) and `synthetic_stack()` (line 128).
> "The data is sample data: `cells3d` from scikit-image (real cells, downloaded the first
> time) or a synthetic stack that I generate with numpy, so it works offline."

### b) Processing the data (business logic)
**Show:** [stack_analysis.py](stack_analysis_studio/stack_analysis.py) – `segment_3d()` (line 280), read the docstring:
> "Smooth → threshold → label connected 3D objects → remove small ones → optionally
> split touching objects with watershed. All sizes are in physical units (µm), so the
> result does not depend on voxel size."

**Show:** [analysis_service.py](stack_analysis_studio/analysis_service.py) – `run_analysis()` (line 133):
> "This function runs the whole pipeline: z-profile, segmentation, object measurements.
> It has no Qt and no Flask in it. That's why both apps can call it."

### c) The server
**Show:** [web_app.py](stack_analysis_studio/web_app.py) – the `analyze()` route (around line 251) and `start_job()` (line 116):
> "When I click Analyse, the browser sends a POST to `/api/analyze`. The route checks
> the input, then starts the analysis in a background thread and immediately answers
> with a job id. The job updates its progress message while it runs."

Also mention `get_slice()` (line 232): "This route returns one slice of the stack as a PNG image."

### d) The UI (browser)
**Show:** [static/app.js](stack_analysis_studio/static/app.js) – `api()` (line 51) and `waitForJob()` (line 74):
> "`api()` is a small wrapper around `fetch`. `waitForJob()` asks the server every
> fraction of a second 'is the job finished?' and shows the progress message until the
> result comes back. Then the JavaScript draws the charts and tables."

---

## 4. The choices I made and why (≈1.5 min)

| Choice | Why |
|:--|:--|
| **Flask** for the web app | Small, simple, Python – the analysis is already in Python, so the server can call it directly. |
| **Moved shared logic into `analysis_service.py`** | Input checking was inside the desktop window class (Qt). I moved it to a file with no Qt, so the desktop app and the web app use *the same code* and give the same results. A test checks this. |
| **Server draws slices as PNG instead of napari** | napari is a desktop OpenGL program; it can't run in a browser. Sending a picture of one slice is simple and small. Sending the whole 3D array to the browser would be slow. |
| **Background jobs + polling** | Analysing cells3d takes ~15 seconds. A normal request would freeze the page. With a job id, the page stays responsive and shows progress. |
| **Reused the Day 03 interface** | Same look, less new code. Only the connection changed: Qt WebChannel → HTTP + JSON. |
| **Limited scope** | Kept the core features + downloads. Left out the 3D view and report import – not needed for the assignment. |

**Honest limitations (say one or two):**
- The server keeps **one** workspace, so it is for one person at a time.
- Flask's built-in server is for development; a real deployment would use something like gunicorn.

---

## 5. Proof that both systems work (≈30 s)

**Show:** in the terminal (run it live, or have the output ready):

```bash
python test_web_app.py          # web app: 7/7 passed
python test_stack_analysis.py   # analysis (Day 03)
```

> "There is also a test that checks the web app and the direct Python call give the
> same result, and the Day 03 desktop tests still pass after my change."

---

## 6. Closing line (10 s)

> "So: the same Python business logic, two interfaces – desktop and web. Questions?"

### Likely questions – short answers
- **Why not Django?** Flask is enough for a small app with a few routes; Django adds a lot I don't need.
- **What happens if two people use it?** They share one workspace – they'd see each other's stack. Fix: one workspace per session.
- **What did you write yourself vs. the AI?** I wrote the instructions and made the design decisions; Claude wrote and tested the code; I checked it ran and read the main parts so I can explain them.
- **Why poll instead of WebSockets?** Polling is simpler and enough for one user; WebSockets would add complexity.

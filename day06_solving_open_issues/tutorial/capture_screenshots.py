"""Take the screenshots for USER_GUIDE.md by driving the real desktop app.

It opens Stack Analysis Studio (day05_tests/stack_analysis_studio), opens the biofilm
crop that ships with the repository, runs the analysis with the default settings
and saves one PNG per tutorial step into day06_solving_open_issues/tutorial/img/.

Run it again whenever the app changes, so the guide always matches the app:

    cd day05_tests
    source .venv/bin/activate
    python ../day06_solving_open_issues/tutorial/capture_screenshots.py

Your own app preferences are not touched (a temporary settings file is used).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_DIR = HERE.parents[1] / "day05_tests" / "stack_analysis_studio"
CROP = APP_DIR / "tests" / "data" / "biofilm_crop.ome.tif"
OUT = HERE / "img"

os.environ["STACK_STUDIO_SETTINGS"] = str(Path(tempfile.mkdtemp(prefix="studio_tutorial_")) / "settings.ini")
os.environ.setdefault("QT_API", "pyside6")
sys.path.insert(0, str(APP_DIR))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QFileDialog  # noqa: E402

import app as studio  # noqa: E402


class Driver:
    """Runs JavaScript in the app's page, the way a click would."""

    def __init__(self, window, qapp):
        self.window, self.page, self.app = window, window.web_view.page(), qapp

    def js(self, script, timeout=60):
        box = {}
        self.page.runJavaScript(f"JSON.stringify((() => {{ {script} }})())", 0, lambda r: box.setdefault("r", r))
        end = time.time() + timeout
        while "r" not in box:
            if time.time() > end:
                raise TimeoutError(script)
            self.app.processEvents()
            time.sleep(0.005)
        return None if box["r"] in (None, "", "undefined") else json.loads(box["r"])

    def wait(self, condition, timeout=180):
        end = time.time() + timeout
        while time.time() < end:
            if self.js(f"return Boolean({condition});"):
                return
            self.pause(0.05)
        raise TimeoutError(condition)

    def pause(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            self.app.processEvents()
            time.sleep(0.01)

    def tab(self, label):
        self.js(f"[...document.querySelectorAll('.category-tab')].find(t => t.textContent === {label!r}).click();")
        self.js("document.getElementById('resultsContent').scrollTop = 0; window.scrollTo(0, 0);")

    def shot(self, name):
        self.pause(0.8)  # let napari and the page finish drawing
        image = self.window.grab().toImage()
        if image.width() > 1600:  # Retina screens give 2x images; keep the repo small
            image = image.scaledToWidth(1600, Qt.TransformationMode.SmoothTransformation)
        image.save(str(OUT / f"{name}.png"))
        print(f"  saved img/{name}.png")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    studio.configure_qt()
    from napari.qt import get_qapp

    qapp = get_qapp(app_name="Stack Analysis Studio", org_name="StackAnalysisStudio")
    # The real app asks for a file in a dialog; here the dialog answers with the crop.
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(CROP), ""))
    window = studio.StackAnalyzerWindow()
    window.resize(1600, 960)
    window.show()
    d = Driver(window, qapp)
    d.wait("typeof appSettings !== 'undefined' && appSettings !== null")

    d.shot("01_start")

    d.js("document.getElementById('sidebarToggle').click();")
    d.shot("02_sidebar_open")
    d.js("document.getElementById('sidebarToggle').click();")

    d.js("document.getElementById('binSelect').value = '1'; document.getElementById('openFileButton').click();")
    d.wait("currentStack !== null")
    d.shot("03_file_opened")

    d.js("document.getElementById('analysisForm').scrollIntoView();")
    d.shot("04_settings")

    d.js("currentAnalysis = null; document.getElementById('analysisForm').requestSubmit();")
    d.wait("currentAnalysis !== null")
    d.shot("05_overview")

    d.tab("Z-axis profile")
    d.shot("06_zprofile")

    d.tab("Calibration")
    d.shot("07_calibration")

    d.tab("Segmentation")
    d.shot("08_segmentation")

    d.tab("Objects")
    # Click the biggest object's row: napari jumps to its centre slice.
    d.js("""
      const rows = [...document.querySelectorAll('#resultsContent table.nowrap-table tbody tr')];
      const volume = (tr) => parseFloat(tr.children[1].textContent.replace(/[^0-9.]/g, ''));
      rows.sort((a, b) => volume(b) - volume(a))[0].click();
    """)
    d.shot("09_objects_row_clicked")

    d.tab("Biofilm")
    d.shot("10_biofilm")

    d.js("document.getElementById('backToInput').click();")
    d.js("document.getElementById('view3d').click();")
    d.pause(1.5)
    d.shot("11_view_3d")
    d.js("document.getElementById('view2d').click();")

    d.js("document.getElementById('dataNav').click();")
    d.js("document.getElementById('globalSearch').focus();")
    d.js("const s = document.getElementById('globalSearch'); s.value = 'thickness'; "
         "s.dispatchEvent(new Event('input', {bubbles: true}));")
    d.shot("12_search")
    d.js("document.getElementById('clearSearch').click();")

    d.js("document.getElementById('settingsButton').click();")
    d.shot("13_app_settings")
    d.js("document.getElementById('settingsDialog').close();")

    errors = d.js("return typeof __errors === 'undefined' ? [] : __errors;")
    window.close()
    qapp.processEvents()
    print(f"Done: {len(list(OUT.glob('*.png')))} screenshots in {OUT}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

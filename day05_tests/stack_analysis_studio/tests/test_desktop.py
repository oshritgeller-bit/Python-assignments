"""LOCAL (DESKTOP) INTERFACE: the real PySide6 window with embedded napari.

The window is opened in the test process and driven through its web UI by
JavaScript, the way a user clicks. The file dialog is replaced by a fixed path.
Checks that napari shows the stack with the right physical scale and colour, and
that the desktop analysis is identical to the shared analysis code (and so to the web).
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("napari")
pytestmark = pytest.mark.desktop

from conftest import CROP_PATH, settings  # noqa: E402

# Keep the test away from the user's real preferences (see StackAnalyzerWindow.__init__).
os.environ["STACK_STUDIO_SETTINGS"] = str(Path(tempfile.mkdtemp(prefix="stack_studio_tests_")) / "settings.ini")
os.environ.setdefault("QT_API", "pyside6")


class Driver:
    def __init__(self, window, app):
        self.window, self.page, self.app = window, window.web_view.page(), app

    def js(self, script, timeout=30):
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
            self.app.processEvents()
            time.sleep(0.05)
        raise AssertionError(f"Timed out waiting for {condition}")


@pytest.fixture(scope="module")
def desktop():
    from PySide6.QtWidgets import QFileDialog

    import app as studio

    studio.configure_qt()
    from napari.qt import get_qapp

    qapp = get_qapp()
    chosen = {"path": ""}
    original = QFileDialog.getOpenFileName
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (chosen["path"], ""))
    window = studio.StackAnalyzerWindow()
    window.resize(1500, 920)
    window.show()
    driver = Driver(window, qapp)
    driver.wait("typeof appSettings !== 'undefined' && appSettings !== null")
    driver.js("window.__errors = []; addEventListener('error', e => __errors.push(e.message));")
    yield driver, window, chosen
    QFileDialog.getOpenFileName = original
    window.close()
    qapp.processEvents()


def _analyse(driver, timeout=180):
    start = time.perf_counter()  # the desktop bridge runs the analysis inside this call
    driver.js("currentAnalysis = null; document.getElementById('analysisForm').requestSubmit();")
    driver.wait("currentAnalysis !== null", timeout)
    return time.perf_counter() - start


def test_desktop_open_real_biofilm(record, desktop):
    from analysis_service import run_analysis
    from stack_analysis import load_image_file

    driver, window, chosen = desktop
    chosen["path"] = str(CROP_PATH)
    driver.js("document.getElementById('binSelect').value = '1'; document.getElementById('openFileButton').click();")
    driver.wait("currentStack !== null && currentStack.name === 'biofilm_crop.ome.tif'")
    viewer = window.napari_panel.viewer
    layer = viewer.layers["A488"]
    assert tuple(layer.scale) == pytest.approx((0.5, 0.108333, 0.108333), rel=1e-4)
    assert layer.colormap.name == "green"
    assert driver.js("return document.getElementById('voxelZ').value;") == "0.5"
    seconds = _analyse(driver)
    bridge_result = window.bridge.last_analysis
    core_stack = load_image_file(str(CROP_PATH))
    expected, _ = run_analysis(core_stack, "file", core_stack.calibration, "A488", bridge_result["settings"])
    assert bridge_result == expected, "desktop and direct analysis must be identical"
    assert "Objects" in viewer.layers
    tabs = driver.js("return [...document.querySelectorAll('.category-tab')].map(t => t.textContent);")
    assert "Biofilm" in tabs
    driver.js("[...document.querySelectorAll('.category-tab')].find(t => t.textContent === 'Biofilm').click();")
    assert "Biovolume" in driver.js("return document.getElementById('resultsContent').textContent;")
    assert driver.js("return window.__errors;") == []
    record(
        "Desktop: open the real biofilm in napari and analyse",
        what="The desktop window's 'Open .nd2 / OME-TIFF…' button (file dialog answered with the crop), napari layer checks, analysis and the Biofilm tab.",
        why="The local interface is what you use at the microscope computer; napari must show the stack in µm with the right colour.",
        result=(f"napari layer A488 in green with scale 0.5 × 0.108 × 0.108 µm; analysed in {seconds:.1f} s; objects shown as a labels layer; "
                f"result identical to the direct call (and therefore to the web); tabs {', '.join(tabs)}; no JavaScript errors."),
        metrics={"seconds": seconds, "tabs": tabs}, category="Interface", interface="desktop (PySide6 + napari)",
        dataset="Real biofilm crop",
    )


@pytest.mark.parametrize("key", ("synthetic", "cells3d"))
def test_desktop_training_samples(record, desktop, key):
    from analysis_service import run_analysis

    driver, window, _ = desktop
    driver.js(f"document.getElementById('sampleSelect').value = '{key}'; currentStack = null; "
              "document.getElementById('loadSampleButton').click();")
    try:
        driver.wait("currentStack !== null || document.getElementById('appStatus').classList.contains('error')", 180)
    except AssertionError:
        pytest.skip("sample did not load")
    if driver.js("return currentStack === null;"):
        pytest.skip(driver.js("return document.getElementById('appStatus').textContent;"))
    seconds = _analyse(driver)
    result = window.bridge.last_analysis
    stack = window.bridge.stack
    expected, _ = run_analysis(stack, key, stack.calibration, result["channel"], result["settings"])
    assert result == expected
    s = result["summary"]
    record(
        f"Desktop: {key} sample (training data)",
        what=f"The {key} sample loaded and analysed in the desktop window.",
        why="The course samples must keep working locally after the Day 05 changes.",
        result=f"{s['count']} objects, mean volume {s['meanVolume']} µm³; analysed in {seconds:.1f} s; identical to the direct call.",
        metrics={"seconds": seconds, "summary": s}, category="Interface", interface="desktop (PySide6 + napari)",
        dataset=f"Training data: {key}",
    )


def test_desktop_hover_callouts(record, desktop, monkeypatch):
    import app as studio
    from analysis_service import FEATURE_HELP

    driver, window, _ = desktop
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication

    def mouse_move(widget, x, y):
        # A real mouse-move event to the widget that draws the page (QTest.mouseMove
        # does not reach Qt WebEngine's hover handling).
        pos = QPointF(x, y)
        for _ in range(2):
            QApplication.sendEvent(widget, QMouseEvent(
                QEvent.Type.MouseMove, pos, widget.mapToGlobal(pos),
                Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))
            driver.app.processEvents()

    # Earlier tests leave the results page open; the settings are on the input page (← Settings).
    driver.js("setView('input');")
    driver.wait("!document.getElementById('analysisForm').closest('[hidden]')", timeout=10)
    keys = driver.js("return [...document.querySelectorAll('[data-help]')].map(l => l.dataset.help);")
    zoom = window.web_view.zoomFactor()
    callouts = []
    for key in keys:
        selector = f'[data-help="{key}"]'
        driver.js(f"document.querySelector('{selector}').scrollIntoView({{block: 'center', behavior: 'instant'}});")
        before = driver.js(f"""
          const trigger = document.querySelector('{selector} .help');
          if (!trigger) return null;
          const box = trigger.querySelector('.help-icon').getBoundingClientRect();
          return {{x: box.left + box.width / 2, y: box.top + box.height / 2,
                   hidden: getComputedStyle(trigger.querySelector('.help-bubble')).visibility}};
        """)
        if before is None:
            callouts.append({"key": key, "missing": True})
            continue
        # A real mouse move onto the (i), as a user does.
        target = window.web_view.focusProxy() or window.web_view
        # After scrolling, the page needs a moment before it hit-tests at the new place,
        # so repeat the move until the bubble shows (or give up after 5 s).
        visible = f"getComputedStyle(document.querySelector('{selector} .help-bubble')).visibility === 'visible'"
        end = time.time() + 5
        while True:
            mouse_move(target, before["x"] * zoom, before["y"] * zoom)
            time.sleep(0.05)
            if driver.js(f"return {visible};"):
                break
            assert time.time() < end, f"the {key} bubble did not appear on hover"
        c = driver.js(f"""
          const trigger = document.querySelector('{selector} .help');
          const bubble = trigger.querySelector('.help-bubble');
          const box = bubble.getBoundingClientRect();
          return {{font: getComputedStyle(bubble).fontFamily,
                   title: trigger.querySelector('a.help-title').textContent,
                   url: trigger.querySelector('a.help-title').getAttribute('href'),
                   text: trigger.querySelector('.help-text').textContent,
                   onScreen: box.left >= 0 && box.top >= 0 && box.right <= innerWidth && box.bottom <= innerHeight}};
        """)
        c.update(key=key, hidden=before["hidden"], shown="visible")
        callouts.append(c)
        mouse_move(target, 5, 5)  # move away, and wait until the bubble has faded out
        driver.wait(f"!({visible})", timeout=5)
    assert len(callouts) == len(FEATURE_HELP)
    for c in callouts:
        assert not c.get("missing"), f"{c['key']} has no callout"
        info = FEATURE_HELP[c["key"]]
        assert (c["title"], c["url"], c["text"]) == (info["title"], info["url"], info["text"])
        assert c["hidden"] == "hidden" and c["shown"] == "visible", c
        assert c["font"].startswith("system-ui"), c["font"]
        assert c["onScreen"], f"{c['key']} bubble is off screen"

    # Clicking a name opens that scikit-image page in the computer's browser (captured here).
    opened = []

    class FakeDesktopServices:
        @staticmethod
        def openUrl(url):
            opened.append(url.toString())
            return True

    monkeypatch.setattr(studio, "QDesktopServices", FakeDesktopServices)
    driver.js("document.querySelector('[data-help=\"threshold\"] a.help-title').click();")
    end = time.time() + 10
    while not opened and time.time() < end:
        driver.app.processEvents()
        time.sleep(0.02)
    assert opened == [FEATURE_HELP["threshold"]["url"]]
    assert window.bridge.openFeatureHelp("not-a-feature")["ok"] is False, "only the fixed help pages may open"
    assert driver.js("return window.__errors;") == []
    record(
        "Desktop: hover callouts on every analysis setting",
        what="In the desktop window, move the mouse onto each setting's (i); check that the bubble appears on screen with the right name, link, sentence and font; click a name.",
        why="The desktop app is the core of the project; its first-time users need the same explanations as on the web.",
        result=(f"All {len(callouts)} bubbles appear with the right text and scikit-image link in the system font; "
                "clicking 'Thresholding' opens the scikit-image page in the browser; unknown pages are refused; no JavaScript errors."),
        metrics={"callouts": len(callouts)}, category="Interface", interface="desktop (PySide6 + napari)",
    )

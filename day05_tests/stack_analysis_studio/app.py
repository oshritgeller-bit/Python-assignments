from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_API", "pyside6")

from PySide6.QtCore import QObject, QSettings, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QIcon, QKeySequence, QShortcut
from PySide6.QtQuick import QQuickWindow, QSGRendererInterface
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QSplitter

from analysis_service import (
    DEFAULT_SETTINGS,
    FEATURE_HELP,
    REFERENCES,
    SAMPLE_LABELS,
    import_note,
    parse_analysis_settings,
    parse_calibration,
    parse_channel,
    parse_object,
    run_analysis,
    safe_name,
)
from napari_panel import NapariPanel
from reporting import build_analysis_markdown, read_analysis_markdown, write_objects_csv
from stack_analysis import (
    PEAK_SEARCH,
    SAMPLES,
    SUBSTRATE_SIDES,
    THRESHOLD_METHODS,
    UNITS,
    Calibration,
    StackData,
    calibration_summary,
    load_image_file,
)

BIN_CHOICES = (1, 2, 4)
DEFAULT_FONT_SIZE = 12


APP_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


class BridgeObject(QObject):
    """Slots called from JavaScript; each returns a JSON string."""

    systemThemeChanged = Signal(str)
    sliceChanged = Signal(int)

    def __init__(self, owner: AnalysisBridge, parent: QObject) -> None:
        super().__init__(parent)
        self.owner = owner

    @Slot(result=str)
    def getInitialState(self) -> str:
        return self.owner._json(self.owner.initial_state())

    @Slot(str, result=str)
    def loadSample(self, key: str) -> str:
        return self.owner._json(self.owner.loadSample(key))

    @Slot(int, result=str)
    def openImageFile(self, bin_xy: int) -> str:
        return self.owner._json(self.owner.openImageFile(bin_xy))

    @Slot(result=str)
    def clearStack(self) -> str:
        return self.owner._json(self.owner.clearStack())

    @Slot(str, result=str)
    def setCalibration(self, calibration_json: str) -> str:
        return self.owner._json(self.owner.setCalibration(calibration_json))

    @Slot(str, result=str)
    def setDisplay(self, display_json: str) -> str:
        return self.owner._json(self.owner.setDisplay(display_json))

    @Slot(int, result=str)
    def goToSlice(self, index: int) -> str:
        return self.owner._json(self.owner.goToSlice(index))

    @Slot(result=str)
    def resetView(self) -> str:
        return self.owner._json(self.owner.resetView())

    @Slot(str, result=str)
    def analyzeStack(self, settings_json: str) -> str:
        return self.owner._json(self.owner.analyzeStack(settings_json))

    @Slot(result=str)
    def saveScreenshot(self) -> str:
        return self.owner._json(self.owner.saveScreenshot())

    @Slot(result=str)
    def openAnalysis(self) -> str:
        return self.owner._json(self.owner.openAnalysis())

    @Slot(str, result=str)
    def exportAnalysis(self, name: str) -> str:
        return self.owner._json(self.owner.exportAnalysis(name))

    @Slot(str, result=str)
    def exportObjectsCsv(self, name: str) -> str:
        return self.owner._json(self.owner.exportObjectsCsv(name))

    @Slot(str, result=str)
    def saveSettings(self, settings_json: str) -> str:
        return self.owner._json(self.owner.saveSettings(settings_json))

    @Slot(str, result=str)
    def setTheme(self, mode: str) -> str:
        return self.owner._json(self.owner.setTheme(mode))

    @Slot(str, result=str)
    def openReference(self, reference: str) -> str:
        return self.owner._json(self.owner.openReference(reference))

    @Slot(str, result=str)
    def openFeatureHelp(self, key: str) -> str:
        return self.owner._json(self.owner.openFeatureHelp(key))

    @Slot(result=bool)
    def toggleMaximized(self) -> bool:
        return self.owner.window.toggleMaximized()

    @Slot(result=bool)
    def toggleFullScreen(self) -> bool:
        return self.owner.window.toggleFullScreen()


class AnalysisBridge:
    """Application state and the Python operations exposed to the web interface."""

    def __init__(self, window: StackAnalyzerWindow) -> None:
        self.window = window
        self.settings = window.settings
        self.panel = window.napari_panel
        self.stack: StackData | None = None
        self.sample_key = ""
        self.calibration: Calibration | None = None
        self.last_analysis: dict[str, object] | None = None
        self.bridge_object = BridgeObject(self, window)
        self.panel.zChanged.connect(self.bridge_object.sliceChanged)
        QApplication.instance().styleHints().colorSchemeChanged.connect(
            self._on_system_color_scheme_changed
        )

    @staticmethod
    def _json(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, allow_nan=False)

    def initial_state(self) -> dict[str, object]:
        categories = {
            key: self._setting_enabled(f"categories/{key}", True)
            for key in StackAnalyzerWindow.CATEGORY_LABELS
        }
        categories["overview"] = True
        return {
            "themeMode": self.settings.value("theme_mode", "Dark"),
            "effectiveTheme": self._effective_theme(),
            "fontSize": self._font_size(),
            "startMaximized": self._setting_enabled("start_maximized", True),
            "fullScreen": self._setting_enabled("full_screen", False),
            "enableReferenceLinks": self._setting_enabled("enable_reference_links", False),
            "categories": categories,
            "categoryLabels": StackAnalyzerWindow.CATEGORY_LABELS,
            "samples": [{"key": key, "label": SAMPLE_LABELS[key]} for key in SAMPLES],
            "units": list(UNITS),
            "methods": list(THRESHOLD_METHODS),
            "peakSearch": list(PEAK_SEARCH),
            "substrateSides": list(SUBSTRATE_SIDES),
            "binChoices": list(BIN_CHOICES),
            "defaults": DEFAULT_SETTINGS,
            "featureHelp": FEATURE_HELP,
        }

    # ------------------------------------------------------------------ stack

    def _stack_payload(self) -> dict[str, object]:
        assert self.stack is not None and self.calibration is not None
        return {
            "key": self.sample_key,
            "name": self.stack.name,
            "source": self.stack.source,
            "shape": list(self.stack.shape),
            "channels": list(self.stack.channels),
            "defaultChannel": self.stack.default_channel,
            "notes": list(self.stack.notes),
            "calibration": calibration_summary(self.stack, self.calibration),
            "originalCalibration": self.stack.calibration.to_dict(),
            "currentSlice": self.panel.current_slice,
            "display": self._display_state(),
        }

    def _display_state(self) -> dict[str, object]:
        return {
            "scaleBar": self.panel.scale_bar_visible,
            "ndisplay": int(self.panel.viewer.dims.ndisplay),
        }

    def loadSample(self, key: str) -> dict[str, object]:
        loader = SAMPLES.get(key)
        if loader is None:
            return {"ok": False, "error": "Choose one of the listed samples."}
        try:
            stack = loader()
        except (RuntimeError, OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        self.stack = stack
        self.sample_key = key
        self.calibration = stack.calibration
        self.last_analysis = None
        self.panel.show_stack(stack, self.calibration)
        return {"ok": True, "stack": self._stack_payload()}

    def openImageFile(self, bin_xy: int) -> dict[str, object]:
        path, _ = QFileDialog.getOpenFileName(
            self.window,
            "Open microscope z-stack",
            "",
            "Microscope z-stacks (*.nd2 *.tif *.tiff);;All files (*)",
        )
        if not path:
            return {"ok": False, "cancelled": True}
        return self.loadFile(path, bin_xy)

    def loadFile(self, path: str, bin_xy: int = 1) -> dict[str, object]:
        """Open a .nd2 / OME-TIFF z-stack; the calibration comes from the file's metadata."""
        if bin_xy not in BIN_CHOICES or isinstance(bin_xy, bool):
            return {"ok": False, "error": "Binning must be 1, 2 or 4."}
        try:
            stack = load_image_file(path, bin_xy)
        except (ValueError, OSError, MemoryError) as exc:
            return {"ok": False, "error": str(exc)}
        self.stack = stack
        self.sample_key = "file"
        self.calibration = stack.calibration
        self.last_analysis = None
        self.panel.show_stack(stack, self.calibration)
        return {"ok": True, "stack": self._stack_payload()}

    def clearStack(self) -> dict[str, object]:
        had_stack = self.stack is not None
        self.stack = None
        self.sample_key = ""
        self.calibration = None
        self.last_analysis = None
        self.panel.clear()
        return {"ok": True, "cleared": had_stack}

    def setCalibration(self, calibration_json: str) -> dict[str, object]:
        if self.stack is None:
            return {"ok": False, "error": "Load a stack before changing its calibration."}
        try:
            values = parse_object(calibration_json, "calibration")
            calibration = parse_calibration(values)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        # Physical values (volumes, depths) in an old analysis would be stale.
        cleared = self.last_analysis is not None
        self.calibration = calibration
        self.last_analysis = None
        self.panel.set_calibration(calibration)
        return {"ok": True, "stack": self._stack_payload(), "analysisCleared": cleared}

    def setDisplay(self, display_json: str) -> dict[str, object]:
        if self.stack is None:
            return {"ok": False, "error": "Load a stack first."}
        try:
            values = parse_object(display_json, "display settings")
            if "scaleBar" in values:
                if not isinstance(values["scaleBar"], bool):
                    raise ValueError("Scale bar must be on or off.")
                self.panel.set_scale_bar_visible(values["scaleBar"])
            if "ndisplay" in values:
                if values["ndisplay"] not in (2, 3) or isinstance(values["ndisplay"], bool):
                    raise ValueError("Display must be 2D or 3D.")
                self.panel.set_ndisplay(values["ndisplay"])
        except ValueError as exc:
            return {"ok": False, "error": str(exc), "display": self._display_state()}
        return {"ok": True, "display": self._display_state()}

    def goToSlice(self, index: int) -> dict[str, object]:
        if self.stack is None:
            return {"ok": False, "error": "Load a stack first."}
        return {"ok": True, "slice": self.panel.go_to_slice(index)}

    def resetView(self) -> dict[str, object]:
        if self.stack is None:
            return {"ok": False, "error": "Load a stack first."}
        self.panel.reset_view()
        return {"ok": True}

    # --------------------------------------------------------------- analysis

    def analyzeStack(self, settings_json: str) -> dict[str, object]:
        if self.stack is None or self.calibration is None:
            return {"ok": False, "error": "Load a stack before analysing it."}
        try:
            values = parse_object(settings_json, "analysis settings")
            channel = parse_channel(self.stack, values)
            settings = parse_analysis_settings(values)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        return self._run_analysis(channel, settings)

    def _run_analysis(self, channel: str, settings: dict[str, object]) -> dict[str, object]:
        assert self.stack is not None and self.calibration is not None
        try:
            analysis, labels = run_analysis(
                self.stack, self.sample_key, self.calibration, channel, settings
            )
        except (ValueError, MemoryError) as exc:
            return {"ok": False, "error": str(exc)}
        self.last_analysis = analysis
        self.panel.set_labels(labels)
        return {"ok": True, "analysis": analysis, "stack": self._stack_payload()}

    # ------------------------------------------------------------------ files

    def saveScreenshot(self) -> dict[str, object]:
        if self.stack is None:
            return {"ok": False, "error": "Load a stack before saving a screenshot."}
        path, _ = QFileDialog.getSaveFileName(
            self.window,
            "Save napari screenshot",
            f"{safe_name(self.stack.name, 'stack')}_view.png",
            "PNG image (*.png)",
        )
        if not path:
            return {"ok": False, "cancelled": True}
        if Path(path).suffix.lower() != ".png":
            path += ".png"
        try:
            self.panel.save_screenshot(path)
        except (OSError, ValueError, RuntimeError) as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "message": f"Screenshot saved to {path}"}

    def openAnalysis(self) -> dict[str, object]:
        path, _ = QFileDialog.getOpenFileName(
            self.window,
            "Import analysis",
            "",
            "Stack Analysis Studio Markdown (*.md);;All files (*)",
        )
        if not path:
            return {"ok": False, "cancelled": True}
        return self.importAnalysisFile(path)

    def importAnalysisFile(self, path: str) -> dict[str, object]:
        """Validate the file, reload its sample and recalibrate, then re-run the analysis."""
        try:
            imported = read_analysis_markdown(path)
            stored_cal = imported["calibration"]
            calibration = Calibration(
                float(stored_cal["z"]), float(stored_cal["y"]), float(stored_cal["x"]), stored_cal["unit"]
            )
            settings = parse_analysis_settings(imported["settings"])
        except (OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
            return {"ok": False, "error": str(exc)}
        if imported["sample"] == "file":
            return {"ok": False, "error": "This report was made from a microscope file. Open that file, then analyse it again with the settings listed in the report."}
        loaded = self.loadSample(imported["sample"])
        if not loaded.get("ok"):
            return loaded
        assert self.stack is not None
        if imported["channel"] not in self.stack.channels:
            return {"ok": False, "error": f"Channel '{imported['channel']}' is not in this sample."}
        self.calibration = calibration
        self.panel.set_calibration(calibration)
        result = self._run_analysis(imported["channel"], settings)
        if result.get("ok"):
            stored_count = imported["segmentation"].get("objectCount")
            new_count = result["analysis"]["segmentation"]["objectCount"]
            result["importNote"] = import_note(stored_count, new_count)
        return result

    def exportAnalysis(self, name: str) -> dict[str, object]:
        if self.last_analysis is None:
            return {"ok": False, "error": "Run an analysis before exporting it."}
        path, _ = QFileDialog.getSaveFileName(
            self.window,
            "Export analysis",
            f"{safe_name(name, 'Stack')}.md",
            "Markdown analysis (*.md)",
        )
        if not path:
            return {"ok": False, "cancelled": True}
        if Path(path).suffix.lower() != ".md":
            path += ".md"
        try:
            Path(path).write_text(build_analysis_markdown(self.last_analysis), encoding="utf-8")
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "message": f"Analysis exported to {path}"}

    def exportObjectsCsv(self, name: str) -> dict[str, object]:
        if self.last_analysis is None:
            return {"ok": False, "error": "Run an analysis before exporting objects."}
        path, _ = QFileDialog.getSaveFileName(
            self.window,
            "Export objects table",
            f"{safe_name(name, 'Stack')}_objects.csv",
            "CSV table (*.csv)",
        )
        if not path:
            return {"ok": False, "cancelled": True}
        if Path(path).suffix.lower() != ".csv":
            path += ".csv"
        try:
            write_objects_csv(path, self.last_analysis)
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "message": f"Objects exported to {path}"}

    # --------------------------------------------------------------- settings

    def saveSettings(self, settings_json: str) -> dict[str, object]:
        try:
            values = parse_object(settings_json, "settings")
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        font_size = values.get("fontSize", self._font_size())
        if type(font_size) is not int or not 8 <= font_size <= 24:
            return {"ok": False, "error": "Font size must be from 8 to 24."}
        start_maximized = values.get("startMaximized", True)
        if not isinstance(start_maximized, bool):
            return {"ok": False, "error": "Startup window preference must be true or false."}
        full_screen = values.get("fullScreen", False)
        if not isinstance(full_screen, bool):
            return {"ok": False, "error": "Full-screen preference must be true or false."}
        enable_reference_links = values.get(
            "enableReferenceLinks", self._setting_enabled("enable_reference_links", False)
        )
        if not isinstance(enable_reference_links, bool):
            return {"ok": False, "error": "Reference links must be true or false."}
        categories = values.get("categories", {})
        if not isinstance(categories, dict):
            return {"ok": False, "error": "Result categories must be an object."}
        if any(
            key not in StackAnalyzerWindow.CATEGORY_LABELS or not isinstance(enabled, bool)
            for key, enabled in categories.items()
        ):
            return {"ok": False, "error": "Each result category must have a valid boolean setting."}
        self.settings.setValue("font_size", font_size)
        self.settings.setValue("start_maximized", start_maximized)
        self.settings.setValue("full_screen", full_screen)
        self.settings.setValue("enable_reference_links", enable_reference_links)
        for key in StackAnalyzerWindow.CATEGORY_LABELS:
            if key != "overview" and key in categories:
                self.settings.setValue(f"categories/{key}", bool(categories[key]))
        self.window.applyWindowMode(full_screen, start_maximized)
        self.window.applyFontSize(font_size)
        return {"ok": True, "settings": self.initial_state()}

    def openReference(self, reference: str) -> dict[str, object]:
        if not self._setting_enabled("enable_reference_links", False):
            return {"ok": False, "error": "Enable reference links in Settings first."}
        url = REFERENCES.get(reference)
        if url is None:
            return {"ok": False, "error": "This reference is not available."}
        if not QDesktopServices.openUrl(QUrl(url)):
            return {"ok": False, "error": "The reference could not be opened in a browser."}
        return {"ok": True}

    def openFeatureHelp(self, key: str) -> dict[str, object]:
        # Only the fixed scikit-image pages in FEATURE_HELP can be opened, so the
        # page cannot ask the app to open an arbitrary address.
        help_entry = FEATURE_HELP.get(key)
        if help_entry is None:
            return {"ok": False, "error": "This help page is not available."}
        if not QDesktopServices.openUrl(QUrl(help_entry["url"])):
            return {"ok": False, "error": "The help page could not be opened in a browser."}
        return {"ok": True}

    def setTheme(self, mode: str) -> dict[str, object]:
        if mode not in {"Dark", "Light", "System"}:
            return {"ok": False, "error": "Choose Dark, Light, or System theme."}
        self.settings.setValue("theme_mode", mode)
        effective = self._effective_theme()
        self.panel.set_theme(effective)
        return {"ok": True, "themeMode": mode, "effectiveTheme": effective}

    def _setting_enabled(self, key: str, default: bool) -> bool:
        value = self.settings.value(key, default)
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "on"}

    def _font_size(self) -> int:
        try:
            size = int(self.settings.value("font_size", str(DEFAULT_FONT_SIZE)))
        except (TypeError, ValueError):
            return DEFAULT_FONT_SIZE
        return min(24, max(8, size))

    def _effective_theme(self) -> str:
        mode = self.settings.value("theme_mode", "Dark")
        if mode in {"Dark", "Light"}:
            return str(mode).lower()
        scheme = QApplication.instance().styleHints().colorScheme()
        if scheme == Qt.ColorScheme.Light:
            return "light"
        if scheme == Qt.ColorScheme.Dark:
            return "dark"
        window_color = QApplication.instance().palette().window().color()
        return "dark" if window_color.lightness() < 128 else "light"

    def _on_system_color_scheme_changed(self, _scheme) -> None:
        if self.settings.value("theme_mode", "Dark") == "System":
            theme = self._effective_theme()
            self.panel.set_theme(theme)
            self.bridge_object.systemThemeChanged.emit(theme)


class StackAnalyzerWindow(QMainWindow):
    CATEGORY_LABELS = {
        "overview": "Overview",
        "zprofile": "Z-axis profile",
        "calibration": "Calibration",
        "segmentation": "Segmentation",
        "objects": "Objects",
        "biofilm": "Biofilm",
    }

    def __init__(self) -> None:
        super().__init__()
        # STACK_STUDIO_SETTINGS (an .ini path) keeps tests away from the user's real
        # preferences: QSettings(org, app) always uses the native store (a plist on
        # macOS) and ignores QSettings.setDefaultFormat.
        settings_file = os.environ.get("STACK_STUDIO_SETTINGS")
        self.settings = (
            QSettings(settings_file, QSettings.Format.IniFormat)
            if settings_file
            else QSettings("StackAnalysisStudio", "Desktop")
        )
        self.setWindowTitle("Stack Analysis Studio")
        self.setWindowIcon(QIcon(str(APP_ROOT / "app_icon.svg")))
        self.resize(1600, 960)
        self.setMinimumSize(1100, 680)

        # Web UI on the left, embedded napari on the right.
        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.web_view = QWebEngineView(splitter)
        self.napari_panel = NapariPanel(splitter)
        splitter.addWidget(self.web_view)
        splitter.addWidget(self.napari_panel)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 6)
        splitter.setSizes([720, 880])
        splitter.setChildrenCollapsible(False)
        self.setCentralWidget(splitter)

        self.bridge = AnalysisBridge(self)
        self.napari_panel.set_theme(self.bridge._effective_theme())
        # The channel is parented to the page it serves; never swap the page out
        # from under it (that crashes Qt WebEngine).
        page = self.web_view.page()
        self.web_channel = QWebChannel(page)
        self.web_channel.registerObject("bridge", self.bridge.bridge_object)
        page.setWebChannel(self.web_channel)
        page_path = (APP_ROOT / "web" / "index.html").resolve()
        self.web_view.load(QUrl.fromLocalFile(str(page_path)))
        self.applyFontSize(self.bridge._font_size())

        shortcut = QShortcut(QKeySequence("F11"), self)
        shortcut.activated.connect(self.toggleFullScreen)

    def showInitial(self) -> None:
        if self.bridge._setting_enabled("full_screen", False):
            self.showFullScreen()
        elif self.bridge._setting_enabled("start_maximized", True):
            self.showMaximized()
        else:
            self.show()

    def toggleMaximized(self) -> bool:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        return self.isMaximized()

    def toggleFullScreen(self) -> bool:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
        return self.isFullScreen()

    def applyFontSize(self, font_size: int) -> None:
        # Zoom the whole page (text, boxes and sidebar together) instead of only the
        # root font size: fixed-width elements then grow with their text and nothing
        # is cut off. 12 pt is the default size, so it means 100 %.
        self.web_view.setZoomFactor(font_size / DEFAULT_FONT_SIZE)

    def applyWindowMode(self, full_screen: bool, start_maximized: bool) -> None:
        if full_screen:
            self.showFullScreen()
        elif start_maximized:
            self.showMaximized()
        else:
            self.showNormal()


def configure_qt() -> None:
    """Graphics setup that must happen before the QApplication exists."""
    # Both QtWebEngine and napari's OpenGL canvas need shared contexts.
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    # napari's canvas is a QOpenGLWidget, so the whole window composites with
    # OpenGL. QWebEngineView is a QQuickWidget that defaults to Metal/Direct3D,
    # and then renders nothing beside napari, so Qt Quick must use OpenGL too.
    QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.OpenGL)


def main() -> int:
    configure_qt()
    from napari.qt import get_qapp

    # get_qapp registers napari's icon resources (missing icons otherwise).
    # Passing our icon makes the Dock/taskbar show it instead of napari's logo.
    app = get_qapp(
        app_name="Stack Analysis Studio",
        org_name="StackAnalysisStudio",
        icon=str(APP_ROOT / "app_icon.svg"),
    )
    window = StackAnalyzerWindow()
    window.showInitial()
    return app.exec()

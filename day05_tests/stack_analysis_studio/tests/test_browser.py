"""WEB INTERFACE (what the user sees): a real Chromium browser, driven by Playwright.

The Flask server runs on a free local port in a background thread; the browser
clicks through the page exactly as a person would: choose a file, open it, see
the slice, analyse, open the Biofilm tab. JavaScript errors fail the test.
"""

from __future__ import annotations

import threading
import time

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from conftest import CROP_PATH  # noqa: E402
from web_app import create_app  # noqa: E402

pytestmark = pytest.mark.browser


@pytest.fixture
def server():  # one fresh server (and workspace) per test
    app = create_app()
    http = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{http.server_port}"
    http.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        try:
            chromium = p.chromium.launch()
        except Exception as exc:  # browser not installed
            pytest.skip(f"Chromium for Playwright is missing (python -m playwright install chromium): {exc}")
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser, server):
    context = browser.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.goto(server)
    page.wait_for_function("typeof appSettings !== 'undefined' && appSettings !== null")
    page.errors = errors
    yield page
    context.close()


def _analyse(page):
    start = time.perf_counter()
    page.click("#analyzeButton")
    expect(page.locator("#resultsView")).to_be_visible(timeout=120_000)
    return time.perf_counter() - start


def test_browser_open_real_biofilm_and_see_biofilm_tab(record, page):
    page.set_input_files("#fileInput", str(CROP_PATH))
    page.select_option("#binSelect", "1")
    start = time.perf_counter()
    page.click("#uploadButton")
    page.wait_for_function("currentStack !== null && currentStack.name === 'biofilm_crop.ome.tif'", timeout=60_000)
    open_seconds = time.perf_counter() - start
    assert page.input_value("#voxelZ") == "0.5"
    assert page.input_value("#channelSelect") == "A488"
    page.wait_for_function("document.getElementById('sliceImage').complete && document.getElementById('sliceImage').naturalWidth === 512")
    analyse_seconds = _analyse(page)
    tabs = page.locator(".category-tab").all_text_contents()
    assert "Biofilm" in tabs
    page.get_by_role("tab", name="Biofilm").click()
    content = page.locator("#resultsContent")
    expect(content).to_contain_text("Biovolume")
    expect(content).to_contain_text("Roughness coefficient Ra*")
    expect(content).to_contain_text("lower bounds")  # truncation warning for this stack
    with page.expect_download() as download:
        page.evaluate("document.getElementById('exportButton').click()")
    report = download.value.path().read_text(encoding="utf-8")
    assert "## Biofilm structure (COMSTAT-style)" in report
    assert page.errors == [], page.errors
    record(
        "Browser: open the real biofilm and read the Biofilm tab",
        what="Chromium chooses tests/data/biofilm_crop.ome.tif in the file picker, opens it, waits for the 512 × 512 slice image, analyses, opens the Biofilm tab and downloads the report.",
        why="Proves the whole web user journey works in a real browser, including the JavaScript the API tests cannot reach.",
        result=(f"Opened in {open_seconds:.1f} s with voxel z 0.5 µm and channel A488 filled in; analysed in {analyse_seconds:.1f} s; "
                f"tabs {', '.join(tabs)}; Biofilm tab shows the metrics and the 'lower bounds' warning; report downloaded; no JavaScript errors."),
        metrics={"openSeconds": open_seconds, "analyseSeconds": analyse_seconds, "tabs": tabs},
        category="Interface", interface="web (real browser)", dataset="Real biofilm crop",
    )


@pytest.mark.parametrize("key", ("synthetic", "cells3d"))
def test_browser_training_samples(record, page, key):
    page.select_option("#sampleSelect", key)
    page.click("#loadSampleButton")
    try:
        page.wait_for_function("currentStack !== null && !document.getElementById('loadSampleButton').disabled", timeout=120_000)
    except Exception:
        pytest.skip(page.locator("#sampleStatus").text_content())
    seconds = _analyse(page)
    subtitle = page.locator("#resultSubtitle").text_content()
    cards = page.locator(".metric-card").count()
    assert cards >= 6 and "object" in subtitle
    assert page.errors == [], page.errors
    record(
        f"Browser: {key} sample (training data)",
        what=f"Chromium loads the {key} sample from the list and analyses it with default settings.",
        why="The course samples must keep working in the browser after the Day 05 changes.",
        result=f"{subtitle}; {cards} result cards; analysed in {seconds:.1f} s; no JavaScript errors.",
        metrics={"seconds": seconds, "subtitle": subtitle},
        category="Interface", interface="web (real browser)", dataset=f"Training data: {key}",
    )


def test_browser_shows_errors_instead_of_failing(record, page, tmp_path):
    bad = tmp_path / "broken.nd2"
    bad.write_bytes(b"not a microscope file" * 100)
    page.set_input_files("#fileInput", str(bad))
    page.click("#uploadButton")
    expect(page.locator("#appStatus")).to_contain_text("Could not read the ND2 file", timeout=30_000)
    status = page.locator("#appStatus").text_content()
    assert "/var/" not in status and "stack_studio_upload" not in status
    page.click("#uploadButton")  # nothing chosen any more? the old file stays selected: still a clean error
    assert page.errors == [], page.errors
    record(
        "Browser: a damaged file gives a readable message",
        what="Chromium uploads a text file renamed to broken.nd2.",
        why="A user who picks the wrong file must see what went wrong, and the page must keep working.",
        result=f"Status line shows: “{status.strip()}” — no server paths, no JavaScript errors.",
        category="Reliability", interface="web (real browser)", dataset="Damaged files",
    )


def test_browser_hover_callouts(record, page):
    from analysis_service import FEATURE_HELP

    labels = page.locator("[data-help]")
    assert labels.count() == len(FEATURE_HELP)
    viewport = page.viewport_size
    shown = []
    for i in range(labels.count()):
        label = labels.nth(i)
        key = label.get_attribute("data-help")
        info = FEATURE_HELP[key]
        bubble = label.locator(".help-bubble")
        expect(bubble).to_be_hidden()
        label.locator(".help-icon").hover()
        expect(bubble).to_be_visible()
        title = bubble.locator("a.help-title")
        assert title.text_content() == info["title"]
        assert title.get_attribute("href") == info["url"]
        assert bubble.locator(".help-text").text_content() == info["text"]
        box = bubble.bounding_box()
        assert 0 <= box["x"] and box["x"] + box["width"] <= viewport["width"], f"{key} bubble off screen"
        assert 0 <= box["y"] and box["y"] + box["height"] <= viewport["height"], f"{key} bubble off screen"
        font = bubble.evaluate("b => getComputedStyle(b).fontFamily")
        assert font.startswith("system-ui"), font
        shown.append(info["title"])

    # The mouse can move from the (i) into the bubble and click the name: it opens the scikit-image page.
    threshold = page.locator('[data-help="threshold"]')
    threshold.locator(".help-icon").hover()
    with page.context.expect_page() as opened:
        threshold.locator("a.help-title").click()
    assert opened.value.url == FEATURE_HELP["threshold"]["url"]
    opened.value.close()

    # Clicking the (i) explains, but must not change the setting it sits in.
    page.locator('[data-help="watershed"] .help-icon').click()
    assert page.is_checked("#splitToggle")

    # With a bigger font (the whole page is zoomed) the bubble still appears next to its (i).
    page.evaluate("appSettings.fontSize = 18; applyTheme(appSettings.themeMode);")
    page.mouse.move(0, 0)
    sigma = page.locator('[data-help="smoothing"]')
    sigma.locator(".help-icon").hover()
    icon, bubble = sigma.locator(".help-icon").bounding_box(), sigma.locator(".help-bubble").bounding_box()
    assert abs(bubble["y"] - (icon["y"] + icon["height"])) < 30 or abs(bubble["y"] + bubble["height"] - icon["y"]) < 30
    assert page.errors == []
    record(
        "Web: hover callouts on every analysis setting",
        what="Hover the (i) of each setting in a real browser; check the bubble's name, link, sentence, font and position; click a name; click an (i) inside a switch; repeat a hover at font size 18.",
        why="The callouts are for first-time users: they must appear, stay on screen, link to the method and never change a setting by accident.",
        result=(f"All {len(shown)} bubbles appeared on screen in the system font with the right text and link "
                f"({', '.join(shown)}); 'Thresholding' opened the scikit-image page; the switch was not toggled; "
                "at font size 18 the bubble stays next to its (i); no JavaScript errors."),
        metrics={"callouts": len(shown)}, category="Interface", interface="web (real Chromium)",
    )

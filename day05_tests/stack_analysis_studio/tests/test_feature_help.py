"""HOVER CALLOUTS: every image-analysis setting explains itself.

Each setting has an (i) with a bubble: the algorithm's name, linked to its
scikit-image page, and one sentence on why it matters. The texts live once, in
``analysis_service.FEATURE_HELP``; these tests check that the content is complete
and that both interfaces (desktop page and web template) wire every setting to it.
The hover itself is tested in a real browser (test_browser.py) and in the desktop
window (test_desktop.py).
"""

from __future__ import annotations

import re
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

import pytest

from analysis_service import FEATURE_HELP

APP = Path(__file__).resolve().parents[1]
PAGES = {"desktop": APP / "web" / "index.html", "web": APP / "templates" / "index.html"}

# The image-analysis controls (the element id) and the callout each must have.
# Channel and substrate side are choices about the data, not algorithms, so they have none.
EXPECTED = {
    "binSelect": "binning",
    "methodSelect": "threshold",
    "manualThreshold": "manual-threshold",
    "sigmaInput": "smoothing",
    "minVolumeInput": "min-volume",
    "minDistanceInput": "min-distance",
    "peakSearchSelect": "seeds",
    "splitToggle": "watershed",
}


class _HelpLabels(HTMLParser):
    """Collects {control id: data-help key} from <label for=... data-help=...>."""

    def __init__(self):
        super().__init__()
        self.found: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "label" and "data-help" in attrs:
            self.found[attrs.get("for", "")] = attrs["data-help"]


def _help_labels(page: Path) -> dict[str, str]:
    parser = _HelpLabels()
    parser.feed(page.read_text(encoding="utf-8"))
    return parser.found


def test_every_callout_has_a_name_one_sentence_and_a_scikit_image_link(record):
    problems = []
    for key, entry in FEATURE_HELP.items():
        if set(entry) != {"title", "text", "url"}:
            problems.append(f"{key}: fields {sorted(entry)}")
        if not entry.get("title", "").strip():
            problems.append(f"{key}: no title")
        text = entry.get("text", "").strip()
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if s]
        if len(sentences) != 1 or not text.endswith("."):
            problems.append(f"{key}: must be exactly one sentence, got {text!r}")
        if not entry.get("url", "").startswith("https://scikit-image.org/docs/"):
            problems.append(f"{key}: link is not a scikit-image page: {entry.get('url')}")
    assert not problems, problems
    # The wording asked for, word for word.
    assert FEATURE_HELP["threshold"] == {
        "title": "Thresholding",
        "text": "Thresholding is used to create a binary image from a grayscale image.",
        "url": "https://scikit-image.org/docs/0.25.x/auto_examples/segmentation/plot_thresholding.html",
    }
    record(
        "Callouts: a name, one sentence and a scikit-image link each",
        what=f"The {len(FEATURE_HELP)} callout texts in FEATURE_HELP: fields, one sentence each, link to scikit-image.",
        why="A first-time user should learn in one sentence why a setting matters, and find the method's documentation in one click.",
        result=f"All {len(FEATURE_HELP)} callouts complete: {', '.join(e['title'] for e in FEATURE_HELP.values())}.",
        metrics={"callouts": len(FEATURE_HELP)}, category="Interface", interface="desktop + web",
    )


@pytest.mark.parametrize("interface", sorted(PAGES))
def test_every_analysis_setting_has_its_callout(record, interface):
    found = _help_labels(PAGES[interface])
    assert found == EXPECTED, f"{interface} page: expected {EXPECTED}, found {found}"
    assert set(found.values()) == set(FEATURE_HELP), "every callout text must be used, and only those"
    record(
        f"Callouts: every analysis setting has one ({interface})",
        what=f"The {interface} page's labels with a data-help attribute, compared with the list of image-analysis settings.",
        why="A setting without a callout would be the one nobody understands; an unused text would be dead content.",
        result=f"All {len(EXPECTED)} settings ({', '.join(EXPECTED)}) are wired to their callout; no callout is unused.",
        metrics={"settings": len(found)}, category="Interface", interface=interface,
    )


def test_web_server_sends_the_callouts(record):
    from web_app import create_app

    config = create_app().test_client().get("/api/state").get_json()["config"]
    assert config["featureHelp"] == FEATURE_HELP
    record(
        "Callouts: the web server sends the texts to the browser",
        what="GET /api/state → config.featureHelp.",
        why="The browser builds the bubbles from this, so both interfaces show the same words.",
        result=f"The server sends all {len(FEATURE_HELP)} callouts, identical to FEATURE_HELP.",
        category="Interface", interface="web (Flask API)",
    )


@pytest.mark.network
def test_callout_links_open(record):
    broken = []
    for key, entry in FEATURE_HELP.items():
        page_url, _, anchor = entry["url"].partition("#")
        try:
            with urllib.request.urlopen(urllib.request.Request(page_url, headers={"User-Agent": "stack-analysis-studio-tests"}), timeout=20) as response:
                html = response.read().decode("utf-8", "replace")
        except OSError as exc:
            if isinstance(exc, urllib.error.HTTPError):
                broken.append(f"{key}: HTTP {exc.code}")
                continue
            pytest.skip(f"No internet: {exc}")
        if anchor and f'id="{anchor}"' not in html:
            broken.append(f"{key}: section #{anchor} not found")
    assert not broken, broken
    record(
        "Callouts: every scikit-image link opens",
        what="Each callout link is downloaded; for links to a section (#...), that section must exist on the page.",
        why="A link that leads nowhere is worse than no link.",
        result=f"All {len(FEATURE_HELP)} pages open and every linked section exists.",
        category="Interface", interface="desktop + web",
    )

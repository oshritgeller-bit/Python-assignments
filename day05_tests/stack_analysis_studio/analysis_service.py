"""Qt-free application logic shared by the desktop app and the web app.

Both interfaces (``app.py`` with PySide6, ``web_app.py`` with Flask) parse user
input and run analyses through these functions, so they give the same results.
"""

from __future__ import annotations

import json
import math
import re
from typing import Callable

import numpy as np

from stack_analysis import (
    PEAK_SEARCH,
    SUBSTRATE_SIDES,
    THRESHOLD_METHODS,
    Calibration,
    StackData,
    biofilm_metrics,
    calibration_summary,
    object_stats,
    objects_per_slice,
    segment_3d,
    summarize_objects,
    z_profile,
)


SAMPLE_LABELS = {
    "cells3d": "cells3d · fluorescence cells (download on first use)",
    "synthetic": "Synthetic blobs · offline",
}
DEFAULT_SETTINGS = {
    "method": "otsu",
    "manualThreshold": None,
    "sigma": 0.5,
    "minVolume": 5.0,
    "splitTouching": True,
    "minDistance": 2.0,
    "peakSearch": "fast",
    "substrate": "auto",
}
REFERENCES = {
    "napari": "https://napari.org/stable/",
    "cells3d": "https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.cells3d",
    "laplace": "https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.laplace.html",
    "otsu": "https://scikit-image.org/docs/stable/api/skimage.filters.html#skimage.filters.threshold_otsu",
    "li": "https://scikit-image.org/docs/stable/api/skimage.filters.html#skimage.filters.threshold_li",
    "watershed": "https://scikit-image.org/docs/stable/api/skimage.segmentation.html#skimage.segmentation.watershed",
    "comstat": "https://doi.org/10.1099/00221287-146-10-2395",
    "nd2": "https://github.com/tlambert03/nd2",
    "marching-cubes": "https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.marching_cubes",
}

# Hover callouts for the image-analysis settings: one sentence on why each one
# matters, and a scikit-image page about the algorithm behind it. Both interfaces
# attach them to the element with the matching ``data-help`` attribute.
_SKIMAGE_DOCS = "https://scikit-image.org/docs/0.25.x"
FEATURE_HELP = {
    "binning": {
        "title": "Binning (downscaling)",
        "text": "Binning averages neighbouring pixels into one, so a big stack is analysed much faster at the cost of fine detail.",
        "url": f"{_SKIMAGE_DOCS}/auto_examples/transform/plot_rescale.html",
    },
    "threshold": {
        "title": "Thresholding",
        "text": "Thresholding is used to create a binary image from a grayscale image.",
        "url": f"{_SKIMAGE_DOCS}/auto_examples/segmentation/plot_thresholding.html",
    },
    "manual-threshold": {
        "title": "Manual threshold",
        "text": "A manual threshold sets the intensity cut-off yourself, so different samples can be compared with exactly the same value.",
        "url": f"{_SKIMAGE_DOCS}/auto_examples/applications/plot_thresholding_guide.html",
    },
    "smoothing": {
        "title": "Gaussian smoothing",
        "text": "Gaussian smoothing blurs the image slightly to suppress noise before thresholding, so one cell is not split into specks.",
        "url": f"{_SKIMAGE_DOCS}/api/skimage.filters.html#skimage.filters.gaussian",
    },
    "min-volume": {
        "title": "Removing small objects",
        "text": "Objects smaller than this volume are removed as noise instead of being counted.",
        "url": f"{_SKIMAGE_DOCS}/api/skimage.morphology.html#skimage.morphology.remove_small_objects",
    },
    "min-distance": {
        "title": "Peak detection",
        "text": "The minimum distance between local maxima sets how close two object centres may be before they count as one object.",
        "url": f"{_SKIMAGE_DOCS}/auto_examples/segmentation/plot_peak_local_max.html",
    },
    "seeds": {
        "title": "Watershed seeds (local maxima)",
        "text": "Seeds are the local maxima from which the watershed grows each object; Fast finds them with a box-shaped filter, Exact with an ellipsoid.",
        "url": f"{_SKIMAGE_DOCS}/api/skimage.feature.html#skimage.feature.peak_local_max",
    },
    "watershed": {
        "title": "Watershed segmentation",
        "text": "Watershed separates touching objects by flooding the image from the seeds, so each colony gets its own label.",
        "url": f"{_SKIMAGE_DOCS}/auto_examples/segmentation/plot_watershed.html",
    },
}


# --------------------------------------------------------------------- input

def parse_object(raw: str | dict, what: str) -> dict:
    """Accept a JSON string (desktop bridge) or an already-decoded dict (web)."""
    if isinstance(raw, dict):
        return raw
    try:
        values = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid {what}.") from exc
    if not isinstance(values, dict):
        raise ValueError(f"{what.capitalize()} must be an object.")
    return values


def parse_number(value: object, label: str, allow_zero: bool = False) -> float:
    if isinstance(value, str):
        value = value.strip().replace(",", ".")
        try:
            value = float(value)
        except ValueError:
            raise ValueError(f"{label} must be a number.") from None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a number.")
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"{label} must be {'zero or ' if allow_zero else ''}positive.")
    return float(value)


def parse_calibration(values: dict) -> Calibration:
    return Calibration(
        parse_number(values.get("z"), "Voxel size z"),
        parse_number(values.get("y"), "Voxel size y"),
        parse_number(values.get("x"), "Voxel size x"),
        str(values.get("unit", "")),
    )


def parse_analysis_settings(values: dict) -> dict[str, object]:
    method = values.get("method", "otsu")
    if method not in THRESHOLD_METHODS:
        raise ValueError("Choose Otsu, Li or manual thresholding.")
    manual = None
    if method == "manual":
        raw = values.get("manualThreshold")
        if raw in (None, ""):
            raise ValueError("Enter a manual threshold value.")
        if isinstance(raw, str):
            try:
                raw = float(raw.strip())
            except ValueError:
                raise ValueError("Manual threshold must be a number.") from None
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
            raise ValueError("Manual threshold must be a number.")
        manual = float(raw)
    split = values.get("splitTouching", True)
    if not isinstance(split, bool):
        raise ValueError("Split touching objects must be true or false.")
    return {
        "method": method,
        "manualThreshold": manual,
        "sigma": parse_number(values.get("sigma", 0.5), "Smoothing sigma", allow_zero=True),
        "minVolume": parse_number(values.get("minVolume", 5), "Minimum volume", allow_zero=True),
        "splitTouching": split,
        "minDistance": parse_number(values.get("minDistance", 2), "Minimum distance"),
        "peakSearch": _choice(values.get("peakSearch", "fast"), PEAK_SEARCH, "Peak search"),
        "substrate": _choice(values.get("substrate", "auto"), SUBSTRATE_SIDES, "Substrate side"),
    }


def _choice(value: object, options: tuple[str, ...], label: str) -> str:
    if value not in options:
        raise ValueError(f"{label} must be one of: {', '.join(options)}.")
    return str(value)


def parse_channel(stack: StackData, values: dict) -> str:
    channel = values.get("channel") or stack.default_channel
    if channel not in stack.channels:
        raise ValueError("Choose one of the stack's channels.")
    return channel


def safe_name(name: str, fallback: str) -> str:
    return re.sub(r"[^\w.-]+", "_", name.strip(), flags=re.UNICODE).strip("_") or fallback


# ------------------------------------------------------------------ analysis

def run_analysis(
    stack: StackData,
    sample_key: str,
    cal: Calibration,
    channel: str,
    settings: dict[str, object],
    progress: Callable[[str], None] | None = None,
    timings: dict[str, float] | None = None,
) -> tuple[dict[str, object], np.ndarray]:
    """Z-profile + segmentation + object statistics; returns (analysis, labels).

    Raises ``ValueError`` or ``MemoryError`` if the analysis cannot be done.
    ``progress`` receives a short message before each step. ``timings``, if
    given, receives the seconds per step (z-profile, each segmentation step,
    object statistics, biofilm structure); it is not part of the result.
    """
    import time

    tick = time.perf_counter
    report = progress or (lambda _message: None)
    volume = stack.channels[channel]
    report("Computing the z-axis profile…")
    start = tick()
    profile = z_profile(volume, cal)
    if timings is not None:
        timings["z-profile"] = tick() - start
    report("Segmenting 3D objects…")
    labels, info = segment_3d(
        volume,
        cal,
        method=settings["method"],
        manual_threshold=settings["manualThreshold"],
        sigma=settings["sigma"],
        min_volume=settings["minVolume"],
        split_touching=settings["splitTouching"],
        min_distance=settings["minDistance"],
        peak_search=settings.get("peakSearch", "fast"),
        timings=timings,
    )
    start = tick()
    report("Measuring biofilm structure…")
    biofilm = biofilm_metrics(labels > 0, cal, settings.get("substrate", "auto"))
    if timings is not None:
        timings["biofilm metrics"] = tick() - start
    report("Measuring objects…")
    start = tick()
    objects = object_stats(labels, volume, cal)
    if timings is not None:
        timings["object statistics"] = tick() - start
    summary = summarize_objects(objects)
    unit = cal.unit

    def fmt(value, suffix="", digits=3):
        return "—" if value is None else f"{value:.{digits}g}{suffix}"

    analysis = {
        "name": f"{stack.name} · {channel}",
        "sample": sample_key,
        "sampleName": stack.name,
        "source": stack.source,
        "channel": channel,
        "calibration": calibration_summary(stack, cal),
        "settings": settings,
        "zProfile": profile,
        "segmentation": info,
        "objects": objects,
        "summary": summary,
        "biofilm": biofilm,
        "objectsPerSlice": objects_per_slice(labels),
        "cards": [
            ["Objects", str(summary["count"])],
            ["Total object volume", fmt(summary["totalVolume"], f" {unit}³", 4)],
            ["Mean equivalent diameter", fmt(summary["meanDiameter"], f" {unit}")],
            ["Brightest slice", f"{profile['brightestSlice']} · z {profile['brightestSlice'] * cal.z:.3g} {unit}"],
            ["Best-focus slice", f"{profile['bestFocusSlice']} · z {profile['bestFocusSlice'] * cal.z:.3g} {unit}"],
            ["Biomass per area", fmt(biofilm["biomassPerArea"], f" {unit}³/{unit}²")],
            ["Mean thickness" + (" ⚠ may be truncated" if biofilm["possiblyTruncated"] else ""), fmt(biofilm["meanThickness"], f" {unit}")],
            ["Roughness (Ra*)", fmt(biofilm["roughness"])],
            ["Half-intensity depth", fmt(profile["halfIntensityDepth"], f" {unit}") if profile["halfIntensityDepth"] is not None else "Not reached"],
        ],
    }
    return analysis, labels


def import_note(stored_count: object, new_count: int) -> str:
    if stored_count != new_count:
        return f"Re-analysed: {new_count} objects (file: {stored_count})."
    return f"Re-analysed and matched the file: {new_count} objects."

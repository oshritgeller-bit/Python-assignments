"""REAL DATA: P. aeruginosa PAO1 biofilm, GFP from the native lasI promoter (24 h).

There is no "true" answer for a real image, so these tests check what can be
checked: the file is read correctly (metadata, pixels identical to the original
ND2), the results are physically plausible, they are stable when the image or the
settings change a little, they agree across resolutions, and they do not change
unnoticed between versions of the app (regression baseline).

The committed crop (tests/data/biofilm_crop.ome.tif) always runs; tests that need
the original 433 MB ND2 are skipped on computers that do not have it.
"""

from __future__ import annotations

import json
import time

import numpy as np
import pytest

from conftest import CROP_META, CROP_PATH, DATA, mean_ci, settings
from analysis_service import run_analysis
from stack_analysis import StackData, load_image_file, load_nd2

BASELINE = DATA / "biofilm_crop_baseline.json"
KEY_METRICS = ("biovolume", "biomassPerArea", "meanThickness", "maxThickness", "roughness",
               "projectedCoverage", "surfaceToBiovolume")
DATASET = "Real biofilm (PAO1 lasI-gfp, 24 h)"


def _biofilm(stack, **overrides):
    analysis, labels = run_analysis(stack, "file", stack.calibration, "A488", settings(**overrides))
    return analysis, labels


def test_crop_is_read_with_correct_metadata(record, crop_stack):
    cal = crop_stack.calibration
    assert crop_stack.shape == (CROP_META["slices"], *CROP_META["size_yx"])
    assert cal.scale == pytest.approx(tuple(CROP_META["voxelSize_zyx_um"]))
    assert list(crop_stack.channels) == ["A488"] and crop_stack.default_channel == "A488"
    record(
        "Committed crop opens with the right voxel size",
        what="tests/data/biofilm_crop.ome.tif (27 × 512 × 512, A488) read with the app's OME-TIFF reader.",
        why="The crop is what anyone cloning the repository can test with; its calibration must equal the microscope's.",
        result=f"Shape {crop_stack.shape}, voxel {cal.z} × {cal.y:.4f} × {cal.x:.4f} µm, channel A488 — as in the ND2.",
        category="Real data", dataset=DATASET, interface="core",
    )


@pytest.mark.real_nd2
def test_nd2_is_read_correctly_and_matches_the_crop(record, nd2_path):
    import nd2

    start = time.perf_counter()
    stack = load_nd2(str(nd2_path))
    seconds = time.perf_counter() - start
    assert stack.shape == (27, 2048, 2048)
    assert list(stack.channels) == ["A488", "DIC N2 20x-100x (not phase)"]
    assert stack.default_channel == "A488", "fluorescence, not DIC, must be analysed by default"
    assert stack.calibration.scale == pytest.approx((0.5, 0.108333, 0.108333), rel=1e-5)
    y0, x0 = CROP_META["origin_yx"]
    original = stack.channels["A488"][:, y0:y0 + 512, x0:x0 + 512]
    crop = load_image_file(str(CROP_PATH)).channels["A488"]
    assert np.array_equal(original, crop), "crop pixels must be identical to the ND2"
    with nd2.ND2File(str(nd2_path)) as f:
        assert dict(f.sizes) == {"Z": 27, "C": 2, "Y": 2048, "X": 2048}
    record(
        "Original ND2 opens correctly; crop is pixel-identical",
        what=f"{nd2_path.name} (433 MB) read with the app's ND2 reader: dimensions, channel names, voxel size from the metadata, and the crop region compared pixel by pixel.",
        why="Everything downstream depends on reading the microscope file right; the committed crop must be exactly the original data.",
        result=f"27 × 2 × 2048 × 2048, channels A488 + DIC, voxel 0.5 × 0.1083 × 0.1083 µm, A488 chosen by default; read in {seconds:.1f} s; crop identical.",
        category="Real data", dataset=DATASET, interface="core",
    )


def test_biofilm_structure_is_plausible(record, crop_stack):
    analysis, labels = _biofilm(crop_stack)
    b = analysis["biofilm"]
    depth_um = crop_stack.shape[0] * crop_stack.calibration.z
    assert 0 < b["biovolume"] and 0 < b["projectedCoverage"] <= 100
    assert 0 < b["meanThickness"] <= b["maxThickness"] <= depth_um
    assert b["biomassPerArea"] <= depth_um
    assert b["touchesFirstSlice"] and b["possiblyTruncated"], "the stack is centred on the biofilm, so biomass reaches its edges"
    record(
        "Biofilm structure of the real crop (COMSTAT-style)",
        what="The crop analysed with default settings (Otsu threshold, sigma 0.5 µm, substrate side auto).",
        why="These are the numbers the app reports for the experiment; the checks make sure they are physically possible.",
        result=(f"Biovolume {b['biovolume']:.0f} µm³ ({b['biomassPerArea']:.2f} µm³/µm²), mean thickness {b['meanThickness']:.2f} µm "
                f"(covered columns {b['meanThicknessCovered']:.2f} µm), max {b['maxThickness']:.1f} µm = whole stack depth, "
                f"roughness {b['roughness']:.2f}, coverage {b['projectedCoverage']:.1f} %, surface/volume {b['surfaceToBiovolume']:.2f} µm⁻¹. "
                "Biomass touches the stack edges, so thicknesses are lower bounds (flagged in the app)."),
        metrics={key: b[key] for key in (*KEY_METRICS, "meanThicknessCovered", "substrateSide", "possiblyTruncated")},
        category="Real data", dataset=DATASET,
    )


def test_stable_under_small_image_noise(record, crop_stack):
    image = crop_stack.channels["A488"].astype(np.float32)
    low, high = np.percentile(image, (0.5, 99.8))
    values = {key: [] for key in ("biovolume", "meanThickness", "projectedCoverage", "roughness")}
    for seed in range(10):
        noisy = image + np.random.default_rng(seed).normal(0, 0.02 * (high - low), image.shape)
        stack = StackData("noisy", {"A488": np.clip(noisy, 0, 65535).astype(np.uint16)},
                          crop_stack.calibration, "crop + noise", "A488")
        b = _biofilm(stack, splitTouching=False)[0]["biofilm"]
        for key in values:
            values[key].append(b[key])
    cv = {key: float(np.std(v, ddof=1) / np.mean(v)) for key, v in values.items()}
    ci = {key: mean_ci(v) for key, v in values.items()}
    record(
        "Stable when the image gets a little extra noise",
        what="10 copies of the crop, each with different random noise (2 % of the display range) added, analysed separately.",
        why="A second image of the same biofilm would never be identical; a reliable metric must not jump because of noise.",
        result="Coefficient of variation: " + ", ".join(f"{k} {v * 100:.2f} %" for k, v in cv.items()) + " (all < 5 %).",
        metrics={"cv": cv, "meanCi95": ci}, category="Real data", dataset=DATASET,
    )
    assert all(v < 0.05 for v in cv.values()), cv


def test_sensitivity_to_settings(record, crop_stack):
    rows = {}
    for label, overrides in {
        "default (Otsu, sigma 0.5)": {},
        "sigma 0.25 µm": {"sigma": 0.25},
        "sigma 1.0 µm": {"sigma": 1.0},
        "Li threshold": {"method": "li"},
    }.items():
        b = _biofilm(crop_stack, splitTouching=False, **overrides)[0]["biofilm"]
        rows[label] = {key: b[key] for key in ("biovolume", "meanThickness", "projectedCoverage")}
    base = rows["default (Otsu, sigma 0.5)"]
    change = {label: {k: v / base[k] - 1 for k, v in r.items()} for label, r in rows.items()}
    record(
        "How much the results depend on the settings",
        what="The crop analysed with half and double the smoothing, and with the Li instead of the Otsu threshold.",
        why="Shows which numbers are robust and which depend on the user's choices — needed to compare samples fairly (always use the same settings).",
        result="; ".join(f"{label}: biovolume {c['biovolume'] * 100:+.0f} %, thickness {c['meanThickness'] * 100:+.0f} %"
                         for label, c in change.items() if label != "default (Otsu, sigma 0.5)"),
        metrics={"values": rows, "relativeChange": change}, category="Real data", dataset=DATASET,
    )
    assert all(np.isfinite(v) for r in rows.values() for v in r.values())


def test_binning_gives_consistent_results(record):
    rows = {}
    for factor in (1, 2, 4):
        stack = load_image_file(str(CROP_PATH), bin_xy=factor)
        start = time.perf_counter()
        b = _biofilm(stack, splitTouching=False)[0]["biofilm"]
        rows[factor] = {"seconds": time.perf_counter() - start, "voxels": int(np.prod(stack.shape)),
                        **{key: b[key] for key in ("biovolume", "meanThickness", "projectedCoverage")}}
    diff = {f: {k: rows[f][k] / rows[1][k] - 1 for k in ("biovolume", "meanThickness", "projectedCoverage")} for f in (2, 4)}
    record(
        "Binning on import keeps the results",
        what="The crop opened at full resolution and binned 2×2 and 4×4 in x/y (the app's import option for large files).",
        why="Binning makes big ND2 files fast enough to analyse; it is only acceptable if the biofilm metrics stay the same.",
        result="; ".join(f"{f}×{f}: biovolume {d['biovolume'] * 100:+.1f} %, thickness {d['meanThickness'] * 100:+.1f} %, "
                         f"coverage {d['projectedCoverage'] * 100:+.1f} %, {rows[f]['seconds']:.2f} s vs {rows[1]['seconds']:.2f} s"
                         for f, d in diff.items()),
        metrics={"rows": rows, "relativeToFull": diff}, category="Real data", dataset=DATASET,
    )
    assert all(abs(v) < 0.10 for d in diff.values() for v in d.values()), diff


def test_regression_baseline(record, crop_stack):
    analysis, _ = _biofilm(crop_stack)
    current = {key: analysis["biofilm"][key] for key in KEY_METRICS}
    current["objectCount"] = analysis["summary"]["count"]
    if not BASELINE.exists():
        BASELINE.write_text(json.dumps(current, indent=2))
        pytest.skip("Baseline created now; it is compared from the next run on.")
    stored = json.loads(BASELINE.read_text())
    changed = {k: (stored[k], current[k]) for k in stored if current[k] != pytest.approx(stored[k], rel=1e-3)}
    record(
        "Results unchanged since the stored baseline",
        what="Key results of the crop compared with tests/data/biofilm_crop_baseline.json, saved when Day 05 was finished.",
        why="Catches any future code change that silently alters the numbers of a finished experiment.",
        result="All key results equal to the baseline (±0.1 %)." if not changed else f"Changed: {changed}",
        metrics={"baseline": stored, "current": current}, category="Real data", dataset=DATASET,
    )
    assert not changed, changed


@pytest.mark.real_nd2
@pytest.mark.parametrize("factor", (4, 2))
def test_whole_field_of_view(record, nd2_path, factor):
    start = time.perf_counter()
    stack = load_nd2(str(nd2_path), bin_xy=factor)
    timings = {}
    analysis, _ = run_analysis(stack, "file", stack.calibration, "A488", settings(), timings=timings)
    seconds = time.perf_counter() - start
    b = analysis["biofilm"]
    record(
        f"Whole field of view, binned {factor}×{factor}",
        what=f"The complete 2048 × 2048 field ({stack.shape[0]} × {stack.shape[1]} × {stack.shape[2]} voxels after binning) loaded from the ND2 and analysed.",
        why="The real-world use case: one call from file to biofilm metrics, with its run time.",
        result=(f"{seconds:.1f} s in total. Biovolume {b['biovolume']:.4g} µm³ ({b['biomassPerArea']:.2f} µm³/µm²), "
                f"mean thickness {b['meanThickness']:.2f} µm, roughness {b['roughness']:.2f}, coverage {b['projectedCoverage']:.1f} %, "
                f"{analysis['summary']['count']} objects."),
        metrics={"seconds": seconds, "voxels": int(np.prod(stack.shape)), "timings": timings,
                 **{key: b[key] for key in KEY_METRICS}, "objects": analysis["summary"]["count"]},
        category="Real data", dataset=DATASET,
    )


@pytest.mark.real_nd2
@pytest.mark.full_resolution
def test_full_resolution_whole_field(record, nd2_path):
    import resource

    stack = load_nd2(str(nd2_path))
    timings = {}
    start = time.perf_counter()
    analysis, _ = run_analysis(stack, "file", stack.calibration, "A488", settings(), timings=timings)
    seconds = time.perf_counter() - start
    b = analysis["biofilm"]
    peak_gb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9  # bytes on macOS
    record(
        "Whole field at full resolution (113 M voxels)",
        what="The complete ND2 channel at 2048 × 2048 × 27 with the fast seed search.",
        why="Day 04 needed 1 542 s for the segmentation of this stack because of the O(N·F) seed search.",
        result=f"{seconds:.0f} s for the whole analysis (Day 04: 1 551 s); peak memory {peak_gb:.1f} GB; biovolume {b['biovolume']:.4g} µm³, mean thickness {b['meanThickness']:.2f} µm.",
        metrics={"seconds": seconds, "timings": timings, "peakGB": peak_gb, **{key: b[key] for key in KEY_METRICS}},
        category="Time complexity", dataset=DATASET,
    )

"""ACCURACY: does the app measure what is really there?

1. Formulas: COMSTAT metrics and object volume/area on shapes whose answer is known exactly.
2. Whole pipeline on synthetic biofilms with known ground truth. Images are random
   (positions, sizes, brightness, noise), so each check runs over many seeds and
   reports the mean error with a 95 % confidence interval. A test passes only if
   the whole interval is inside the tolerance, not just one lucky run.
3. Counting: touching spheres that the watershed must split, scored with F1.
4. Calibration invariance: the same object sampled on a finer grid gives the same answer.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from conftest import mean_ci, settings
from phantoms import dice, match_objects, synthetic_biofilm, touching_spheres
from analysis_service import run_analysis
from stack_analysis import Calibration, StackData, biofilm_metrics, object_stats, segment_3d

SEEDS = 30


def _analyse(image, cal, **overrides):
    stack = StackData("phantom", {"gfp": image}, cal, "phantom", "gfp")
    return run_analysis(stack, "phantom", cal, "gfp", settings(**overrides))


# ------------------------------------------------------------------ formulas


def test_comstat_formulas_on_exact_shapes(record):
    cal = Calibration(0.5, 0.1, 0.1)
    cases = []

    slab = np.zeros((10, 20, 20), bool)
    slab[2:6] = True  # 2 µm thick, covers everything
    m = biofilm_metrics(slab, cal, "first")
    cases.append(("Flat slab 2 µm", m, {"meanThickness": 2.0, "maxThickness": 2.0, "roughness": 0.0,
                                       "projectedCoverage": 100.0, "biomassPerArea": 2.0}))

    half = np.zeros((10, 20, 20), bool)
    half[2:6, :, :10] = True  # half the field covered
    m = biofilm_metrics(half, cal, "first")
    cases.append(("Half-covered slab", m, {"meanThickness": 1.0, "roughness": 1.0, "projectedCoverage": 50.0,
                                           "surfaceArea": 2 * (2 * 2 + 2 * 1 + 2 * 1)}))

    steps = np.zeros((10, 20, 20), bool)
    steps[0:2, :, :10] = True   # 1 µm
    steps[0:6, :, 10:] = True   # 3 µm
    m = biofilm_metrics(steps, cal, "first")
    cases.append(("Two heights 1 and 3 µm", m, {"meanThickness": 2.0, "maxThickness": 3.0, "roughness": 0.5}))

    flipped = biofilm_metrics(steps[::-1], cal, "last")
    cases.append(("Same, substrate at last slice", flipped, {"meanThickness": 2.0, "roughness": 0.5}))
    auto = biofilm_metrics(steps[::-1], cal, "auto")
    empty = biofilm_metrics(np.zeros((5, 8, 8), bool), cal)

    rows = []
    for name, metrics, expected in cases:
        for key, value in expected.items():
            assert metrics[key] == pytest.approx(value, abs=1e-6), (name, key)
            rows.append(f"{name}: {key} = {metrics[key]} (expected {value})")
    assert auto["substrateSide"] == "last", "auto must find the side where the biomass is"
    assert empty["biovolume"] == 0 and empty["roughness"] is None
    record(
        "COMSTAT formulas give exact answers on known shapes",
        what="Biovolume, thickness, roughness, coverage and surface area on slabs and steps whose values can be worked out by hand; also the substrate-side choice and an empty stack.",
        why="Before testing the image analysis, the measuring formulas themselves must be right.",
        result=f"All {len(rows)} values exact; 'auto' found the substrate side; empty stack gives 0 and no roughness.",
        metrics={"checks": rows}, category="Accuracy", dataset="Analytic shapes",
    )


def test_volume_and_surface_of_spheres(record):
    cal = Calibration(0.4, 0.2, 0.2)
    rows = []
    for radius in (1.0, 1.5, 2.5, 4.0):
        shape = tuple(int(2 * radius / s) + 8 for s in cal.scale)
        grids = np.meshgrid(*(np.arange(n) * s for n, s in zip(shape, cal.scale)), indexing="ij")
        centre = [n * s / 2 for n, s in zip(shape, cal.scale)]
        mask = sum((g - c) ** 2 for g, c in zip(grids, centre)) <= radius ** 2
        obj = object_stats(mask.astype(np.int32), mask.astype(np.float32), cal)[0]
        v_err = obj["volume"] / (4 / 3 * math.pi * radius ** 3) - 1
        a_err = obj["surfaceArea"] / (4 * math.pi * radius ** 2) - 1
        rows.append({"radius": radius, "radiusVoxels": radius / min(cal.scale), "volumeError": v_err, "areaError": a_err})
    big = [r for r in rows if r["radiusVoxels"] >= 7]
    assert all(abs(r["volumeError"]) < 0.05 for r in big)
    assert all(abs(r["areaError"]) < 0.10 for r in big)
    record(
        "Object volume and surface area of spheres",
        what="Spheres of radius 1–4 µm on an anisotropic grid (0.4 × 0.2 × 0.2 µm), compared with 4/3·π·r³ and 4·π·r².",
        why="Volume and area are the basis of object size, diameter and sphericity.",
        result="Within 5 % (volume) and 10 % (area) once an object is ≥ 7 voxels in radius; smaller objects are less accurate, as listed.",
        metrics={"spheres": rows}, category="Accuracy", dataset="Analytic spheres",
    )


# ------------------------------------------------- pipeline vs ground truth

# Tolerances on the *upper end* of the 95 % CI of the mean error.
SNR_LEVELS = (20.0, 8.0, 4.0, 2.0)


@pytest.mark.parametrize("snr", SNR_LEVELS)
def test_biofilm_metrics_against_ground_truth(record, snr):
    errors = {"biovolume": [], "meanThickness": [], "projectedCoverage": [], "roughness": [], "dice": []}
    for seed in range(SEEDS):
        p = synthetic_biofilm(seed, snr=snr)
        truth = biofilm_metrics(p.truth, p.calibration, "first")
        analysis, labels = _analyse(p.image, p.calibration, splitTouching=False, minVolume=0.5, substrate="first")
        found = analysis["biofilm"]
        for key in ("biovolume", "meanThickness", "projectedCoverage"):
            errors[key].append(found[key] / truth[key] - 1)
        errors["roughness"].append(found["roughness"] - truth["roughness"])
        errors["dice"].append(dice(labels > 0, p.truth))

    summary = {key: dict(zip(("mean", "ci95"), mean_ci(values))) for key, values in errors.items()}
    for key in errors:
        summary[key]["sd"] = float(np.std(errors[key], ddof=1))

    def upper(key):  # worst end of the CI, as an absolute error
        m, h = summary[key]["mean"], summary[key]["ci95"]
        return max(abs(m - h), abs(m + h))

    tol = {"biovolume": 0.10, "meanThickness": 0.15, "projectedCoverage": 0.25, "dice_min": 0.88}
    if snr < 4:  # very noisy images: only require that the method still works
        tol = {"biovolume": 0.25, "meanThickness": 0.30, "projectedCoverage": 0.40, "dice_min": 0.75}
    passed = (upper("biovolume") < tol["biovolume"] and upper("meanThickness") < tol["meanThickness"]
              and upper("projectedCoverage") < tol["projectedCoverage"]
              and summary["dice"]["mean"] - summary["dice"]["ci95"] > tol["dice_min"])

    def pct(key):
        return f"{summary[key]['mean'] * 100:+.1f} ± {summary[key]['ci95'] * 100:.1f} %"

    record(
        f"Biofilm metrics vs ground truth, SNR {snr:g}",
        what=f"{SEEDS} random synthetic biofilms (microcolonies + single rods, reporter heterogeneity, PSF blur, noise at SNR {snr:g}) analysed with the app's pipeline and compared with the exact answer.",
        why="Shows how far the measured biofilm structure is from the truth, and how much this varies between random samples.",
        result=(f"Biovolume {pct('biovolume')}, mean thickness {pct('meanThickness')}, coverage {pct('projectedCoverage')}, "
                f"Dice {summary['dice']['mean']:.3f} ± {summary['dice']['ci95']:.3f} (mean ± 95 % CI). "
                f"Tolerance: |error| < {tol['biovolume']:.0%} / {tol['meanThickness']:.0%} / {tol['projectedCoverage']:.0%}, Dice > {tol['dice_min']}."),
        metrics={"snr": snr, "seeds": SEEDS, "summary": summary, "tolerance": tol},
        category="Accuracy", dataset="Synthetic biofilm phantoms",
        figure={"kind": "accuracy_vs_snr", "snr": snr, "summary": summary},
    )
    assert passed, summary


@pytest.mark.parametrize("overlap", (0.0, 0.15, 0.3))
def test_counting_touching_objects(record, overlap):
    scores = {"fast": [], "exact": []}
    count_errors = {"fast": [], "exact": []}
    for seed in range(20):
        p = touching_spheres(seed, overlap=overlap)
        for method in scores:
            labels, _ = segment_3d(p.image, p.calibration, sigma=0.3, min_volume=2.0, min_distance=1.0, peak_search=method)
            m = match_objects(p.truth, labels)
            scores[method].append(m["f1"])
            count_errors[method].append(m["foundCount"] - m["trueCount"])
    summary = {
        method: {"f1": dict(zip(("mean", "ci95"), mean_ci(scores[method]))),
                 "meanCountError": float(np.mean(count_errors[method]))}
        for method in scores
    }
    record(
        f"Counting touching objects (overlap {overlap:.0%})",
        what=f"20 random layouts of 6 single spheres + 6 touching pairs (overlap {overlap:.0%} of the radii), segmented with watershed seeds found by the fast and the exact (Day 04) method; detections scored with F1.",
        why="Biofilm cells and colonies touch; the watershed must split them, and the new fast seed search must not count worse than the old one.",
        result=(f"F1 fast {summary['fast']['f1']['mean']:.3f} ± {summary['fast']['f1']['ci95']:.3f}, "
                f"exact {summary['exact']['f1']['mean']:.3f} ± {summary['exact']['f1']['ci95']:.3f}; "
                f"mean count error fast {summary['fast']['meanCountError']:+.2f}, exact {summary['exact']['meanCountError']:+.2f} objects."),
        metrics={"overlap": overlap, "summary": summary}, category="Accuracy", dataset="Touching-sphere phantoms",
        figure={"kind": "f1_vs_overlap", "overlap": overlap, "summary": summary},
    )
    if overlap <= 0.15:
        assert summary["fast"]["f1"]["mean"] - summary["fast"]["f1"]["ci95"] > 0.9
    # The fast method may differ from the exact one, but not be clearly worse.
    assert summary["fast"]["f1"]["mean"] >= summary["exact"]["f1"]["mean"] - 0.05


def test_results_do_not_depend_on_voxel_size(record):
    p = synthetic_biofilm(3, snr=20)
    base, _ = _analyse(p.image, p.calibration, splitTouching=False, minVolume=0.5, substrate="first")
    # Same physical image on a 2× finer grid in every axis (each voxel → 2×2×2 voxels).
    fine_image = p.image.repeat(2, 0).repeat(2, 1).repeat(2, 2)
    fine_cal = Calibration(p.calibration.z / 2, p.calibration.y / 2, p.calibration.x / 2)
    fine, _ = _analyse(fine_image, fine_cal, splitTouching=False, minVolume=0.5, substrate="first")
    rows = {}
    for key in ("biovolume", "meanThickness", "projectedCoverage", "maxThickness"):
        rows[key] = {"coarse": base["biofilm"][key], "fine": fine["biofilm"][key],
                     "difference": fine["biofilm"][key] / base["biofilm"][key] - 1}
    record(
        "Results do not depend on voxel size",
        what="One synthetic biofilm analysed at its own voxel size and resampled to a 2× finer grid (8× more voxels) with half the voxel size.",
        why="Smoothing, minimum volume and distances are set in µm; the answer must not change because the microscope sampled more finely.",
        result="; ".join(f"{k} {v['difference'] * 100:+.1f} %" for k, v in rows.items()),
        metrics=rows, category="Accuracy", dataset="Synthetic biofilm phantom",
    )
    assert all(abs(v["difference"]) < 0.05 for v in rows.values()), rows

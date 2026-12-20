"""TIME COMPLEXITY: how do run time and memory grow with the size of the stack?

Big-O predictions (N = voxels, F = voxels in the watershed-seed footprint):
  z-profile, smoothing, threshold, labelling, distance transform, biofilm metrics: O(N)
  watershed (priority queue): O(N log N)
  seed search: "exact" (Day 04) O(N·F) with F ∝ (min_distance / voxel)³, "fast" O(N)

How it is measured: the real biofilm crop is mirrored into tiles so the image
content stays the same while N doubles (442 k → 7 M voxels). Each size runs 3 times
and the median is used, because timings on a laptop are noisy. The growth exponent
is the slope of log(time) against log(N): 1 means linear, 2 quadratic.
"""

from __future__ import annotations

import time
import tracemalloc

import numpy as np

from conftest import settings
from analysis_service import run_analysis
from stack_analysis import StackData, segment_3d

TILE = 128
LAYOUTS = ((1, 1), (1, 2), (2, 2), (2, 4), (4, 4))  # tiles (rows, cols): N doubles each step
REPEATS = 3


def _tiled(crop, rows, cols):
    """Mirror-tile a 128² window so there are no seams and the density stays constant."""
    tile = crop.channels["A488"][:, :TILE, :TILE]
    row = [tile if c % 2 == 0 else tile[:, :, ::-1] for c in range(cols)]
    row = np.concatenate(row, axis=2)
    return np.ascontiguousarray(np.concatenate([row if r % 2 == 0 else row[:, ::-1] for r in range(rows)], axis=1))


def _slope(n, t):
    return float(np.polyfit(np.log(n), np.log(t), 1)[0])


def test_run_time_grows_about_linearly_with_stack_size(record, crop_stack):
    sizes, stages, totals = [], {}, []
    for rows, cols in LAYOUTS:
        volume = _tiled(crop_stack, rows, cols)
        stack = StackData("tiles", {"A488": volume}, crop_stack.calibration, "tiled crop", "A488")
        runs = []
        for _ in range(REPEATS):
            timings = {}
            start = time.perf_counter()
            run_analysis(stack, "tiles", stack.calibration, "A488", settings(), timings=timings)
            timings["total"] = time.perf_counter() - start
            runs.append(timings)
        sizes.append(volume.size)
        for key in runs[0]:
            stages.setdefault(key, []).append(float(np.median([r.get(key, 0.0) for r in runs])))
    slopes = {key: _slope(sizes, values) for key, values in stages.items() if min(values) > 0.003}
    total = slopes["total"]
    record(
        "Run time vs stack size (Big-O check)",
        what=f"Full analysis of the real biofilm, mirror-tiled to {len(sizes)} sizes from {sizes[0]:,} to {sizes[-1]:,} voxels (each doubling N); median of {REPEATS} runs per size; growth exponent = slope of log(time) vs log(N).",
        why="Confirms the Big-O analysis by measurement: exponent ≈ 1 means doubling the stack doubles the time.",
        result=(f"Whole pipeline exponent {total:.2f} (≈ linear; N log N gives ≈ 1.05–1.1 over this range). "
                f"{sizes[-1]:,} voxels took {stages['total'][-1]:.1f} s. Slowest-growing step: "
                f"{max(slopes, key=slopes.get)} ({max(slopes.values()):.2f})."),
        metrics={"voxels": sizes, "secondsPerStage": stages, "exponents": slopes},
        category="Time complexity", dataset="Real biofilm crop (tiled)",
        figure={"kind": "scaling", "voxels": sizes, "stages": stages},
    )
    assert 0.8 < total < 1.3, slopes


def test_seed_search_cost_depends_on_min_distance(record, crop_stack):
    volume = np.ascontiguousarray(crop_stack.channels["A488"][:, :256, :256])
    cal = crop_stack.calibration
    distances = (0.5, 1.0, 1.5, 2.0)
    seconds = {"fast": [], "exact": []}
    footprint = []
    for d in distances:
        half = [max(0, int(d // s)) for s in cal.scale]
        footprint.append(int(np.prod([2 * h + 1 for h in half])))
        for method in seconds:
            timings = {}
            segment_3d(volume, cal, min_distance=d, peak_search=method, timings=timings)
            seconds[method].append(timings["watershed seeds"])
    growth = {m: seconds[m][-1] / seconds[m][0] for m in seconds}
    record(
        "Watershed seed search: O(N·F) vs O(N)",
        what=f"The seed-search step on a fixed real stack ({volume.size:,} voxels) with min_distance 0.5–2 µm; the footprint F grows from {footprint[0]:,} to {footprint[-1]:,} voxels (bounding box).",
        why="Explains why the full-resolution ND2 took 26 minutes in Day 04: the exact method visits every footprint voxel for every image voxel.",
        result=(f"Exact (Day 04): {seconds['exact'][0]:.2f} s → {seconds['exact'][-1]:.2f} s (×{growth['exact']:.0f}); "
                f"fast (Day 05): {seconds['fast'][0]:.2f} s → {seconds['fast'][-1]:.2f} s (×{growth['fast']:.1f})."),
        metrics={"minDistance": distances, "footprintVoxels": footprint, "seconds": seconds, "growth": growth},
        category="Time complexity", dataset="Real biofilm crop",
        figure={"kind": "seed_search", "minDistance": distances, "seconds": seconds},
    )
    assert growth["exact"] > 5 * growth["fast"]
    assert seconds["fast"][-1] < seconds["exact"][-1]


def test_memory_grows_linearly(record, crop_stack):
    peaks, sizes = [], []
    for rows, cols in LAYOUTS[:4]:
        volume = _tiled(crop_stack, rows, cols)
        stack = StackData("tiles", {"A488": volume}, crop_stack.calibration, "tiled crop", "A488")
        tracemalloc.start()
        run_analysis(stack, "tiles", stack.calibration, "A488", settings())
        peaks.append(tracemalloc.get_traced_memory()[1])
        tracemalloc.stop()
        sizes.append(volume.size)
    per_voxel = [p / n for p, n in zip(peaks, sizes)]
    full_res = 27 * 2048 * 2048
    record(
        "Memory vs stack size",
        what="Peak memory allocated by Python/NumPy during one analysis (tracemalloc) at four stack sizes.",
        why="Memory is O(N) too, and for real microscope stacks it is the limit you hit first.",
        result=(f"{np.mean(per_voxel):.0f} bytes per voxel at every size (exponent {_slope(sizes, peaks):.2f}); "
                f"predicts ≈ {np.mean(per_voxel) * full_res / 1e9:.1f} GB for one 27 × 2048 × 2048 channel."),
        metrics={"voxels": sizes, "peakBytes": peaks, "bytesPerVoxel": per_voxel},
        category="Time complexity", dataset="Real biofilm crop (tiled)",
    )
    assert max(per_voxel) / min(per_voxel) < 1.5

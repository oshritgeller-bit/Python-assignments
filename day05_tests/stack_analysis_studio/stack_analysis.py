"""Qt-free analysis of calibrated 3D image stacks (z, y, x).

Every public function returns plain Python values (no numpy scalars, no NaN)
so results can be passed straight to ``json.dumps``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Sequence

import numpy as np
from scipy import ndimage as ndi
from skimage import filters, measure, segmentation
from skimage.feature import peak_local_max


UNITS = ("µm", "nm", "mm")
# napari / pint unit names for the display units of an image layer.
UNIT_NAMES = {"µm": "micrometer", "nm": "nanometer", "mm": "millimeter"}
THRESHOLD_METHODS = ("otsu", "li", "manual")
PEAK_SEARCH = ("fast", "exact")
SUBSTRATE_SIDES = ("auto", "first", "last")


def _num(value: object, digits: int = 4) -> float | None:
    """Round to a JSON-safe float; NaN and infinities become ``None``."""
    if value is None:
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return round(number, digits)


@dataclass(frozen=True)
class Calibration:
    """Physical voxel size along z, y and x."""

    z: float
    y: float
    x: float
    unit: str = "µm"

    def __post_init__(self) -> None:
        for axis, value in (("z", self.z), ("y", self.y), ("x", self.x)):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"Voxel size {axis} must be a number.")
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"Voxel size {axis} must be a positive, finite number.")
        if self.unit not in UNITS:
            raise ValueError(f"Unit must be one of: {', '.join(UNITS)}.")

    @property
    def scale(self) -> tuple[float, float, float]:
        return (float(self.z), float(self.y), float(self.x))

    @property
    def voxel_volume(self) -> float:
        return float(self.z * self.y * self.x)

    @property
    def anisotropy(self) -> float:
        """How much coarser z sampling is than the finest lateral sampling."""
        return float(self.z / min(self.y, self.x))

    def to_dict(self) -> Dict[str, object]:
        return {
            "z": _num(self.z, 6),
            "y": _num(self.y, 6),
            "x": _num(self.x, 6),
            "unit": self.unit,
            "voxelVolume": _num(self.voxel_volume, 6),
            "anisotropy": _num(self.anisotropy, 3),
        }


@dataclass
class StackData:
    name: str
    channels: Dict[str, np.ndarray]
    calibration: Calibration
    source: str
    default_channel: str = ""
    notes: List[str] = field(default_factory=list)

    @property
    def shape(self) -> tuple[int, int, int]:
        return tuple(int(n) for n in next(iter(self.channels.values())).shape)


# --------------------------------------------------------------------------
# Sample data
# --------------------------------------------------------------------------

CELLS3D_URL = "https://gitlab.com/scikit-image/data/-/raw/2cdc5ce89b334d28f06a58c9f0ca21aa6992a5ba/cells3d.tif"
CELLS3D_SHA256 = "afc7c7d80d38bfde09788b4064ac1e64ec14e88454ab785ebdc8dbba5ca3b222"


def _download_cells3d() -> np.ndarray:
    """Fallback for Pythons without lzma: fetch cells3d.tif once into a user cache."""
    import hashlib
    import os
    import urllib.request
    from pathlib import Path

    import tifffile

    try:  # prefer scikit-image's own registry, so a newer release keeps working
        from skimage.data._registry import registry, registry_urls

        url = registry_urls["data/cells3d.tif"]
        expected = registry["data/cells3d.tif"]
    except Exception:
        url, expected = CELLS3D_URL, CELLS3D_SHA256
    cache = Path(os.environ.get("STACK_STUDIO_CACHE", Path.home() / ".cache" / "stack_analysis_studio"))
    target = cache / "cells3d.tif"

    def digest(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    if not target.exists() or digest(target) != expected:
        cache.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=60) as response, open(partial, "wb") as out:
            out.write(response.read())
        if digest(partial) != expected:
            partial.unlink(missing_ok=True)
            raise RuntimeError("The downloaded cells3d file is damaged (checksum mismatch).")
        partial.replace(target)
    return tifffile.imread(target)


def load_cells3d() -> StackData:
    """scikit-image ``cells3d``: 60×2×256×256, membranes + nuclei (download on first use)."""
    try:
        import lzma  # noqa: F401  (pooch needs it; scikit-image then misreports "pooch missing")
        has_lzma = True
    except ImportError:
        has_lzma = False
    try:
        if has_lzma:
            from skimage import data

            volume = data.cells3d()
        else:
            # Python built without lzma (xz): pooch cannot be imported, so download
            # the same file directly and check it against scikit-image's checksum.
            volume = _download_cells3d()
    except Exception as exc:  # pooch / urllib raise several network/IO error types
        raise RuntimeError(
            "Could not download the cells3d sample (internet is needed on first "
            "use). Load the synthetic sample instead, which works offline. "
            f"Details: {exc}"
        ) from exc
    return StackData(
        name="cells3d (fluorescence cells)",
        channels={
            "nuclei": np.ascontiguousarray(volume[:, 1]),
            "membranes": np.ascontiguousarray(volume[:, 0]),
        },
        calibration=Calibration(0.29, 0.26, 0.26, "µm"),
        source="scikit-image data.cells3d (Allen Institute for Cell Science)",
        default_channel="nuclei",
    )


def synthetic_stack(seed: int = 7) -> StackData:
    """Offline sample: blurry blobs that dim with depth, plus noise."""
    rng = np.random.default_rng(seed)
    shape = (48, 160, 160)
    cal = Calibration(0.5, 0.25, 0.25, "µm")
    zz, yy, xx = np.meshgrid(
        *(np.arange(n) * s for n, s in zip(shape, cal.scale)), indexing="ij"
    )
    signal = np.zeros(shape, dtype=np.float32)
    extent = [n * s for n, s in zip(shape, cal.scale)]
    for _ in range(22):
        radius = rng.uniform(1.8, 3.2)
        center = [rng.uniform(radius, e - radius) for e in extent]
        distance = np.sqrt(
            (zz - center[0]) ** 2 + (yy - center[1]) ** 2 + (xx - center[2]) ** 2
        )
        # Soft-edged ball: 1 inside, falling to 0 over ~0.3 µm at the edge.
        ball = 1.0 / (1.0 + np.exp((distance - radius) / 0.3))
        signal += rng.uniform(0.6, 1.0) * ball.astype(np.float32)
    # Depth attenuation: deeper slices receive and return less light.
    signal *= np.exp(-zz / 40.0).astype(np.float32)
    signal = ndi.gaussian_filter(signal, sigma=(1.0, 1.2, 1.2))
    image = 120.0 + 1800.0 * signal + rng.normal(0.0, 25.0, shape)
    return StackData(
        name="Synthetic blobs (offline)",
        channels={"blobs": np.clip(image, 0, 65535).astype(np.uint16)},
        calibration=cal,
        source=f"Generated in stack_analysis.synthetic_stack(seed={seed})",
        default_channel="blobs",
    )


SAMPLES = {
    "cells3d": load_cells3d,
    "synthetic": synthetic_stack,
}


# --------------------------------------------------------------------------
# Microscope files
# --------------------------------------------------------------------------

# Transmitted-light channels: shown, but not the default for segmentation.
_TRANSMITTED = ("dic", "brightfield", "bright field", "phase", "trans")


def load_nd2(path: str, bin_xy: int = 1) -> StackData:
    """Read a Nikon .nd2 z-stack (Z, [C], Y, X) with its voxel size from the metadata.

    ``bin_xy`` > 1 averages bin_xy × bin_xy pixels (reduces memory and time; the
    calibration is scaled to match). Multi-position or time-lapse files are refused.
    """
    import nd2

    if not isinstance(bin_xy, int) or bin_xy < 1:
        raise ValueError("bin_xy must be a positive integer.")
    try:
        handle = nd2.ND2File(path)
    except Exception as exc:  # nd2 raises several error types for bad files
        raise ValueError(f"Could not read the ND2 file: {exc}") from exc
    with handle as f:
        sizes = dict(f.sizes)
        extra = {k: n for k, n in sizes.items() if k not in ("Z", "C", "Y", "X") and n > 1}
        if extra:
            raise ValueError(f"Only single z-stacks are supported; this file also has {extra}.")
        if sizes.get("Z", 1) < 2:
            raise ValueError("This ND2 file has no z-stack (only one slice).")
        if f.is_rgb:
            raise ValueError("RGB ND2 files are not supported.")
        voxel = f.voxel_size()
        data = np.asarray(f.asarray()).reshape([sizes.get(k, 1) for k in ("Z", "C", "Y", "X")])
        names = [ch.channel.name for ch in f.metadata.channels] if f.metadata.channels else []
        objective = f.metadata.channels[0].microscope.objectiveName if f.metadata.channels else ""

    names = names if len(names) == data.shape[1] else [f"channel {i + 1}" for i in range(data.shape[1])]
    notes = [f"Objective: {objective}"] if objective else []
    return _stack_from_array(data, names, (voxel.z, voxel.y, voxel.x), path, "Nikon ND2", bin_xy, notes)


# --------------------------------------------------------------------------
# Calibration helpers
# --------------------------------------------------------------------------

def nice_length(extent: float, fraction: float = 0.2) -> float:
    """Largest 1/2/5 × 10^n length not longer than ``fraction`` of ``extent``."""
    target = float(extent) * fraction
    if not math.isfinite(target) or target <= 0:
        return 1.0
    power = 10 ** math.floor(math.log10(target))
    for step in (5, 2, 1):
        if step * power <= target:
            return float(step * power)
    return float(power)


def calibration_summary(stack: StackData, cal: Calibration) -> Dict[str, object]:
    shape = stack.shape
    extent = [n * s for n, s in zip(shape, cal.scale)]
    return {
        **cal.to_dict(),
        "shape": list(shape),
        "extent": [_num(e, 3) for e in extent],
        "stackVolume": _num(extent[0] * extent[1] * extent[2], 3),
        "scaleBarLength": nice_length(min(extent[1], extent[2])),
    }


# --------------------------------------------------------------------------
# Z-axis profile
# --------------------------------------------------------------------------

def _threshold(values: np.ndarray, method: str) -> float:
    low, high = float(values.min()), float(values.max())
    if low == high:
        return high  # constant image: nothing is foreground
    if method == "li":
        return float(filters.threshold_li(values))
    return float(filters.threshold_otsu(values))


def z_profile(volume: np.ndarray, cal: Calibration) -> Dict[str, object]:
    """Per-slice intensity and quality metrics along z."""
    data = np.asarray(volume, dtype=np.float32)
    threshold = _threshold(data, "otsu")
    slices = []
    for index, plane in enumerate(data):
        foreground = plane > threshold
        fg_values = plane[foreground]
        bg_values = plane[~foreground]
        snr = None
        if fg_values.size and bg_values.size > 1:
            noise = float(bg_values.std())
            if noise > 0:
                snr = (float(fg_values.mean()) - float(bg_values.mean())) / noise
        slices.append(
            {
                "index": index,
                "z": _num(index * cal.z, 4),
                "mean": _num(plane.mean(), 3),
                "max": _num(plane.max(), 3),
                "std": _num(plane.std(), 3),
                # Variance of the Laplacian: high for sharp edges (and for noise).
                "focus": _num(ndi.laplace(plane).var(), 3),
                "foregroundPercent": _num(foreground.mean() * 100, 3),
                "snr": _num(snr, 3),
            }
        )

    means = np.array([s["mean"] for s in slices], dtype=float)
    focus = np.array([s["focus"] for s in slices], dtype=float)
    brightest = int(np.argmax(means))
    baseline = float(means.min())
    half_index = None
    if means[brightest] > baseline:
        half_level = baseline + 0.5 * (means[brightest] - baseline)
        below = np.nonzero(means[brightest:] < half_level)[0]
        if below.size:
            half_index = brightest + int(below[0])
    return {
        "threshold": _num(threshold, 3),
        "slices": slices,
        "brightestSlice": brightest,
        "bestFocusSlice": int(np.argmax(focus)),
        "halfIntensitySlice": half_index,
        "halfIntensityDepth": (
            _num((half_index - brightest) * cal.z, 4) if half_index is not None else None
        ),
    }


# --------------------------------------------------------------------------
# 3D segmentation
# --------------------------------------------------------------------------

def _ellipsoid_footprint(radius: float, scale: Sequence[float]) -> np.ndarray:
    """Boolean footprint of a sphere with a physical radius on an anisotropic grid."""
    half = [max(0, int(math.floor(radius / s))) for s in scale]
    grids = np.meshgrid(
        *(np.arange(-h, h + 1) * s for h, s in zip(half, scale)), indexing="ij"
    )
    return sum(g ** 2 for g in grids) <= radius ** 2 + 1e-9


def _remove_small(labels: np.ndarray, min_voxels: int) -> tuple[np.ndarray, int]:
    counts = np.bincount(labels.ravel())
    small = np.nonzero(counts < min_voxels)[0]
    small = small[small != 0]
    if small.size:
        labels = labels.copy()
        labels[np.isin(labels, small)] = 0
    return labels, int(small.size)


class _StepClock:
    """Adds the time since the previous call to ``timings[step]`` (no-op without a dict)."""

    def __init__(self, timings: Dict[str, float] | None) -> None:
        import time

        self._now = time.perf_counter
        self.timings = timings
        self.last = self._now()

    def __call__(self, step: str) -> None:
        if self.timings is None:
            return
        now = self._now()
        self.timings[step] = self.timings.get(step, 0.0) + now - self.last
        self.last = now


def _watershed_markers(
    distance: np.ndarray, labels: np.ndarray, radius: float, scale: Sequence[float], peak_search: str
) -> np.ndarray:
    """Seed labels for the watershed: local maxima of the distance map, one region per peak.

    "exact": skimage ``peak_local_max`` with an ellipsoid footprint of physical
    ``radius``. Its maximum filter visits every footprint voxel for every image
    voxel, so the cost is O(N·F) and F ∝ (radius / voxel size)³.

    "fast": a box-shaped maximum filter of the same half-widths. A box is
    separable into three 1-D passes, and SciPy's 1-D running maximum is O(n)
    whatever the window, so the cost is O(N). Every object that found no peak
    (a bigger neighbour can suppress it) gets its own maximum as a seed, so no
    object is lost.
    """
    mask = labels > 0
    if peak_search == "exact":
        peaks = peak_local_max(
            distance, footprint=_ellipsoid_footprint(radius, scale), labels=labels, exclude_border=False
        )
        peak_mask = np.zeros(mask.shape, dtype=bool)
        peak_mask[tuple(peaks.T)] = True
    else:
        size = [2 * max(0, int(math.floor(radius / s))) + 1 for s in scale]
        local_max = ndi.maximum_filter(distance, size=size, mode="constant", cval=0.0)
        peak_mask = mask & (distance == local_max)
        # bincount instead of np.unique: counting is O(N), sorting would be O(N log N).
        size_of = np.bincount(labels.ravel())
        seeded = np.bincount(labels[peak_mask], minlength=size_of.size)
        missing = np.nonzero((size_of > 0) & (seeded == 0))[0]
        missing = missing[missing != 0]
        if missing.size:
            positions = ndi.maximum_position(distance, labels, missing)
            peak_mask[tuple(np.array(positions).T)] = True
    # Flat-topped maxima give several adjacent peaks; merge them into one marker.
    markers, _ = ndi.label(peak_mask, structure=np.ones((3, 3, 3), dtype=bool))
    return markers


def segment_3d(
    volume: np.ndarray,
    cal: Calibration,
    method: str = "otsu",
    manual_threshold: float | None = None,
    sigma: float = 0.5,
    min_volume: float = 5.0,
    split_touching: bool = True,
    min_distance: float = 2.0,
    peak_search: str = "fast",
    timings: Dict[str, float] | None = None,
) -> tuple[np.ndarray, Dict[str, object]]:
    """Smooth → threshold → 26-connected labels → size filter → optional watershed.

    ``sigma``, ``min_distance`` (physical length) and ``min_volume`` (physical
    volume) are in calibrated units so results do not depend on voxel size.
    ``timings``, if given, receives the seconds spent in each step (for profiling).
    ``peak_search`` chooses how watershed seeds are found: "fast" (default,
    separable box maximum filter, O(N)) or "exact" (Day 03/04: ellipsoid
    footprint, O(N·F) where F grows with (min_distance / voxel size)³).
    """
    if peak_search not in PEAK_SEARCH:
        raise ValueError(f"Peak search must be one of: {', '.join(PEAK_SEARCH)}.")
    if method not in THRESHOLD_METHODS:
        raise ValueError(f"Threshold method must be one of: {', '.join(THRESHOLD_METHODS)}.")
    for label, value in (("Sigma", sigma), ("Minimum volume", min_volume), ("Minimum distance", min_distance)):
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{label} must be zero or a positive number.")

    clock = _StepClock(timings)
    data = np.asarray(volume, dtype=np.float32)
    sigma_voxels = tuple(sigma / s for s in cal.scale)
    smoothed = ndi.gaussian_filter(data, sigma=sigma_voxels) if sigma > 0 else data
    clock("smoothing")

    if method == "manual":
        if manual_threshold is None or not math.isfinite(manual_threshold):
            raise ValueError("Enter a numeric manual threshold.")
        threshold = float(manual_threshold)
    else:
        threshold = _threshold(smoothed, method)
    mask = smoothed > threshold
    clock("threshold")

    labels, _count = ndi.label(mask, structure=np.ones((3, 3, 3), dtype=bool))
    clock("labelling")
    min_voxels = max(1, int(math.ceil(min_volume / cal.voxel_volume)))
    labels, removed = _remove_small(labels, min_voxels)
    before_split = int(np.count_nonzero(np.bincount(labels.ravel())[1:]))
    clock("size filter")

    if split_touching and before_split:
        mask = labels > 0
        # Distance in physical units, so anisotropic voxels are handled correctly.
        distance = ndi.distance_transform_edt(mask, sampling=cal.scale)
        clock("distance transform")
        markers = _watershed_markers(distance, labels, max(min_distance, min(cal.scale)), cal.scale, peak_search)
        clock("watershed seeds")
        labels = segmentation.watershed(-distance, markers, mask=mask)
        clock("watershed")
        labels, removed_fragments = _remove_small(labels, min_voxels)
        removed += removed_fragments

    labels, _, _ = segmentation.relabel_sequential(labels)
    labels = labels.astype(np.int32)
    clock("relabel")
    object_count = int(labels.max())
    info = {
        "method": method,
        "threshold": _num(threshold, 3),
        "sigma": _num(sigma, 4),
        "sigmaVoxels": [_num(s, 3) for s in sigma_voxels],
        "minVolume": _num(min_volume, 4),
        "minVoxels": min_voxels,
        "splitTouching": bool(split_touching),
        "minDistance": _num(min_distance, 4),
        "peakSearch": peak_search,
        "objectCount": object_count,
        "objectsBeforeSplit": before_split,
        "removedSmall": removed,
        "foregroundPercent": _num((labels > 0).mean() * 100, 3),
    }
    return labels, info


# --------------------------------------------------------------------------
# Object statistics
# --------------------------------------------------------------------------

def _surface_area(mask: np.ndarray, cal: Calibration) -> float:
    """Marching-cubes area of a blurred mask; raw binary meshes overestimate by ~10 %."""
    sigma_voxels = [0.75 * min(cal.scale) / s for s in cal.scale]
    pad = [int(math.ceil(3 * s)) + 1 for s in sigma_voxels]
    padded = np.pad(mask.astype(np.float32), [(p, p) for p in pad])
    blurred = ndi.gaussian_filter(padded, sigma=sigma_voxels)
    for candidate in (blurred, np.pad(mask.astype(np.float32), 1)):
        try:
            verts, faces, _n, _v = measure.marching_cubes(candidate, level=0.5, spacing=cal.scale)
            return float(measure.mesh_surface_area(verts, faces))
        except (ValueError, RuntimeError):
            continue  # e.g. a single voxel blurs below 0.5: fall back to the raw mask
    return 0.0


def object_stats(
    labels: np.ndarray, volume: np.ndarray, cal: Calibration
) -> List[Dict[str, object]]:
    objects = []
    raw = np.asarray(volume, dtype=np.float32)
    for index, bounds in enumerate(ndi.find_objects(labels), start=1):
        if bounds is None:
            continue
        mask = labels[bounds] == index
        voxels = int(mask.sum())
        if not voxels:
            continue
        object_volume = voxels * cal.voxel_volume
        area = _surface_area(mask, cal)
        diameter = (6.0 * object_volume / math.pi) ** (1.0 / 3.0)
        # Sphericity = area of a sphere with the same volume / measured area.
        sphericity = (math.pi ** (1 / 3) * (6 * object_volume) ** (2 / 3) / area) if area > 0 else None
        if sphericity is not None:
            sphericity = min(1.0, sphericity)  # mesh discretisation can push it just above 1
        coords = np.argwhere(mask)
        offset = np.array([s.start for s in bounds])
        centroid = (coords.mean(axis=0) + offset) * np.array(cal.scale)
        z_start, z_end = int(bounds[0].start), int(bounds[0].stop - 1)
        objects.append(
            {
                "label": index,
                "voxels": voxels,
                "volume": _num(object_volume, 4),
                "surfaceArea": _num(area, 4),
                "equivalentDiameter": _num(diameter, 4),
                "sphericity": _num(sphericity, 4),
                "zStart": z_start,
                "zEnd": z_end,
                "zExtent": _num((z_end - z_start + 1) * cal.z, 4),
                "centroidSlice": int(round(coords[:, 0].mean() + offset[0])),
                "centroidZ": _num(centroid[0], 4),
                "centroidY": _num(centroid[1], 4),
                "centroidX": _num(centroid[2], 4),
                "meanIntensity": _num(raw[bounds][mask].mean(), 3),
            }
        )
    return objects


def objects_per_slice(labels: np.ndarray) -> List[int]:
    # np.unique includes the background label 0, which count_nonzero ignores.
    return [int(np.count_nonzero(np.unique(plane))) for plane in labels]


def summarize_objects(objects: Sequence[Dict[str, object]]) -> Dict[str, object]:
    if not objects:
        return {
            "count": 0,
            "totalVolume": 0.0,
            "meanVolume": None,
            "medianVolume": None,
            "minVolume": None,
            "maxVolume": None,
            "meanDiameter": None,
            "meanSphericity": None,
        }
    volumes = np.array([o["volume"] for o in objects], dtype=float)
    diameters = np.array([o["equivalentDiameter"] for o in objects], dtype=float)
    sphericity = [o["sphericity"] for o in objects if o["sphericity"] is not None]
    return {
        "count": len(objects),
        "totalVolume": _num(volumes.sum(), 4),
        "meanVolume": _num(volumes.mean(), 4),
        "medianVolume": _num(np.median(volumes), 4),
        "minVolume": _num(volumes.min(), 4),
        "maxVolume": _num(volumes.max(), 4),
        "meanDiameter": _num(diameters.mean(), 4),
        "meanSphericity": _num(np.mean(sphericity), 4) if sphericity else None,
    }


# --------------------------------------------------------------------------
# Biofilm structure (COMSTAT-style)
# --------------------------------------------------------------------------

def biofilm_metrics(mask: np.ndarray, cal: Calibration, substrate: str = "auto") -> Dict[str, object]:
    """COMSTAT-style structure of a biomass mask (z, y, x), after Heydorn et al. 2000.

    The stack need not contain the glass: thickness is measured from the *base*,
    the first slice (counted from the substrate side) that contains biomass. So it
    is the thickness *within the imaged range*; if biomass touches the first or
    last slice of the stack the biofilm may continue outside it, which is flagged.

    ``substrate`` says which end of the stack faces the substrate: "first" (slice
    0), "last", or "auto" (the side where most of the biomass lies, because
    biofilms are widest near their base).

    Every quantity is one pass over the voxels: O(N) time, O(Y·X) extra memory.
    """
    if substrate not in SUBSTRATE_SIDES:
        raise ValueError(f"Substrate side must be one of: {', '.join(SUBSTRATE_SIDES)}.")
    mask = np.asarray(mask, dtype=bool)
    if mask.ndim != 3:
        raise ValueError("The biomass mask must be 3D (z, y, x).")
    depth, height, width = mask.shape
    dz, dy, dx = cal.scale
    area_per_slice = mask.sum(axis=(1, 2))  # voxels per slice
    coverage_profile = area_per_slice / float(height * width) * 100.0
    occupied = np.nonzero(area_per_slice)[0]
    biovolume = float(mask.sum()) * cal.voxel_volume
    field_area = height * width * dy * dx

    if substrate == "auto":
        if occupied.size:
            centre = float((area_per_slice * np.arange(depth)).sum() / area_per_slice.sum())
            middle = (occupied[0] + occupied[-1]) / 2.0
            side = "first" if centre <= middle else "last"
        else:
            side = "first"
    else:
        side = substrate
    oriented = mask if side == "first" else mask[::-1]

    result: Dict[str, object] = {
        "substrateSide": side,
        "substrateSetting": substrate,
        "biovolume": _num(biovolume, 4),
        "biomassPerArea": _num(biovolume / field_area, 4),
        "fieldArea": _num(field_area, 4),
        "coverageProfile": [_num(v, 3) for v in coverage_profile],
        "touchesFirstSlice": bool(area_per_slice[0] > 0),
        "touchesLastSlice": bool(area_per_slice[-1] > 0),
    }
    if not occupied.size:
        result.update({
            "baseSlice": None, "baseCoverage": 0.0, "projectedCoverage": 0.0,
            "meanThickness": 0.0, "meanThicknessCovered": None, "maxThickness": 0.0,
            "roughness": None, "surfaceArea": 0.0, "surfaceToBiovolume": None,
            "possiblyTruncated": False,
        })
        return result

    oriented_occupied = np.nonzero(oriented.any(axis=(1, 2)))[0]
    base = int(oriented_occupied[0])
    # Thickness of each (y, x) column: from the base up to its highest biomass voxel.
    has_biomass = oriented.any(axis=0)
    top = depth - 1 - np.argmax(oriented[::-1], axis=0)  # index of highest biomass voxel
    thickness = np.where(has_biomass, (top - base + 1) * dz, 0.0)
    mean_thickness = float(thickness.mean())  # COMSTAT includes empty columns (thickness 0)
    roughness = float(np.abs(thickness - mean_thickness).mean() / mean_thickness) if mean_thickness > 0 else None

    # Surface = exposed voxel faces (COMSTAT convention), each face with its physical area.
    padded = np.pad(mask, 1)
    face_area = (dy * dx, dz * dx, dz * dy)  # faces normal to z, y, x
    faces = 0.0
    for axis, area in enumerate(face_area):
        faces += np.count_nonzero(np.diff(padded, axis=axis)) * area
    base_index = base if side == "first" else depth - 1 - base
    result.update({
        "baseSlice": base_index,
        "baseCoverage": _num(coverage_profile[base_index], 3),
        "projectedCoverage": _num(has_biomass.mean() * 100.0, 3),
        "meanThickness": _num(mean_thickness, 4),
        "meanThicknessCovered": _num(thickness[has_biomass].mean(), 4),
        "maxThickness": _num(thickness.max(), 4),
        "roughness": _num(roughness, 4),
        "surfaceArea": _num(faces, 4),
        "surfaceToBiovolume": _num(faces / biovolume, 4),
        "possiblyTruncated": bool(area_per_slice[0] > 0 or area_per_slice[-1] > 0),
    })
    return result


# --------------------------------------------------------------------------
# OME-TIFF (e.g. the cropped test stack, readable by Fiji / Bio-Formats / BiofilmQ)
# --------------------------------------------------------------------------

_UNIT_FACTORS = {"µm": 1.0, "um": 1.0, "micron": 1.0, "nm": 1e-3, "mm": 1e3}


def load_ome_tiff(path: str, bin_xy: int = 1) -> StackData:
    """Read an OME-TIFF z-stack ((Z, C, Y, X) or (Z, Y, X)) with its physical voxel size."""
    import xml.etree.ElementTree as ET

    import tifffile

    if not isinstance(bin_xy, int) or bin_xy < 1:
        raise ValueError("bin_xy must be a positive integer.")
    try:
        with tifffile.TiffFile(path) as tif:
            series = tif.series[0]
            axes = series.axes.upper()
            data = series.asarray()
            ome = tif.ome_metadata
    except Exception as exc:
        raise ValueError(f"Could not read the TIFF file: {exc}") from exc
    if not ome:
        raise ValueError("This TIFF has no OME metadata, so its voxel size is unknown.")
    extra = [a for a, n in zip(axes, data.shape) if a not in "ZCYX" and n > 1]
    if extra:
        raise ValueError(f"Only single z-stacks are supported; this file also has axes {extra}.")
    keep = [a for a in axes if a in "ZCYX"]
    data = data.reshape([n for a, n in zip(axes, data.shape) if a in "ZCYX"])
    if "C" not in keep:  # single channel: add a channel axis of length 1
        data, keep = data[..., None], [*keep, "C"]
    if sorted(keep) != sorted("ZCYX"):
        raise ValueError(f"Expected z, y and x axes, found {''.join(keep)}.")
    data = np.transpose(data, [keep.index(a) for a in "ZCYX"])
    if data.shape[0] < 2:
        raise ValueError("This TIFF has no z-stack (only one slice).")

    root = ET.fromstring(ome)
    ns = {"ome": root.tag.split("}")[0].strip("{")} if root.tag.startswith("{") else {}
    pixels = root.find(".//ome:Pixels", ns) if ns else root.find(".//Pixels")
    if pixels is None:
        raise ValueError("The OME metadata has no Pixels element.")

    def size(axis: str) -> float:
        value = pixels.get(f"PhysicalSize{axis}")
        if value is None:
            raise ValueError(f"The OME metadata has no PhysicalSize{axis}.")
        unit = pixels.get(f"PhysicalSize{axis}Unit", "µm")
        if unit not in _UNIT_FACTORS:
            raise ValueError(f"Unsupported unit {unit!r} for PhysicalSize{axis}.")
        return float(value) * _UNIT_FACTORS[unit]

    voxel = (size("Z"), size("Y"), size("X"))
    channel_nodes = pixels.findall("ome:Channel", ns) if ns else pixels.findall("Channel")
    names = [c.get("Name") or f"channel {i + 1}" for i, c in enumerate(channel_nodes)]
    if len(names) != data.shape[1]:
        names = [f"channel {i + 1}" for i in range(data.shape[1])]
    return _stack_from_array(data, names, voxel, path, "OME-TIFF", bin_xy, [])


def _stack_from_array(data, names, voxel, path, kind, bin_xy, notes) -> StackData:
    """Shared tail of the file loaders: optional x/y binning, channels, calibration."""
    if bin_xy > 1:
        z, c, y, x = data.shape
        y, x = y - y % bin_xy, x - x % bin_xy
        if y == 0 or x == 0:
            raise ValueError("The image is smaller than the binning factor.")
        data = data[:, :, :y, :x].reshape(z, c, y // bin_xy, bin_xy, x // bin_xy, bin_xy)
        data = data.mean(axis=(3, 5)).round().astype(np.uint16)
        notes = [*notes, f"Binned {bin_xy}×{bin_xy} in x/y on import."]
    channels = {name: np.ascontiguousarray(data[:, i]) for i, name in enumerate(names)}
    fluorescent = [n for n in names if not any(t in n.lower() for t in _TRANSMITTED)]
    file_name = str(path).replace("\\", "/").rsplit("/", 1)[-1]
    return StackData(
        name=file_name,
        channels=channels,
        calibration=Calibration(float(voxel[0]), float(voxel[1]) * bin_xy, float(voxel[2]) * bin_xy, "µm"),
        source=f"{kind} file {file_name}",
        default_channel=(fluorescent or names)[0],
        notes=list(notes),
    )


IMAGE_FILE_TYPES = {".nd2": "Nikon ND2", ".tif": "OME-TIFF", ".tiff": "OME-TIFF"}


def load_image_file(path: str, bin_xy: int = 1) -> StackData:
    """Open a microscope z-stack by extension (.nd2, .ome.tif / .tif)."""
    lowered = str(path).lower()
    if lowered.endswith(".nd2"):
        return load_nd2(path, bin_xy)
    if lowered.endswith((".tif", ".tiff")):
        return load_ome_tiff(path, bin_xy)
    raise ValueError("Open a .nd2 or OME-TIFF (.ome.tif) file.")

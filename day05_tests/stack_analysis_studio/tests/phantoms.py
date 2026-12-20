"""Synthetic z-stacks with a known answer ("phantoms"), for accuracy tests.

``synthetic_biofilm`` imitates a young P. aeruginosa biofilm imaged with a GFP
reporter: dome-shaped microcolonies with rough tops and single rod-shaped cells
on a base layer. The true biomass mask is known exactly, then the image is made
the way a microscope would: uneven brightness (a lasI reporter is not uniform),
blur by an anisotropic point-spread function, dimming with depth and noise.

``touching_spheres`` gives separate and touching pairs of spheres with a known
count, for testing whether the watershed splits objects correctly.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi

from stack_analysis import Calibration


@dataclass
class Phantom:
    image: np.ndarray        # uint16 (z, y, x)
    truth: np.ndarray        # bool biomass mask, or int labels for touching_spheres
    calibration: Calibration
    info: dict


def _rod(shape, cal, center, direction, length, radius):
    """Boolean mask of a spherocylinder (a bacterium) inside its bounding box."""
    scale = np.array(cal.scale)
    half = length / 2 + radius
    lo = np.maximum(((np.array(center) - half) / scale).astype(int) - 1, 0)
    hi = np.minimum(((np.array(center) + half) / scale).astype(int) + 2, shape)
    if np.any(hi <= lo):
        return None, None
    grids = np.meshgrid(*(np.arange(a, b) * s for a, b, s in zip(lo, hi, scale)), indexing="ij")
    p = np.stack(grids, axis=-1) - np.array(center)
    d = np.asarray(direction, dtype=float)
    d /= np.linalg.norm(d)
    t = np.clip(p @ d, -length / 2, length / 2)
    dist = np.linalg.norm(p - t[..., None] * d, axis=-1)
    return tuple(slice(a, b) for a, b in zip(lo, hi)), dist <= radius


def synthetic_biofilm(
    seed: int,
    shape: tuple[int, int, int] = (24, 160, 160),
    voxel: tuple[float, float, float] = (0.5, 0.2, 0.2),
    snr: float = 8.0,
    colonies: int = 6,
    single_cells: int = 40,
    base_slice: int = 3,
) -> Phantom:
    rng = np.random.default_rng(seed)
    cal = Calibration(*voxel, "µm")
    dz, dy, dx = cal.scale
    depth, height, width = shape
    truth = np.zeros(shape, dtype=bool)
    brightness = np.zeros(shape, dtype=np.float32)
    y = np.arange(height)[:, None] * dy
    x = np.arange(width)[None, :] * dx
    z_base = base_slice * dz
    max_height = (depth - base_slice - 2) * dz

    # Microcolonies: a height field (dome) with a rough top, so thickness is exact per column.
    rough = ndi.gaussian_filter(rng.normal(size=(height, width)), 6)
    rough /= np.abs(rough).max() or 1.0
    for _ in range(colonies):
        radius = rng.uniform(2.5, 6.0)
        top = rng.uniform(2.0, max_height)
        cy, cx = rng.uniform(radius, height * dy - radius), rng.uniform(radius, width * dx - radius)
        d2 = ((y - cy) ** 2 + (x - cx) ** 2) / radius ** 2
        dome = np.where(d2 < 1, top * np.sqrt(np.clip(1 - d2, 0, 1)) * (1 + 0.25 * rough), 0.0)
        layers = np.floor(np.clip(dome, 0, max_height) / dz + 0.5).astype(int)  # voxels per column
        z_index = np.arange(depth)[:, None, None]
        colony = (z_index >= base_slice) & (z_index < base_slice + layers[None])
        truth |= colony
        brightness[colony] = np.maximum(brightness[colony], rng.uniform(0.45, 1.0))

    # Single cells lying on the base: rods 1.5–3 µm long, 0.7–0.9 µm wide, random orientation.
    for _ in range(single_cells):
        angle = rng.uniform(0, np.pi)
        center = (z_base + 0.45, rng.uniform(1, height * dy - 1), rng.uniform(1, width * dx - 1))
        box, rod = _rod(shape, cal, center, (0.0, np.sin(angle), np.cos(angle)), rng.uniform(1.5, 3.0), rng.uniform(0.35, 0.45))
        if box is None:
            continue
        truth[box] |= rod
        brightness[box] = np.where(rod, np.maximum(brightness[box], rng.uniform(0.3, 0.8)), brightness[box])

    # Within-colony heterogeneity of the reporter (cell-to-cell variation).
    texture = 1 + 0.2 * ndi.gaussian_filter(rng.normal(size=shape), (0.5, 2, 2))
    signal = brightness * texture.astype(np.float32)
    # Point-spread function: ~0.2 µm laterally (FWHM ≈ 0.5 µm), ~0.6 µm axially.
    signal = ndi.gaussian_filter(signal, sigma=(0.6 / dz, 0.2 / dy, 0.2 / dx))
    signal *= np.exp(-np.maximum(np.arange(depth) * dz - z_base, 0) / 25.0)[:, None, None]
    amplitude = 2000.0
    noise = amplitude * 0.7 / snr
    image = 300.0 + amplitude * signal + rng.normal(0.0, noise, shape)
    return Phantom(
        image=np.clip(image, 0, 65535).astype(np.uint16),
        truth=truth,
        calibration=cal,
        info={"seed": seed, "snr": snr, "colonies": colonies, "singleCells": single_cells, "baseSlice": base_slice},
    )


def touching_spheres(seed: int, pairs: int = 6, singles: int = 6, overlap: float = 0.15,
                     voxel=(0.5, 0.25, 0.25), snr: float = 12.0) -> Phantom:
    """Spheres (radius 1.6–2.4 µm) on a grid: some alone, some in touching pairs. Truth = labels."""
    rng = np.random.default_rng(seed)
    cal = Calibration(*voxel, "µm")
    cells = pairs + singles
    columns = int(np.ceil(np.sqrt(cells)))
    pitch = 12.0  # µm between grid cells, so different groups never touch
    extent = (12.0, columns * pitch, columns * pitch)
    shape = tuple(int(round(e / s)) for e, s in zip(extent, cal.scale))
    grids = np.meshgrid(*(np.arange(n) * s for n, s in zip(shape, cal.scale)), indexing="ij")
    truth = np.zeros(shape, dtype=np.int32)
    label = 0
    order = rng.permutation(cells)
    for slot in range(cells):
        gy, gx = divmod(int(order[slot]), columns)
        centre = np.array([6.0, (gy + 0.5) * pitch, (gx + 0.5) * pitch])
        if slot < pairs:
            r1, r2 = rng.uniform(1.6, 2.4, 2)
            angle = rng.uniform(0, np.pi)
            direction = np.array([0.0, np.sin(angle), np.cos(angle)])
            gap = (r1 + r2) * (1 - overlap)
            spheres = [(centre - direction * gap / 2, r1), (centre + direction * gap / 2, r2)]
        else:
            spheres = [(centre, rng.uniform(1.6, 2.4))]
        for c, r in spheres:
            label += 1
            inside = sum((g - ci) ** 2 for g, ci in zip(grids, c)) <= r ** 2
            truth[inside & (truth == 0)] = label
    signal = ndi.gaussian_filter((truth > 0).astype(np.float32), sigma=(0.6 / cal.z, 0.2 / cal.y, 0.2 / cal.x))
    image = 200.0 + 1500.0 * signal + rng.normal(0.0, 1500.0 / snr, shape)
    return Phantom(np.clip(image, 0, 65535).astype(np.uint16), truth, cal,
                   {"seed": seed, "objects": label, "pairs": pairs, "singles": singles})


def match_objects(truth: np.ndarray, predicted: np.ndarray) -> dict:
    """One-to-one matching: a predicted object matches the true object that holds its centroid.

    Returns true positives, false positives, false negatives, precision, recall and F1
    (the detection score used by e.g. the Cell Tracking Challenge DET measure).
    """
    n_pred = int(predicted.max())
    centroids = ndi.center_of_mass(predicted > 0, predicted, range(1, n_pred + 1)) if n_pred else []
    used: set[int] = set()
    tp = 0
    for c in centroids:
        idx = tuple(int(round(v)) for v in c)
        hit = int(truth[idx]) if all(0 <= i < n for i, n in zip(idx, truth.shape)) else 0
        if hit and hit not in used:
            used.add(hit)
            tp += 1
    n_true = int(len(np.unique(truth)) - 1)
    fp, fn = n_pred - tp, n_true - tp
    precision = tp / n_pred if n_pred else 0.0
    recall = tp / n_true if n_true else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1,
            "trueCount": n_true, "foundCount": n_pred}


def dice(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a.astype(bool), b.astype(bool)
    total = a.sum() + b.sum()
    return float(2 * np.logical_and(a, b).sum() / total) if total else 1.0

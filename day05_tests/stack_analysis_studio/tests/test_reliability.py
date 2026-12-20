"""RELIABILITY: does the app behave correctly when things are unusual or wrong?

Bad user input, odd stacks (empty, constant, one voxel, two slices), damaged or
unsupported files, and repeatability (same input → exactly the same output).
"""

from __future__ import annotations

import hashlib
import json
import shutil

import numpy as np
import pytest
import tifffile

from conftest import CROP_META, CROP_PATH, settings
from analysis_service import parse_analysis_settings, parse_calibration, run_analysis
from reporting import build_analysis_markdown, read_analysis_markdown
from stack_analysis import Calibration, StackData, load_image_file, synthetic_stack


def _fingerprint(analysis: dict) -> str:
    return hashlib.sha256(json.dumps(analysis, sort_keys=True, allow_nan=False).encode()).hexdigest()


BAD_SETTINGS = [
    ({"method": "magic"}, "Otsu, Li or manual"),
    ({"method": "manual"}, "manual threshold"),
    ({"method": "manual", "manualThreshold": "abc"}, "must be a number"),
    ({"sigma": -1}, "Smoothing sigma"),
    ({"sigma": float("nan")}, "Smoothing sigma"),
    ({"minVolume": "lots"}, "Minimum volume"),
    ({"minDistance": 0}, "Minimum distance"),
    ({"splitTouching": "yes"}, "true or false"),
    ({"peakSearch": "slow"}, "Peak search"),
    ({"substrate": "top"}, "Substrate side"),
]
BAD_CALIBRATION = [
    ({"z": 0, "y": 1, "x": 1, "unit": "µm"}, "Voxel size z"),
    ({"z": -0.5, "y": 1, "x": 1, "unit": "µm"}, "Voxel size z"),
    ({"z": "inf", "y": 1, "x": 1, "unit": "µm"}, "Voxel size z"),
    ({"z": 1, "y": None, "x": 1, "unit": "µm"}, "Voxel size y"),
    ({"z": 1, "y": 1, "x": 1, "unit": "inch"}, "Unit"),
]


def test_bad_input_is_refused_with_a_clear_message(record):
    messages = []
    for values, expected in BAD_SETTINGS:
        with pytest.raises(ValueError, match=expected) as info:
            parse_analysis_settings({**settings(), **values})
        messages.append(f"{values} → {info.value}")
    for values, expected in BAD_CALIBRATION:
        with pytest.raises(ValueError, match=expected) as info:
            parse_calibration(values)
        messages.append(f"{values} → {info.value}")
    record(
        "Bad settings are refused with a clear message",
        what=f"{len(messages)} invalid inputs: unknown methods, missing or non-numeric thresholds, negative/NaN/infinite values, wrong types and units.",
        why="Both interfaces send user input through the same parser; it must never crash or silently use a wrong value.",
        result=f"All {len(messages)} refused, each with a message that names the field.",
        metrics={"examples": messages}, category="Reliability", dataset="—",
    )


EDGE_CASES = {
    "empty (all zero)": np.zeros((6, 32, 32), np.uint16),
    "constant": np.full((6, 32, 32), 1000, np.uint16),
    "one bright voxel": np.pad(np.full((1, 1, 1), 5000, np.uint16), ((2, 3), (15, 16), (15, 16))),
    "two slices only": np.random.default_rng(0).integers(0, 3000, (2, 40, 40)).astype(np.uint16),
    "all foreground": np.full((5, 16, 16), 60000, np.uint16) - np.random.default_rng(1).integers(0, 50, (5, 16, 16)).astype(np.uint16),
    "very anisotropic 1×64×64": np.random.default_rng(2).integers(0, 3000, (3, 64, 64)).astype(np.uint16),
}


def test_unusual_stacks_do_not_crash(record):
    rows = []
    for name, image in EDGE_CASES.items():
        cal = Calibration(5.0, 0.1, 0.1) if "anisotropic" in name else Calibration(0.5, 0.2, 0.2)
        stack = StackData(name, {"c": image}, cal, "edge case", "c")
        analysis, labels = run_analysis(stack, "edge", cal, "c", settings())
        json.dumps(analysis, allow_nan=False)  # the web sends this as JSON: no NaN allowed
        assert labels.shape == image.shape
        rows.append(f"{name}: {analysis['summary']['count']} objects, biovolume {analysis['biofilm']['biovolume']}")
    record(
        "Unusual stacks are analysed without crashing",
        what="Empty, constant, single-voxel, two-slice, fully bright and extremely anisotropic stacks through the whole analysis.",
        why="Real data can be blank (wrong channel), saturated or very thin; the app must give a sensible empty result, not an error page.",
        result=f"All {len(rows)} finish and give valid JSON (no NaN): " + "; ".join(rows),
        metrics={"cases": rows}, category="Reliability", dataset="Edge-case stacks",
    )


def test_damaged_and_unsupported_files_are_refused(record, tmp_path, nd2_path_optional):
    cases = []
    junk = tmp_path / "random.nd2"
    junk.write_bytes(np.random.default_rng(0).bytes(4096))
    cases.append(("random bytes named .nd2", junk))
    text = tmp_path / "notes.tif"
    text.write_text("this is not an image")
    cases.append(("text file named .tif", text))
    plain = tmp_path / "plain.tif"
    tifffile.imwrite(plain, np.zeros((5, 16, 16), np.uint16))
    cases.append(("TIFF without OME metadata (no voxel size)", plain))
    single = tmp_path / "single.ome.tif"
    tifffile.imwrite(single, np.zeros((1, 16, 16), np.uint16), ome=True,
                     metadata={"axes": "ZYX", "PhysicalSizeX": 0.1, "PhysicalSizeY": 0.1, "PhysicalSizeZ": 0.5})
    cases.append(("OME-TIFF with a single slice", single))
    other = tmp_path / "image.png"
    other.write_bytes(b"\x89PNG")
    cases.append(("unsupported extension .png", other))
    if nd2_path_optional is not None:
        truncated = tmp_path / "truncated.nd2"
        with open(nd2_path_optional, "rb") as src:
            truncated.write_bytes(src.read(2_000_000))  # first 2 MB of the real 433 MB file
        cases.append(("real ND2 cut off after 2 MB", truncated))
    rows = []
    for name, path in cases:
        with pytest.raises(ValueError) as info:
            load_image_file(str(path))
        rows.append(f"{name} → {str(info.value)[:90]}")
    with pytest.raises(ValueError, match="bin_xy"):
        load_image_file(str(CROP_PATH), bin_xy=0)
    record(
        "Damaged and unsupported files are refused",
        what="Random bytes, a text file, a TIFF without voxel size, a single-slice stack, a wrong file type" + (" and a truncated copy of the real ND2" if nd2_path_optional else "") + "; also an invalid binning factor.",
        why="A file that cannot be measured correctly must be refused with a reason, never analysed with a guessed voxel size.",
        result=f"All {len(rows)} refused with a readable message.",
        metrics={"cases": rows}, category="Reliability", dataset="Damaged files",
    )


def test_same_input_gives_identical_output(record, crop_stack):
    fingerprints = {}
    # The exact method is slow at this pixel size (see test_complexity), so it uses a 192² window.
    window = StackData("window", {"A488": np.ascontiguousarray(crop_stack.channels["A488"][:, :192, :192])},
                       crop_stack.calibration, "crop window", "A488")
    for method, stack, repeats in (("fast", crop_stack, 3), ("exact", window, 2)):
        runs = [_fingerprint(run_analysis(stack, "file", stack.calibration, "A488",
                                          settings(peakSearch=method))[0]) for _ in range(repeats)]
        assert len(set(runs)) == 1
        fingerprints[method] = runs[0][:16]
    a = synthetic_stack(seed=11).channels["blobs"]
    b = synthetic_stack(seed=11).channels["blobs"]
    c = synthetic_stack(seed=12).channels["blobs"]
    assert np.array_equal(a, b) and not np.array_equal(a, c)
    record(
        "Repeatability: same input, identical result",
        what="The real biofilm crop analysed 3 times (fast seed search) and a 192² window of it twice (exact, Day 04 method); synthetic data generated twice with the same random seed.",
        why="Classical image analysis has no hidden randomness, so results must be bit-for-bit repeatable; random test data must be reproducible from its seed.",
        result=f"Identical results (SHA-256 of the whole analysis: fast {fingerprints['fast']}…, exact {fingerprints['exact']}…); same seed → same synthetic stack, different seed → different stack.",
        metrics=fingerprints, category="Reliability", dataset="Real biofilm crop",
    )


def test_ome_tiff_units_and_report_round_trip(record, tmp_path, crop_stack):
    # Voxel size written in nm must be read back as µm.
    path = tmp_path / "nm.ome.tif"
    tifffile.imwrite(path, np.zeros((4, 2, 8, 8), np.uint16), ome=True,
                     metadata={"axes": "ZCYX", "PhysicalSizeX": 108.3, "PhysicalSizeXUnit": "nm",
                               "PhysicalSizeY": 108.3, "PhysicalSizeYUnit": "nm",
                               "PhysicalSizeZ": 500, "PhysicalSizeZUnit": "nm",
                               "Channel": {"Name": ["DIC", "GFP"]}})
    stack = load_image_file(str(path))
    assert stack.calibration.scale == pytest.approx((0.5, 0.1083, 0.1083))
    assert stack.default_channel == "GFP", "a transmitted-light channel must not be the default"
    # The committed crop is unchanged (protects the regression baseline).
    pixels = crop_stack.channels["A488"]
    assert hashlib.sha256(np.ascontiguousarray(pixels).tobytes()).hexdigest() == CROP_META["sha256_pixels"]
    # Markdown report: biofilm section present and the embedded data reads back identically.
    analysis, _ = run_analysis(crop_stack, "file", crop_stack.calibration, "A488", settings())
    report = tmp_path / "report.md"
    report.write_text(build_analysis_markdown(analysis), encoding="utf-8")
    assert "## Biofilm structure (COMSTAT-style)" in report.read_text(encoding="utf-8")
    assert read_analysis_markdown(report) == json.loads(json.dumps(analysis))
    record(
        "File formats: units, default channel, crop integrity, report round trip",
        what="An OME-TIFF with voxel size in nm, a DIC + GFP channel order, the committed crop's pixel checksum, and the exported Markdown report read back in.",
        why="Wrong units would scale every volume by 10⁹; DIC must not be segmented by default; the test data and the reports must stay trustworthy.",
        result="nm converted to µm; GFP chosen over DIC; crop checksum matches; report contains the biofilm section and its embedded data is identical after reading back.",
        category="Reliability", dataset="Real biofilm crop + generated files",
    )


@pytest.fixture
def nd2_path_optional():
    from conftest import ND2_PATH

    return ND2_PATH if ND2_PATH.exists() else None

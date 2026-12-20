"""WEB INTERFACE (server side): the Flask API, tested over HTTP with Flask's test client.

Covers the new file upload (ND2 / OME-TIFF), its error handling, clean-up of
temporary files, and that the web gives *exactly* the same analysis as calling
the shared analysis code directly — for the real biofilm and the training data
(synthetic blobs, cells3d).
"""

from __future__ import annotations

import glob
import io
import os
import tempfile
import time

import numpy as np
import pytest

from conftest import CROP_PATH, settings
from analysis_service import run_analysis
from reporting import ANALYSIS_DATA_START
from stack_analysis import load_image_file, synthetic_stack
from web_app import create_app


def wait(client, reply, timeout=600.0):
    assert reply.status_code == 202, reply.get_json()
    job_id = reply.get_json()["jobId"]
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/api/jobs/{job_id}").get_json()["job"]
        if job["state"] != "running":
            return job["result"]
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def upload(client, path, bin_xy=1, name=None):
    with open(path, "rb") as handle:
        return client.post("/api/upload", data={"file": (handle, name or os.path.basename(path)), "binXY": str(bin_xy)},
                           content_type="multipart/form-data")


def _upload_dirs():
    return set(glob.glob(os.path.join(tempfile.gettempdir(), "stack_studio_upload_*")))


def test_upload_real_crop_and_analyse(record):
    before = _upload_dirs()
    client = create_app().test_client()
    start = time.perf_counter()
    loaded = wait(client, upload(client, CROP_PATH))
    upload_seconds = time.perf_counter() - start
    assert loaded["ok"], loaded
    stack = loaded["stack"]
    assert stack["key"] == "file" and stack["shape"] == [27, 512, 512] and stack["channels"] == ["A488"]
    assert stack["calibration"]["z"] == 0.5 and stack["calibration"]["x"] == pytest.approx(0.108333)
    assert _upload_dirs() == before, "the uploaded temporary file must be deleted after loading"
    png = client.get(f"/api/slice/13.png?v={stack['version']}")
    assert png.status_code == 200 and png.mimetype == "image/png"

    start = time.perf_counter()
    result = wait(client, client.post("/api/analyze", json=settings()))
    web_seconds = time.perf_counter() - start
    assert result["ok"], result
    core_stack = load_image_file(str(CROP_PATH))
    start = time.perf_counter()
    expected, _ = run_analysis(core_stack, "file", core_stack.calibration, "A488", result["analysis"]["settings"])
    core_seconds = time.perf_counter() - start
    assert result["analysis"] == expected, "web and direct analysis must be identical"

    report = client.get("/api/export/report.md").data.decode("utf-8")
    assert "## Biofilm structure (COMSTAT-style)" in report and ANALYSIS_DATA_START in report
    csv = client.get("/api/export/objects.csv").data.decode("utf-8-sig").strip().splitlines()
    assert len(csv) == expected["summary"]["count"] + 1
    record(
        "Web: upload the real biofilm, analyse, export",
        what="The OME-TIFF crop uploaded through POST /api/upload, analysed as a background job, then the Markdown report and the objects CSV downloaded.",
        why="This is the new Day 05 path for your own data in the browser; it must give the same numbers as the desktop app.",
        result=(f"Upload + load {upload_seconds:.1f} s; calibration read from the file; temporary upload deleted; "
                f"analysis identical to the direct call (web {web_seconds:.1f} s vs direct {core_seconds:.1f} s, "
                f"so the web adds ≈ {max(web_seconds - core_seconds, 0):.1f} s); report has the biofilm section."),
        metrics={"uploadSeconds": upload_seconds, "webSeconds": web_seconds, "coreSeconds": core_seconds},
        category="Interface", interface="web (Flask API)", dataset="Real biofilm crop",
    )


@pytest.mark.real_nd2
def test_upload_original_nd2(record, nd2_path):
    client = create_app().test_client()
    start = time.perf_counter()
    loaded = wait(client, upload(client, nd2_path, bin_xy=4))
    seconds = time.perf_counter() - start
    assert loaded["ok"], loaded
    assert loaded["stack"]["shape"] == [27, 512, 512]
    assert loaded["stack"]["calibration"]["x"] == pytest.approx(0.433333)
    assert loaded["stack"]["defaultChannel"] == "A488"
    assert any("Binned 4×4" in note for note in loaded["stack"]["notes"])
    record(
        "Web: upload the original 433 MB ND2 (binned 4×4)",
        what=f"{nd2_path.name} uploaded through the API with 4×4 binning.",
        why="Shows the web can take a real microscope file of this size and keeps its calibration (scaled by the binning).",
        result=f"Uploaded and loaded in {seconds:.1f} s; 27 × 512 × 512, voxel x/y 0.433 µm (= 4 × 0.108), A488 default.",
        metrics={"seconds": seconds}, category="Interface", interface="web (Flask API)", dataset="Real biofilm ND2",
    )


def test_upload_errors(record):
    app = create_app()
    client = app.test_client()
    cases = {}
    reply = client.post("/api/upload", data={}, content_type="multipart/form-data")
    cases["no file"] = (reply.status_code, reply.get_json()["error"])
    reply = client.post("/api/upload", data={"file": (io.BytesIO(b"x"), "photo.jpg")}, content_type="multipart/form-data")
    cases["wrong type (.jpg)"] = (reply.status_code, reply.get_json()["error"])
    reply = upload(client, CROP_PATH, bin_xy=3)
    cases["binning 3"] = (reply.status_code, reply.get_json()["error"])
    junk = client.post("/api/upload", data={"file": (io.BytesIO(np.random.default_rng(0).bytes(5000)), "broken.nd2")},
                       content_type="multipart/form-data")
    result = wait(client, junk)
    cases["damaged .nd2 (job)"] = ("job error", result["error"])
    assert not result["ok"]
    app.config["MAX_CONTENT_LENGTH"] = 1000  # simulate a file larger than the limit
    reply = upload(client, CROP_PATH)
    cases["larger than the limit"] = (reply.status_code, reply.get_json()["error"])
    assert [c[0] for c in cases.values()] == [400, 400, 400, "job error", 413]
    assert client.get("/api/state").get_json()["stack"] is None, "a failed upload must not replace the stack"
    record(
        "Web: bad uploads are refused",
        what="Upload without a file, a .jpg, an invalid binning factor, a damaged .nd2 and a file over the size limit.",
        why="The browser must always get a JSON error it can show, never a server crash or a half-loaded stack.",
        result="; ".join(f"{name} → {status}: {message}" for name, (status, message) in cases.items()),
        metrics={k: list(v) for k, v in cases.items()}, category="Reliability", interface="web (Flask API)", dataset="Damaged files",
    )


@pytest.mark.parametrize("key", ("synthetic", "cells3d"))
def test_training_data_through_the_web(record, key):
    client = create_app().test_client()
    loaded = wait(client, client.post("/api/sample", json={"key": key}))
    if not loaded["ok"]:
        pytest.skip(loaded["error"])
    result = wait(client, client.post("/api/analyze", json=settings()))
    assert result["ok"], result
    stack = synthetic_stack() if key == "synthetic" else __import__("stack_analysis").load_cells3d()
    expected, _ = run_analysis(stack, key, stack.calibration, stack.default_channel, result["analysis"]["settings"])
    assert result["analysis"] == expected
    a = result["analysis"]
    s, b = a["summary"], a["biofilm"]
    record(
        f"Web: {key} sample (training data)",
        what=f"The {key} sample loaded and analysed through the web API with default settings.",
        why="The training data used during the course must keep working in the web interface and match the desktop logic.",
        result=(f"{s['count']} objects, mean volume {s['meanVolume']} µm³, mean diameter {s['meanDiameter']} µm, "
                f"mean sphericity {s['meanSphericity']}; foreground {a['segmentation']['foregroundPercent']} %; identical to the direct call."),
        metrics={"summary": s, "biovolume": b["biovolume"], "channel": a["channel"]},
        category="Interface", interface="web (Flask API)", dataset=f"Training data: {key}",
    )

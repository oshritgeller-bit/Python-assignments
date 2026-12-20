"""Run the whole Day 05 validation and write a report a person can read.

    python run_validation.py           # everything that runs on this computer (~3–4 min)
    python run_validation.py --full    # also the full-resolution ND2 (adds ~1–2 min)
    python run_validation.py --report-only   # rebuild the report from the last results

Writes ../TEST_REPORT.md (for GitHub), ../test_report.html (to open in a browser)
and the charts in ../assets/. Every test explains in plain language what it
checked, why, and what came out; pytest decides pass / fail / skip.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DAY = HERE.parent
OUTPUT = HERE / "tests" / "_output"
ASSETS = DAY / "assets"
PY = sys.executable

# Validated categorical order (colour-blind safe on white): purple, teal, amber, pink.
PURPLE, TEAL, AMBER, PINK = "#7c3aed", "#0d9488", "#d97706", "#db2777"
INK, MUTED, GRID = "#1f1a2e", "#6b6480", "#e9e5f5"
CATEGORIES = ("Reliability", "Accuracy", "Time complexity", "Real data", "Interface")
ICON = {"passed": "✅", "failed": "❌", "skipped": "⏭️"}
CATEGORY_ICON = {"Reliability": "🛡️", "Accuracy": "🎯", "Time complexity": "⏱️", "Real data": "🦠", "Interface": "🖥️"}


def run(command, env=None) -> tuple[int, str, float]:
    start = time.perf_counter()
    done = subprocess.run(command, cwd=HERE, env={**os.environ, **(env or {})}, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr, time.perf_counter() - start


def run_everything(full: bool) -> dict:
    extra = {}
    args = [PY, "-m", "pytest", "tests", "-q", "-p", "no:logging"] + (["--full"] if full else [])
    code, out, seconds = run(args, {"STACK_STUDIO_RESULTS": "results.json"})
    extra["suite"] = {"exit": code, "seconds": seconds, "summary": out.strip().splitlines()[-1] if out.strip() else ""}
    print("Day 05 suite:", extra["suite"]["summary"])
    code, out, seconds = run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_stack_analysis.py",
                              "test_web_app.py", "test_napari_panel.py", "--rootdir", ".", "-c", os.devnull])
    extra["legacy"] = {"exit": code, "seconds": seconds, "summary": out.strip().splitlines()[-1]}
    print("Day 03/04 unit tests:", extra["legacy"]["summary"])
    code, out, seconds = run([PY, "test_app_e2e.py"])
    extra["e2e"] = {"exit": code, "seconds": seconds, "summary": out.strip().splitlines()[-1] if out.strip() else ""}
    print("Day 04 desktop end-to-end:", extra["e2e"]["summary"])
    (OUTPUT / "extra.json").write_text(json.dumps(extra, indent=1))
    return extra


# ------------------------------------------------------------------ charts


def _style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=12, color=INK, fontweight="bold", pad=12)
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#c9c2dd")
    ax.tick_params(colors=MUTED)


def make_charts(results: dict) -> dict[str, str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    ASSETS.mkdir(exist_ok=True)
    figures = [r["figure"] for t in results["tests"] for r in t["records"] if r.get("figure")]
    charts = {}

    scaling = next((f for f in figures if f["kind"] == "scaling"), None)
    if scaling:
        n = np.array(scaling["voxels"], float)
        fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=150)
        series = [("total", "Whole analysis", PURPLE), ("distance transform", "Distance transform  O(N)", TEAL),
                  ("watershed", "Watershed  O(N log N)", AMBER), ("watershed seeds", "Seed search (fast)  O(N)", PINK)]
        for key, label, color in series:
            t = np.array(scaling["stages"][key])
            slope = np.polyfit(np.log(n), np.log(t), 1)[0]
            ax.loglog(n, t, "-o", color=color, lw=2, ms=6, label=f"{label} · slope {slope:.2f}")
        ref = scaling["stages"]["total"][0] * n / n[0]
        ax.loglog(n, ref, "--", color="#a8a3b8", lw=1.2, label="Linear reference (slope 1)")
        _style(ax, "Run time grows linearly with stack size", "Voxels N (log scale)", "Seconds (log scale)")
        ax.legend(frameon=False, fontsize=8, labelcolor=INK)
        fig.tight_layout()
        fig.savefig(ASSETS / "scaling.png")
        plt.close(fig)
        charts["scaling"] = "assets/scaling.png"

    seeds = next((f for f in figures if f["kind"] == "seed_search"), None)
    if seeds:
        d = seeds["minDistance"]
        fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=150)
        ax.semilogy(d, seeds["seconds"]["exact"], "-o", color=PURPLE, lw=2, ms=7, label="Exact, Day 04  O(N·F)")
        ax.semilogy(d, seeds["seconds"]["fast"], "-o", color=TEAL, lw=2, ms=7, label="Fast, Day 05  O(N)")
        for name, color in (("exact", PURPLE), ("fast", TEAL)):
            ax.annotate(f"{seeds['seconds'][name][-1]:.2f} s", (d[-1], seeds["seconds"][name][-1]),
                        textcoords="offset points", xytext=(8, 0), va="center", color=INK, fontsize=9)
        _style(ax, "Seed search: the footprint makes Day 04 slow", "min_distance (µm)", "Seconds (log scale)")
        ax.set_xlim(d[0] - 0.1, d[-1] + 0.45)
        ax.legend(frameon=False, fontsize=9, labelcolor=INK)
        fig.tight_layout()
        fig.savefig(ASSETS / "seed_search.png")
        plt.close(fig)
        charts["seed_search"] = "assets/seed_search.png"

    accuracy = sorted((f for f in figures if f["kind"] == "accuracy_vs_snr"), key=lambda f: -f["snr"])
    if accuracy:
        fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=150)
        x = np.arange(len(accuracy))
        for offset, (key, label, color) in zip((-0.18, 0, 0.18), (("biovolume", "Biovolume", PURPLE),
                                                                 ("meanThickness", "Mean thickness", TEAL),
                                                                 ("projectedCoverage", "Coverage", AMBER))):
            means = [f["summary"][key]["mean"] * 100 for f in accuracy]
            cis = [f["summary"][key]["ci95"] * 100 for f in accuracy]
            ax.errorbar(x + offset, means, yerr=cis, fmt="o", color=color, ms=7, capsize=4, lw=2, label=label)
        ax.axhline(0, color="#a8a3b8", lw=1)
        ax.set_xticks(x, [f"SNR {f['snr']:g}" for f in accuracy])
        _style(ax, "Error vs ground truth (30 random biofilms per level)", "Image quality (signal-to-noise)",
               "Error, % (mean ± 95 % CI)")
        ax.legend(frameon=False, fontsize=9, labelcolor=INK, ncol=3, loc="lower left")
        fig.tight_layout()
        fig.savefig(ASSETS / "accuracy.png")
        plt.close(fig)
        charts["accuracy"] = "assets/accuracy.png"
    return charts


# ------------------------------------------------------------------ report


def load_results() -> dict:
    results = json.loads((OUTPUT / "results.json").read_text())
    full = OUTPUT / "results_full.json"
    if full.exists():  # the --full run may come from an earlier session
        extra = json.loads(full.read_text())
        known = {t["id"] for t in results["tests"] if t["outcome"] != "skipped"}
        results["tests"] = [t for t in results["tests"] if not (t["id"] in {x["id"] for x in extra["tests"]} and t["outcome"] == "skipped")]
        results["tests"] += [t for t in extra["tests"] if t["id"] not in known and t["outcome"] != "skipped"]
        results["fullRun"] = extra["created"]
    return results


def entries(results):
    for test in results["tests"]:
        if test["records"]:
            for record in test["records"]:
                yield test, record
        else:
            name = test["id"].split("::")[-1].replace("_", " ")
            yield test, {"title": name, "category": "Real data" if "real" in test["id"] else "Interface",
                         "what": "", "why": "", "result": test["message"].split(": ", 1)[-1][:200],
                         "interface": "", "dataset": ""}


def write_markdown(results, extra, charts) -> str:
    rows = list(entries(results))
    lines = [
        "<p align=\"center\"><img src=\"assets/report_banner.svg\" alt=\"Day 05 test report\" width=\"100%\"></p>",
        "",
        f"> 💜 **Generated** {results['created']} by `run_validation.py` · Python {results['python']} · {results['platform']}"
        + (f" · full-resolution run {results['fullRun']}" if results.get("fullRun") else ""),
        "",
        "## 🟣 Summary",
        "",
        "| Category | ✅ Passed | ❌ Failed | ⏭️ Skipped |",
        "|:--|--:|--:|--:|",
    ]
    for category in CATEGORIES:
        mine = [t for t, r in rows if r["category"] == category]
        counts = {o: sum(t["outcome"] == o for t in mine) for o in ("passed", "failed", "skipped")}
        lines.append(f"| {CATEGORY_ICON[category]} {category} | {counts['passed']} | {counts['failed']} | {counts['skipped']} |")
    if extra:
        lines += ["", f"Day 03/04 tests, kept and re-run: unit tests **{extra['legacy']['summary']}**, "
                      f"desktop end-to-end **{extra['e2e']['summary']}**."]
    interfaces = {}
    for t, r in rows:
        if r.get("interface") and r["interface"] != "core":
            interfaces.setdefault(r["interface"], set()).add(r.get("dataset", ""))
    lines += ["", "| Interface | Datasets tested through it |", "|:--|:--|"]
    lines += [f"| {name} | {', '.join(sorted(d for d in ds if d))} |" for name, ds in sorted(interfaces.items())]
    chart_for = {"Accuracy": "accuracy", "Time complexity": "scaling"}
    for category in CATEGORIES:
        mine = [(t, r) for t, r in rows if r["category"] == category]
        if not mine:
            continue
        lines += ["", "---", "", f"## {CATEGORY_ICON[category]} {category}", ""]
        if chart_for.get(category) in charts:
            lines += [f"<p align=\"center\"><img src=\"{charts[chart_for[category]]}\" width=\"720\" alt=\"{category} chart\"></p>", ""]
        if category == "Time complexity" and "seed_search" in charts:
            lines += [f"<p align=\"center\"><img src=\"{charts['seed_search']}\" width=\"720\" alt=\"Seed search chart\"></p>", ""]
        for test, r in mine:
            where = " · ".join(x for x in (r.get("dataset"), r.get("interface")) if x and x != "—")
            lines += [f"### {ICON[test['outcome']]} {r['title']}", ""]
            if where:
                lines += [f"<sub>🟪 {where} · {test['duration']:.1f} s</sub>", ""]
            if r.get("what"):
                lines += [f"- **What:** {r['what']}", f"- **Why:** {r['why']}"]
            lines += [f"- **Result:** {r['result'] if test['outcome'] != 'skipped' else 'Skipped: ' + test['message'].split(': ', 1)[-1]}", ""]
            if test["outcome"] == "failed":
                lines += ["<details><summary>Failure details</summary>", "", "```", test["message"], "```", "</details>", ""]
    lines += ["", "<p align=\"center\"><sub>💜 Every number above was measured by the tests on this computer; re-run with "
                  "<code>python run_validation.py</code>.</sub></p>", ""]
    return "\n".join(lines)


def write_html(results, extra, charts) -> str:
    cards = []
    for category in CATEGORIES:
        mine = [(t, r) for t, r in entries(results) if r["category"] == category]
        if not mine:
            continue
        chart_key = {"Accuracy": "accuracy", "Time complexity": "scaling"}.get(category)
        imgs = "".join(f'<img src="{charts[k]}" alt="">' for k in (chart_key, "seed_search" if category == "Time complexity" else None)
                       if k and k in charts)
        items = "".join(
            f'<article class="test {t["outcome"]}"><h3>{ICON[t["outcome"]]} {html.escape(r["title"])}</h3>'
            f'<p class="where">{html.escape(" · ".join(x for x in (r.get("dataset"), r.get("interface")) if x and x != "—"))}</p>'
            + (f'<p><b>What</b> {html.escape(r["what"])}</p><p><b>Why</b> {html.escape(r["why"])}</p>' if r.get("what") else "")
            + f'<p class="result"><b>Result</b> {html.escape(r["result"] if t["outcome"] != "skipped" else "Skipped: " + t["message"].split(": ", 1)[-1])}</p></article>'
            for t, r in mine)
        cards.append(f'<section><h2>{CATEGORY_ICON[category]} {category}</h2>{imgs}{items}</section>')
    total = {o: sum(t["outcome"] == o for t in results["tests"]) for o in ("passed", "failed", "skipped")}
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Day 05 Test Report</title><style>
:root{{--bg:#faf8ff;--card:#fff;--ink:#1f1a2e;--muted:#6b6480;--accent:#7c3aed;--soft:#ede9fe;--ok:#0d9488;--bad:#db2777}}
@media (prefers-color-scheme: dark){{:root{{--bg:#15111f;--card:#1f1930;--ink:#f3f0ff;--muted:#b3a9cf;--soft:#2e2447}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,Segoe UI,Helvetica,Arial,sans-serif}}
header{{background:linear-gradient(135deg,#2e1065,#6d28d9 55%,#a78bfa);color:#fff;padding:36px 24px}}
header h1{{margin:0 0 6px;font-size:30px}} header p{{margin:0;opacity:.9}}
main{{max-width:980px;margin:0 auto;padding:16px}} section{{margin:28px 0}} h2{{border-bottom:2px solid var(--soft);padding-bottom:6px}}
.pills span{{display:inline-block;margin:10px 8px 0 0;padding:6px 14px;border-radius:999px;background:rgba(255,255,255,.18);font-weight:600}}
.test{{background:var(--card);border-left:4px solid var(--accent);border-radius:12px;padding:12px 16px;margin:12px 0;box-shadow:0 1px 3px rgba(60,30,120,.08)}}
.test.failed{{border-color:var(--bad)}} .test.skipped{{border-color:var(--muted);opacity:.8}} .test h3{{margin:0 0 4px;font-size:16px}}
.where{{color:var(--muted);font-size:13px;margin:0 0 6px}} .test p{{margin:4px 0}} .result{{background:var(--soft);border-radius:8px;padding:6px 10px}}
img{{max-width:100%;display:block;margin:12px auto;border-radius:10px;background:#fff}}
</style></head><body><header><h1>Day 05 · Test report</h1><p>Stack Analysis Studio · generated {html.escape(results['created'])} · Python {results['python']}</p>
<div class="pills"><span>✅ {total['passed']} passed</span><span>❌ {total['failed']} failed</span><span>⏭️ {total['skipped']} skipped</span></div></header>
<main>{''.join(cards)}</main></body></html>"""


BANNER = """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="120" viewBox="0 0 900 120" role="img" aria-label="Day 05 test report">
  <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2e1065"/><stop offset="0.55" stop-color="#6d28d9"/><stop offset="1" stop-color="#a78bfa"/></linearGradient></defs>
  <rect width="900" height="120" rx="18" fill="url(#g)"/>
  <text x="36" y="52" fill="#ddd6fe" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="15" font-weight="600" letter-spacing="4">DAY 05 · STACK ANALYSIS STUDIO</text>
  <text x="36" y="90" fill="#ffffff" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="32" font-weight="700">Test report</text>
  <g fill="#ede9fe"><circle cx="760" cy="60" r="10" fill-opacity="0.5"/><circle cx="795" cy="48" r="16" fill-opacity="0.75"/><circle cx="838" cy="66" r="12"/></g>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--full", action="store_true", help="include the full-resolution ND2 analysis")
    parser.add_argument("--report-only", action="store_true", help="only rebuild the report from the last results")
    args = parser.parse_args()
    extra_path = OUTPUT / "extra.json"
    extra = None if args.report_only else run_everything(args.full)
    if extra is None and extra_path.exists():
        extra = json.loads(extra_path.read_text())
    results = load_results()
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "report_banner.svg").write_text(BANNER)
    charts = make_charts(results)
    (DAY / "TEST_REPORT.md").write_text(write_markdown(results, extra, charts), encoding="utf-8")
    (DAY / "test_report.html").write_text(write_html(results, extra, charts), encoding="utf-8")
    failed = sum(t["outcome"] == "failed" for t in results["tests"])
    print(f"Report: {DAY / 'TEST_REPORT.md'} and {DAY / 'test_report.html'} ({failed} failed)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

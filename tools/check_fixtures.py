#!/usr/bin/env python3
"""Heme synthetic fixture checker (WP 1.1c; dev-only, Pillow + numpy).

Runs `<heme> render <file> --page N --dpi D -o <tmp>/out.ppm` for every fixture
page at every requested dpi, then checks the rendered image against
`tests/fixtures/synthetic/expected/<name>.json`:

  * exact dimensions per page (expected JSON `sizes["<dpi>"][page-1]`)
  * probe pixels (top-left pixel coordinates; |channel delta| <= probe tol)
  * checks:
      - ink-bbox:    ink = pixel with any channel < 247 (not within 8 of white);
                     optional `region` clip; edges compared to expected bbox with tol
      - ink-fraction: ink share in percent within expected +/- tol (pp)
      - alpha-opaque: PNG render has alpha == 255 on every pixel
  * goldens (only if `<name>-<dpi>.png` exists under --goldens): MAE <= 0.25,
    p99 channel-max delta <= 12, pixels with delta > 16 <= 0.05%

JSON schema (see tools/fixtures/README.md):
  {
    "name": "paths-basic",
    "pages": 1,
    "size": {"72": [[200,150]], "144": [[400,300]]},
    "probes": {"72": [{"page":1,"x":10,"y":20,"rgb":[0,0,0],"tol":0}], "144": [...]},
    "checks": {"72": [{"type":"ink-bbox","page":1,"bbox":[x0,y0,x1,y1],"tol":2}], "144": [...]}
  }
(The legacy `sizes` / `by_dpi` layout is also accepted if present.)

Exit codes: 0 all pass; 1 fixture/check failure; 2 usage or missing binary.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

try:
    import numpy as np
    from PIL import Image
except ImportError as exc:  # pragma: no cover - environment guard
    print(f"check_fixtures: missing dependency: {exc} (pip install -r tools/requirements.txt)", file=sys.stderr)
    sys.exit(2)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURES = REPO_ROOT / "tests" / "fixtures" / "synthetic"
DEFAULT_GOLDENS = REPO_ROOT / "tests" / "golden"
RENDER_TIMEOUT_S = 30.0

# Golden thresholds (frozen: docs/phase0/TOLERANCES.md + PLAN §6).
GOLDEN_MAE_MAX = 0.25
GOLDEN_P99_MAX = 12.0
GOLDEN_FRAC_GT16_MAX = 0.0005  # 0.05 %
INK_THRESHOLD = 247  # ink = any channel < 247 (not within 8 of white)


class Result:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.checks = 0

    def fail(self, msg: str) -> None:
        self.failures.append(msg)


def parse_dpis(text: str) -> list[int]:
    out: list[int] = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            raise ValueError("empty dpi entry")
        dpi = int(part)
        if dpi <= 0 or dpi > 1200:
            raise ValueError(f"dpi out of range: {dpi}")
        out.append(dpi)
    if not out:
        raise ValueError("no dpi given")
    return out


def resolve_heme(path: str) -> str:
    candidate = Path(path)
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    found = shutil.which(path)
    if found:
        return found
    raise FileNotFoundError(f"heme binary not found or not executable: {path}")


def render(heme: str, pdf: Path, page: int, dpi: int, out: Path, result: Result, what: str) -> bool:
    cmd = [heme, "render", str(pdf), "--page", str(page), "--dpi", str(dpi), "-o", str(out)]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=RENDER_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        result.fail(f"{what}: render timeout after {RENDER_TIMEOUT_S:.0f}s")
        return False
    except OSError as exc:
        result.fail(f"{what}: render failed to start: {exc}")
        return False
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or b"").decode("utf-8", "replace").strip().replace("\n", " | ")
        result.fail(f"{what}: render exit {proc.returncode}: {tail[:240]}")
        return False
    if not out.is_file() or out.stat().st_size == 0:
        result.fail(f"{what}: render produced no output file")
        return False
    return True


def load_rgb(path: Path):
    try:
        with Image.open(path) as im:
            return np.asarray(im.convert("RGB"), dtype=np.int16)
    except Exception as exc:  # pragma: no cover - corrupt renderer output
        return exc


def load_rgba(path: Path):
    try:
        with Image.open(path) as im:
            return np.asarray(im.convert("RGBA"), dtype=np.int16)
    except Exception as exc:  # pragma: no cover
        return exc


def ink_mask(arr: np.ndarray) -> np.ndarray:
    return np.min(arr, axis=2) < INK_THRESHOLD


def compute_bbox(mask: np.ndarray):
    ys, xs = np.nonzero(mask)
    if xs.size == 0:
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def check_ink_bbox(arr: np.ndarray, page: int, spec: dict, dpi: int, result: Result, tag: str) -> None:
    x0 = y0 = 0
    x1 = arr.shape[1]
    y1 = arr.shape[0]
    region = spec.get("region")
    if region is not None:
        rx0, ry0, rx1, ry1 = [int(v) for v in region]
        if rx0 < 0 or ry0 < 0 or rx1 > x1 or ry1 > y1 or rx0 >= rx1 or ry0 >= ry1:
            result.fail(f"{tag}: p{page} invalid ink-bbox region {region}")
            return
        x0, y0, x1, y1 = rx0, ry0, rx1, ry1
    sub = arr[y0:y1, x0:x1]
    bbox = compute_bbox(ink_mask(sub))
    want = [int(v) for v in spec["bbox"]]
    tol = int(spec.get("tol", 4 if dpi == 72 else 8))
    if bbox is None:
        result.fail(f"{tag}: p{page} ink-bbox: page/region is blank (expected {want})")
        return
    got = [bbox[0] + x0, bbox[1] + y0, bbox[2] + x0, bbox[3] + y0]
    result.checks += 1
    for i, (g, w) in enumerate(zip(got, want)):
        if abs(g - w) > tol:
            result.fail(f"{tag}: p{page} ink-bbox {got} != {want} (edge {i} delta {abs(g - w)} > {tol})")
            return


def check_ink_fraction(arr: np.ndarray, page: int, spec: dict, result: Result, tag: str) -> None:
    region = spec.get("region")
    if region is not None:
        rx0, ry0, rx1, ry1 = [int(v) for v in region]
        sub = arr[ry0:ry1, rx0:rx1]
    else:
        sub = arr
    if sub.size == 0:
        result.fail(f"{tag}: p{page} ink-fraction: empty region")
        return
    frac = float(ink_mask(sub).mean() * 100.0)
    want = float(spec["percent"])
    tol = float(spec.get("tol", 1.0))
    result.checks += 1
    if abs(frac - want) > tol:
        result.fail(f"{tag}: p{page} ink-fraction {frac:.3f}% != {want:.3f}% +/- {tol:.2f} pp")


def check_alpha_opaque(png_path: Path, page: int, spec: dict, dpi: int, result: Result, tag: str) -> None:
    arr = load_rgba(png_path)
    if isinstance(arr, Exception):
        result.fail(f"{tag}: p{page} alpha-opaque: cannot read PNG: {arr}")
        return
    want_size = spec.get("_size")
    if want_size is not None and [arr.shape[1], arr.shape[0]] != want_size:
        result.fail(f"{tag}: p{page} alpha-opaque PNG size {arr.shape[1]}x{arr.shape[0]} != {want_size[0]}x{want_size[1]}")
        return
    result.checks += 1
    if not bool(np.all(arr[:, :, 3] == 255)):
        bad = int(np.count_nonzero(arr[:, :, 3] != 255))
        result.fail(f"{tag}: p{page} alpha-opaque: {bad} pixels with alpha != 255")


def compare_golden(actual: np.ndarray, golden_path: Path, page: int, result: Result, tag: str) -> None:
    golden = load_rgb(golden_path)
    if isinstance(golden, Exception):
        result.fail(f"{tag}: p{page} golden: cannot read {golden_path.name}: {golden}")
        return
    if actual.shape != golden.shape:
        result.fail(f"{tag}: p{page} golden: size {actual.shape[1]}x{actual.shape[0]} != {golden.shape[1]}x{golden.shape[0]}")
        return
    diff = np.abs(actual - golden)
    mae = float(diff.mean())
    delta = diff.max(axis=2)
    p99 = float(np.percentile(delta, 99))
    frac_gt16 = float(np.mean(delta > 16))
    result.checks += 1
    if mae > GOLDEN_MAE_MAX or p99 > GOLDEN_P99_MAX or frac_gt16 > GOLDEN_FRAC_GT16_MAX:
        result.fail(
            f"{tag}: p{page} golden mismatch MAE={mae:.3f} (<= {GOLDEN_MAE_MAX}) "
            f"p99={p99:.2f} (<= {GOLDEN_P99_MAX}) gt16={frac_gt16 * 100:.4f}% (<= 0.05%)"
        )


def check_fixture(heme: str, pdf: Path, exp: dict, dpis: list[int], goldens_dir: Optional[Path], tmp: Path) -> Result:
    result = Result()
    tag = pdf.stem
    name = exp.get("name")
    if name != tag:
        result.fail(f"{tag}: expected name {name!r} does not match file name")
        return result
    pages = int(exp.get("pages", 0))
    if pages < 1:
        result.fail(f"{tag}: expected JSON has invalid pages={pages}")
        return result
    sizes = exp.get("size", exp.get("sizes", {}))
    probes_root = exp.get("probes")
    checks_root = exp.get("checks")
    by_dpi = exp.get("by_dpi", {})
    for dpi in dpis:
        dpi_key = str(dpi)
        if isinstance(probes_root, dict) and dpi_key in probes_root:
            probes = probes_root.get(dpi_key, [])
            checks = checks_root.get(dpi_key, []) if isinstance(checks_root, dict) else []
        else:
            dpi_spec = by_dpi.get(dpi_key)
            if dpi_spec is None:
                result.fail(f"{tag}: expected JSON missing probes[{dpi_key}]")
                continue
            probes = dpi_spec.get("probes", [])
            checks = dpi_spec.get("checks", [])
        size_list = sizes.get(dpi_key)
        if not isinstance(size_list, list) or len(size_list) != pages:
            result.fail(f"{tag}: expected JSON size[{dpi_key}] must list {pages} page sizes")
            continue
        for page in range(1, pages + 1):
            ptag = f"{tag}@{dpi} p{page}"
            out_ppm = tmp / f"{tag}-{dpi}-p{page}.ppm"
            if not render(heme, pdf, page, dpi, out_ppm, result, ptag):
                continue
            arr = load_rgb(out_ppm)
            if isinstance(arr, Exception):
                result.fail(f"{ptag}: cannot read rendered PPM: {arr}")
                continue
            want_w, want_h = [int(v) for v in size_list[page - 1]]
            if arr.shape[1] != want_w or arr.shape[0] != want_h:
                result.fail(f"{ptag}: dimensions {arr.shape[1]}x{arr.shape[0]} != {want_w}x{want_h}")
                continue
            h, w = arr.shape[0], arr.shape[1]
            for probe in probes:
                if int(probe.get("page", 1)) != page:
                    continue
                x, y = int(probe["x"]), int(probe["y"])
                want = [int(v) for v in probe["rgb"]]
                tol = int(probe.get("tol", 0))
                if x < 0 or y < 0 or x >= w or y >= h:
                    result.fail(f"{ptag}: probe ({x},{y}) out of bounds {w}x{h}")
                    continue
                got = [int(v) for v in arr[y, x]]
                result.checks += 1
                deltas = [abs(got[i] - want[i]) for i in range(3)]
                if max(deltas) > tol:
                    result.fail(f"{ptag}: probe ({x},{y}) got {got} expected {want} (tol {tol}, delta {deltas})")
            png_done = False
            png_path = tmp / f"{tag}-{dpi}-p{page}.png"
            for spec in checks:
                if int(spec.get("page", 1)) != page:
                    continue
                ctype = spec.get("type")
                if ctype == "ink-bbox":
                    check_ink_bbox(arr, page, spec, dpi, result, f"{tag}@{dpi}")
                elif ctype == "ink-fraction":
                    check_ink_fraction(arr, page, spec, result, f"{tag}@{dpi}")
                elif ctype == "alpha-opaque":
                    if not png_done:
                        png_done = True
                        ok = render(heme, pdf, page, dpi, png_path, result, f"{ptag} png")
                        if not ok:
                            continue
                    spec = dict(spec)
                    spec["_size"] = [want_w, want_h]
                    check_alpha_opaque(png_path, page, spec, dpi, result, f"{tag}@{dpi}")
                else:
                    result.fail(f"{ptag}: unknown check type {ctype!r}")
            if goldens_dir is not None:
                candidates = [goldens_dir / f"{tag}-p{page}-{dpi}.png"]
                if page == 1:
                    candidates.append(goldens_dir / f"{tag}-{dpi}.png")
                for golden_path in candidates:
                    if golden_path.is_file():
                        compare_golden(arr, golden_path, page, result, f"{tag}@{dpi}")
    return result


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check Heme renderer output against synthetic fixture probes/checks.",
    )
    parser.add_argument("--heme", required=True, help="path to the heme binary (needs `heme render`)")
    parser.add_argument("--dpi", default="72,144", help="comma-separated dpi list (default: 72,144)")
    parser.add_argument("--fixtures", default=str(DEFAULT_FIXTURES), help="fixture directory (default: tests/fixtures/synthetic)")
    parser.add_argument("--goldens", default=str(DEFAULT_GOLDENS), help="optional golden PNG directory (default: tests/golden)")
    args = parser.parse_args(argv)

    try:
        dpis = parse_dpis(args.dpi)
    except ValueError as exc:
        print(f"check_fixtures: invalid --dpi: {exc}", file=sys.stderr)
        return 2
    try:
        heme = resolve_heme(args.heme)
    except FileNotFoundError as exc:
        print(f"check_fixtures: {exc}", file=sys.stderr)
        return 2
    fixtures_dir = Path(args.fixtures)
    if not fixtures_dir.is_dir():
        print(f"check_fixtures: fixtures directory not found: {fixtures_dir}", file=sys.stderr)
        return 2
    expected_dir = fixtures_dir / "expected"
    if not expected_dir.is_dir():
        print(f"check_fixtures: expected directory not found: {expected_dir}", file=sys.stderr)
        return 2
    goldens_dir = Path(args.goldens) if args.goldens else None
    if goldens_dir is not None and not goldens_dir.is_dir():
        goldens_dir = None

    pdfs = sorted(fixtures_dir.glob("*.pdf"))
    jsons = sorted(expected_dir.glob("*.json"))
    if not pdfs:
        print(f"check_fixtures: no fixtures found in {fixtures_dir}", file=sys.stderr)
        return 2
    pdf_names = {p.stem for p in pdfs}
    json_names = {j.stem for j in jsons}
    failures = 0
    total_checks = 0
    missing_json = sorted(pdf_names - json_names)
    extra_json = sorted(json_names - pdf_names)
    if missing_json:
        print(f"FAIL missing expected JSON: {', '.join(missing_json)}")
        failures += len(missing_json)
    if extra_json:
        print(f"FAIL expected JSON without PDF: {', '.join(extra_json)}")
        failures += len(extra_json)
    fixtures_checked = 0
    with tempfile.TemporaryDirectory(prefix="heme-check-fixtures-") as td:
        tmp = Path(td)
        for pdf in pdfs:
            json_path = expected_dir / f"{pdf.stem}.json"
            if not json_path.is_file():
                continue
            try:
                exp = json.loads(json_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                print(f"FAIL {pdf.stem}: cannot parse {json_path.name}: {exc}")
                failures += 1
                continue
            result = check_fixture(heme, pdf, exp, dpis, goldens_dir, tmp)
            fixtures_checked += 1
            total_checks += result.checks
            if result.failures:
                failures += len(result.failures)
                print(f"FAIL {pdf.stem} ({len(result.failures)} failures)")
                for msg in result.failures:
                    print(f"  {msg}")
            else:
                print(f"PASS {pdf.stem} ({result.checks} checks)")
    print(
        f"check_fixtures: fixtures={fixtures_checked} checks={total_checks} failures={failures} "
        f"dpis={','.join(str(d) for d in dpis)}"
    )
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

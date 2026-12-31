#!/usr/bin/env python3
"""Heme private-corpus harness (Phase 0 P0-HARNESS; dev-only, never shipped).

Reads the private corpus directory named by HEME_CORPUS_DIR, writes references and
renders under the gitignored `.corpus-cache/`, and emits numbers-and-labels-only
reports. Refuses to run in CI unless `--allow-ci` is passed explicitly.

Subcommands:
  init      scan HEME_CORPUS_DIR/*.pdf, hash, page-count, assign opaque labels A1/A2/B1
  refs      generate Poppler P6 PPM references under .corpus-cache/ref/<label>/
  compare   render pages through `heme render`, compute metrics/triage, write JSON
  report    render a numbers-and-labels-only metrics report (guarded against leaks)
  selftest  synthetic-image and synthetic-corpus self-test; touches no private data
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    import numpy as np
except ImportError:  # pragma: no cover - exercised only on a broken environment
    np = None  # type: ignore[assignment]


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = REPO_ROOT / ".corpus-cache"

MANIFEST_VERSION = 1
MANIFEST_FILE = "manifest.json"

# Profile page counts fixed by PLAN.md §2 (21 and 24 pages for the two Chrome/Skia
# books, 4 pages for the legacy Word/Ghostscript profile).
EXPECTED_PAGES = {"A1": 21, "A2": 24, "B1": 4}
PAGE_COUNT_TO_LABEL = {21: "A1", 24: "A2", 4: "B1"}
LABEL_PROFILE = {"A1": "A", "A2": "A", "B1": "B"}

# Poppler flags from the tester protocol (binary P6 PPM, anti-aliasing on, shapes).
REFS_FLAGS = ["-aa", "yes", "-aaVector", "yes", "-thinlinemode", "shape", "-singlefile"]
REF_TIMEOUT_S = 120.0
RENDER_TIMEOUT_S = 30.0
PDFINFO_TIMEOUT_S = 30.0

MAX_PPM_DIM = 16384
MAX_PPM_PIXELS = 64_000_000
MAX_PPM_BYTES = MAX_PPM_PIXELS * 3 + 4096

FLAT_BLOCK = 16
FLAT_EDGE_MARGIN = 8
FLAT_MEAN_MAX = 2.0
FLAT_PASS_MIN = 0.99
NONWHITE_FLAT_PASS_MIN = 0.98
INK_THRESHOLD = 255 - 8  # pixel is ink when any channel is more than 8 below white
INK_FRACTION_TOL = 0.01  # 1.0 percentage point
BLANK_REF_INK_MIN = 0.01
BLANK_OUT_INK_MAX = 0.001
EDGE_DELTA = 32
CLUSTER_DELTA = 32
NONEDGE_MAE_MAX = 0.8
NONEDGE_GT32_MAX = 0.001
NONEDGE_GT128_MAX = 0.0001
REPORT_MAX_CLUSTERS = 32


@dataclass(frozen=True)
class Tolerance:
    mae: float
    p99: float
    gt32: float  # fraction of pixels (0..1)
    gt128: float  # fraction of pixels (0..1)
    flat_pass: float  # fraction of flat blocks (0..1)

    def as_dict(self) -> dict[str, float]:
        return {
            "mae": self.mae,
            "p99": self.p99,
            "gt32": self.gt32,
            "gt128": self.gt128,
            "flat_pass": self.flat_pass,
        }


TOLERANCES: dict[tuple[str, int], Tolerance] = {
    ("A", 72): Tolerance(2.5, 64.0, 0.025, 0.0010, 0.99),
    ("A", 144): Tolerance(2.0, 64.0, 0.020, 0.0008, 0.99),
    ("B", 72): Tolerance(1.5, 48.0, 0.010, 0.0005, 0.99),
    ("B", 144): Tolerance(1.2, 40.0, 0.0075, 0.0003, 0.99),
}


class HarnessError(RuntimeError):
    """Operational or validation failure; messages never include private paths."""


class PpmError(ValueError):
    """Malformed or unsupported PPM input."""


class ReportGuardError(ValueError):
    """A report field would leak a path, filename, suffix or hash."""

    def __init__(self, field: str, reason: str) -> None:
        self.field = field
        self.reason = reason
        super().__init__(f"report refused: field {field} contains a forbidden {reason}")


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #


def _require_numpy() -> None:
    if np is None:
        raise HarnessError("numpy is required: install tools/requirements.txt (numpy, Pillow)")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_write_text(path: Path, text: str, mode: int = 0o600) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = -1
    tmp = ""
    try:
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
        os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fd = -1
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        tmp = ""
    finally:
        if fd >= 0:
            try:
                os.close(fd)
            except OSError:
                pass
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _atomic_write_json(path: Path, payload: Any) -> None:
    _atomic_write_text(path, json.dumps(payload, indent=2, sort_keys=False) + "\n")


def _append_log(cache_dir: Path, name: str, text: str) -> None:
    """Writes local-only diagnostics under .corpus-cache/logs (mode 0600)."""
    try:
        logs_dir = cache_dir / "logs"
        logs_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", name)[:96]
        path = logs_dir / safe_name
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(fd, text.encode("utf-8", errors="replace")[:65536])
        finally:
            os.close(fd)
    except OSError:
        # Diagnostics are best-effort; the harness error itself still surfaces.
        pass


def _run_command(
    args: Sequence[str], timeout_s: float, *, capture_stdout: bool = True
) -> tuple[str, str, int | None, bool]:
    """Runs `args` without a shell; returns (stdout, stderr, exit_code, timed_out).

    Starts a new session so a timeout kills the whole child process group instead
    of leaving a wedged renderer holding the output file.
    """
    try:
        proc = subprocess.Popen(
            list(args),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE if capture_stdout else subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as exc:
        raise HarnessError(f"cannot execute required tool: {args[0]}") from exc
    try:
        out_b, err_b = proc.communicate(timeout=timeout_s)
        return (
            out_b.decode("utf-8", errors="replace") if out_b is not None else "",
            err_b.decode("utf-8", errors="replace") if err_b is not None else "",
            proc.returncode,
            False,
        )
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            try:
                proc.kill()
            except OSError:
                pass
        out_b, err_b = proc.communicate()
        return (
            out_b.decode("utf-8", errors="replace") if out_b is not None else "",
            err_b.decode("utf-8", errors="replace") if err_b is not None else "",
            None,
            True,
        )


def _ci_guard(env: Mapping[str, str], allow_ci: bool) -> None:
    raw = env.get("CI")
    if raw is None:
        return
    if raw.strip().lower() in ("", "0", "false", "no", "off"):
        return
    if allow_ci:
        return
    raise HarnessError(
        "refusing to run while CI is set; pass --allow-ci for an explicit local override"
    )


def _poppler_version() -> str:
    if not shutil.which("pdftoppm"):
        raise HarnessError("pdftoppm not found (poppler-utils required)")
    out, err, rc, timed_out = _run_command(["pdftoppm", "-v"], 10.0, capture_stdout=False)
    del out
    if timed_out:
        raise HarnessError("pdftoppm -v timed out")
    line = (err or "").strip().splitlines()
    if not line:
        raise HarnessError("pdftoppm -v produced no version line")
    return line[0].strip()


# --------------------------------------------------------------------------- #
# PPM reader / writer
# --------------------------------------------------------------------------- #


@dataclass
class PpmImage:
    width: int
    height: int
    rgb: Any  # numpy uint8 array (height, width, 3)


def read_ppm(path: Path) -> PpmImage:
    """Strict binary P6 PPM reader with bounds checks on hostile inputs."""
    _require_numpy()
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise PpmError("cannot stat PPM file") from exc
    if size > MAX_PPM_BYTES:
        raise PpmError("PPM file exceeds size limit")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise PpmError("cannot read PPM file") from exc

    pos = 0
    n = len(data)

    def skip_space_and_comments() -> None:
        nonlocal pos
        while pos < n:
            b = data[pos]
            if b in (0x20, 0x09, 0x0A, 0x0D):
                pos += 1
            elif b == 0x23:  # '#': comment through end of line
                while pos < n and data[pos] not in (0x0A, 0x0D):
                    pos += 1
            else:
                return

    def next_token() -> bytes:
        nonlocal pos
        skip_space_and_comments()
        start = pos
        while pos < n and data[pos] not in (0x20, 0x09, 0x0A, 0x0D, 0x23):
            pos += 1
        if start == pos:
            raise PpmError("malformed PPM header")
        return data[start:pos]

    if next_token() != b"P6":
        raise PpmError("unsupported PPM magic (binary P6 required)")
    try:
        width = int(next_token())
        height = int(next_token())
        maxval = int(next_token())
    except ValueError as exc:
        raise PpmError("non-numeric PPM header field") from exc
    if width <= 0 or height <= 0 or width > MAX_PPM_DIM or height > MAX_PPM_DIM:
        raise PpmError("invalid PPM dimensions")
    if width * height > MAX_PPM_PIXELS:
        raise PpmError("PPM pixel count exceeds limit")
    if maxval != 255:
        raise PpmError("PPM maxval must be 255")
    if pos >= n or data[pos] not in (0x20, 0x09, 0x0A, 0x0D):
        raise PpmError("missing PPM header terminator")
    pos += 1
    raster = data[pos:]
    expected = width * height * 3
    if len(raster) != expected:
        raise PpmError("PPM raster size does not match dimensions")
    rgb = np.frombuffer(raster, dtype=np.uint8).reshape(height, width, 3)
    return PpmImage(width=width, height=height, rgb=rgb)


def ppm_header_valid(path: Path) -> bool:
    """Cheap PPM validity probe (header + exact raster file size) for refs caching."""
    try:
        size = path.stat().st_size
        if size <= 0 or size > MAX_PPM_BYTES:
            return False
        with open(path, "rb") as fh:
            head = fh.read(256)
    except OSError:
        return False
    if not head.startswith(b"P6"):
        return False
    pos = 2
    tokens: list[bytes] = []
    n = len(head)
    while len(tokens) < 3:
        while pos < n and head[pos] in (0x20, 0x09, 0x0A, 0x0D):
            pos += 1
        if pos < n and head[pos] == 0x23:
            while pos < n and head[pos] not in (0x0A, 0x0D):
                pos += 1
            continue
        start = pos
        while pos < n and head[pos] not in (0x20, 0x09, 0x0A, 0x0D, 0x23):
            pos += 1
        if start == pos:
            return False
        tokens.append(head[start:pos])
    try:
        width = int(tokens[0])
        height = int(tokens[1])
        maxval = int(tokens[2])
    except ValueError:
        return False
    if width <= 0 or height <= 0 or width > MAX_PPM_DIM or height > MAX_PPM_DIM:
        return False
    if width * height > MAX_PPM_PIXELS or maxval != 255:
        return False
    if pos >= n or head[pos] not in (0x20, 0x09, 0x0A, 0x0D):
        return False
    header_len = pos + 1
    return size == header_len + width * height * 3


def _ppm_bytes(width: int, height: int, rgb: bytes) -> bytes:
    if len(rgb) != width * height * 3:
        raise ValueError("raster size mismatch")
    return f"P6\n{width} {height}\n255\n".encode("ascii") + rgb


# --------------------------------------------------------------------------- #
# Manifest, init and refs
# --------------------------------------------------------------------------- #


def _corpus_dir_from_env(env: Mapping[str, str] | None = None) -> Path:
    source = os.environ if env is None else env
    raw = source.get("HEME_CORPUS_DIR")
    if not raw:
        raise HarnessError("HEME_CORPUS_DIR is not set")
    path = Path(raw).expanduser()
    if not path.is_dir():
        raise HarnessError("HEME_CORPUS_DIR is not a directory")
    return path.resolve()


def _safe_basename(name: str) -> bool:
    if not name or name in (".", ".."):
        return False
    if "/" in name or "\\" in name or "\x00" in name:
        return False
    if Path(name).name != name:
        return False
    return True


def _resolve_corpus_pdf(corpus_dir: Path, entry: Mapping[str, Any], label: str) -> Path:
    name = entry.get("file")
    if not isinstance(name, str) or not _safe_basename(name):
        raise HarnessError(f"manifest entry for label {label} has an unsafe file name")
    candidate = corpus_dir / name
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise HarnessError(f"corpus file for label {label} is missing from HEME_CORPUS_DIR") from exc
    if resolved.parent != corpus_dir or not resolved.is_file():
        raise HarnessError(f"corpus file for label {label} escapes HEME_CORPUS_DIR")
    return resolved


def _assign_labels(files: Sequence[tuple[str, int, str, int]]) -> dict[str, dict[str, Any]]:
    """Maps (name, pages, sha256, bytes) sorted triples to A1/A2/B1; aborts on mismatch."""
    if len(files) != 3:
        raise HarnessError(f"expected exactly 3 PDF files, found {len(files)}")
    labels: dict[str, dict[str, Any]] = {}
    for name, pages, sha, size in files:
        label = PAGE_COUNT_TO_LABEL.get(pages)
        if label is None:
            raise HarnessError(
                f"profile mismatch: found a {pages}-page PDF; expected page counts 21, 24 and 4"
            )
        if label in labels:
            raise HarnessError(f"profile mismatch: duplicate {pages}-page PDF")
        labels[label] = {
            "file": name,
            "pages": pages,
            "sha256": sha,
            "bytes": size,
            "profile": LABEL_PROFILE[label],
        }
    if set(labels) != set(EXPECTED_PAGES):
        raise HarnessError("profile mismatch: could not assign A1, A2 and B1")
    return {label: labels[label] for label in ("A1", "A2", "B1")}


def _pdf_page_count(path: Path) -> int:
    if not shutil.which("pdfinfo"):
        raise HarnessError("pdfinfo not found (poppler-utils required)")
    out, _err, rc, timed_out = _run_command(["pdfinfo", str(path)], PDFINFO_TIMEOUT_S)
    if timed_out or rc != 0:
        raise HarnessError("pdfinfo failed to read a corpus PDF")
    for line in out.splitlines():
        if line.startswith("Pages:"):
            try:
                pages = int(line.split(":", 1)[1].strip())
            except (IndexError, ValueError):
                break
            if pages > 0:
                return pages
    raise HarnessError("pdfinfo did not report a positive page count")


def init_corpus(corpus_dir: Path, cache_dir: Path) -> dict[str, Any]:
    if not corpus_dir.is_dir():
        raise HarnessError("HEME_CORPUS_DIR is not a directory")
    if not pdftoppm_available():
        raise HarnessError("pdftoppm not found (poppler-utils required)")
    version = _poppler_version()
    entries = sorted(corpus_dir.iterdir(), key=lambda p: p.name)
    pdfs: list[tuple[str, int, str, int]] = []
    for entry in entries:
        if entry.name.startswith(".") or entry.suffix.lower() != ".pdf":
            continue
        try:
            resolved = entry.resolve(strict=True)
        except OSError as exc:
            raise HarnessError("a *.pdf entry in HEME_CORPUS_DIR could not be resolved") from exc
        if resolved.parent != corpus_dir or not resolved.is_file():
            raise HarnessError("a *.pdf entry in HEME_CORPUS_DIR escapes the directory")
        pages = _pdf_page_count(resolved)
        sha = _sha256_file(resolved)
        size = resolved.stat().st_size
        pdfs.append((entry.name, pages, sha, size))
    labels = _assign_labels(pdfs)
    manifest = {
        "version": MANIFEST_VERSION,
        "poppler_version": version,
        "refs_flags": REFS_FLAGS,
        "labels": labels,
    }
    cache_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    _atomic_write_json(cache_dir / MANIFEST_FILE, manifest)
    return manifest


def pdftoppm_available() -> bool:
    return shutil.which("pdftoppm") is not None


def load_manifest(cache_dir: Path) -> dict[str, Any]:
    path = cache_dir / MANIFEST_FILE
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise HarnessError("manifest.json is missing; run init first") from exc
    except json.JSONDecodeError as exc:
        raise HarnessError("manifest.json is not valid JSON") from exc
    if not isinstance(raw, dict) or raw.get("version") != MANIFEST_VERSION:
        raise HarnessError("manifest.json has an unsupported version")
    labels = raw.get("labels")
    if not isinstance(labels, dict) or set(labels) != set(EXPECTED_PAGES):
        raise HarnessError("manifest.json labels are incomplete or invalid")
    for label, entry in labels.items():
        if not isinstance(entry, dict):
            raise HarnessError(f"manifest entry for label {label} is invalid")
        if entry.get("pages") != EXPECTED_PAGES[label]:
            raise HarnessError(f"manifest page count for label {label} does not match plan")
        if not isinstance(entry.get("sha256"), str) or len(entry["sha256"]) != 64:
            raise HarnessError(f"manifest hash for label {label} is invalid")
        if not isinstance(entry.get("file"), str) or not _safe_basename(entry["file"]):
            raise HarnessError(f"manifest file name for label {label} is unsafe")
    return raw


def _verify_manifest_pdf(corpus_dir: Path, entry: Mapping[str, Any], label: str) -> Path:
    pdf = _resolve_corpus_pdf(corpus_dir, entry, label)
    if _sha256_file(pdf) != entry["sha256"]:
        raise HarnessError(f"corpus file for label {label} no longer matches manifest hash; re-run init")
    return pdf


def _parse_dpis(raw: str) -> list[int]:
    if not raw or not raw.strip():
        raise HarnessError("at least one DPI is required")
    out: list[int] = []
    for piece in raw.split(","):
        piece = piece.strip()
        if not piece:
            continue
        try:
            dpi = int(piece)
        except ValueError as exc:
            raise HarnessError("DPI values must be integers") from exc
        if dpi < 36 or dpi > 600:
            raise HarnessError("DPI out of supported range (36..600)")
        if dpi not in out:
            out.append(dpi)
    if not out:
        raise HarnessError("at least one DPI is required")
    return out


def _parse_labels(raw: str, manifest: Mapping[str, Any]) -> list[str]:
    labels = manifest["labels"]
    if not raw or not raw.strip():
        return ["A1", "A2", "B1"]
    out: list[str] = []
    for piece in raw.split(","):
        label = piece.strip().upper()
        if not label:
            continue
        if label not in labels:
            raise HarnessError(f"unknown label: {label}")
        if label not in out:
            out.append(label)
    if not out:
        raise HarnessError("at least one label is required")
    return out


def _parse_pages(raw: str, max_pages: int, label: str) -> list[int]:
    if not raw or not raw.strip():
        return list(range(1, max_pages + 1))
    out: list[int] = []
    for piece in raw.split(","):
        piece = piece.strip()
        if not piece:
            continue
        try:
            page = int(piece)
        except ValueError as exc:
            raise HarnessError("page numbers must be integers") from exc
        if page < 1 or page > max_pages:
            raise HarnessError(f"page {page} out of range for label {label} (1..{max_pages})")
        if page not in out:
            out.append(page)
    if not out:
        raise HarnessError("at least one page is required")
    return out


def _ref_path(cache_dir: Path, label: str, page: int, dpi: int) -> Path:
    return cache_dir / "ref" / label / f"p{page:03d}-{dpi}.ppm"


def _refs_meta(cache_dir: Path, label: str) -> Path:
    return cache_dir / "ref" / label / "meta.json"


def refs_generate(
    corpus_dir: Path,
    cache_dir: Path,
    manifest: Mapping[str, Any],
    dpis: Sequence[int],
    labels: Sequence[str],
    pages_by_label: Mapping[str, Sequence[int]] | None = None,
    force: bool = False,
) -> dict[str, dict[str, int]]:
    version = _poppler_version()
    if manifest.get("poppler_version") != version:
        raise HarnessError("Poppler version changed since init; re-run init to re-key references")
    if not pdftoppm_available():
        raise HarnessError("pdftoppm not found (poppler-utils required)")
    summary: dict[str, dict[str, int]] = {}
    for label in labels:
        if label not in manifest["labels"]:
            raise HarnessError(f"unknown label: {label}")
        entry = manifest["labels"][label]
        pdf = _verify_manifest_pdf(corpus_dir, entry, label)
        max_pages = int(entry["pages"])
        pages = list(pages_by_label.get(label, range(1, max_pages + 1))) if pages_by_label else list(range(1, max_pages + 1))
        for page in pages:
            if page < 1 or page > max_pages:
                raise HarnessError(f"page {page} out of range for label {label} (1..{max_pages})")
        label_dir = cache_dir / "ref" / label
        label_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        meta_path = _refs_meta(cache_dir, label)
        meta = {
            "version": MANIFEST_VERSION,
            "sha256": entry["sha256"],
            "poppler_version": version,
            "flags": REFS_FLAGS,
            "dpis": sorted(int(d) for d in dpis),
        }
        meta_ok = not force
        if meta_ok:
            try:
                meta_ok = json.loads(meta_path.read_text(encoding="utf-8")) == meta
            except (OSError, json.JSONDecodeError):
                meta_ok = False
        if meta_ok:
            for dpi in dpis:
                for page in pages:
                    if not ppm_header_valid(_ref_path(cache_dir, label, page, dpi)):
                        meta_ok = False
                        break
                if not meta_ok:
                    break
        generated = 0
        cached = 0
        if meta_ok:
            cached = len(pages) * len(dpis)
        else:
            for dpi in dpis:
                for page in pages:
                    target = _ref_path(cache_dir, label, page, dpi)
                    tmp_dir = Path(tempfile.mkdtemp(prefix=".tmp-ref-", dir=str(label_dir)))
                    try:
                        prefix = tmp_dir / "out"
                        args = [
                            "pdftoppm",
                            "-r", str(dpi),
                            "-f", str(page),
                            "-l", str(page),
                            *REFS_FLAGS,
                            str(pdf),
                            str(prefix),
                        ]
                        _out, err, rc, timed_out = _run_command(args, REF_TIMEOUT_S)
                        produced = prefix.with_suffix(".ppm")
                        if timed_out or rc != 0 or not produced.is_file() or not ppm_header_valid(produced):
                            _append_log(
                                cache_dir,
                                f"ref-{label}.log",
                                f"label={label} page={page} dpi={dpi} rc={rc} timeout={timed_out}\n{err}\n",
                            )
                            raise HarnessError(
                                f"reference generation failed for label {label} page {page} dpi {dpi}"
                            )
                        os.chmod(produced, 0o600)
                        os.replace(produced, target)
                        generated += 1
                    finally:
                        for child in tmp_dir.iterdir():
                            try:
                                child.unlink()
                            except OSError:
                                pass
                        try:
                            tmp_dir.rmdir()
                        except OSError:
                            pass
            _atomic_write_json(meta_path, meta)
        summary[label] = {"generated": generated, "cached": cached}
        print(
            f"refs: label={label} pages={len(pages)} dpis={len(dpis)} "
            f"generated={generated} cached={cached}"
        )
    return summary


# --------------------------------------------------------------------------- #
# Metrics and triage
# --------------------------------------------------------------------------- #


def tolerance_for(family: str, dpi: int) -> Tolerance:
    tol = TOLERANCES.get((family, dpi))
    if tol is None:
        raise HarnessError(f"no tolerance row for profile {family} at {dpi} dpi")
    return tol


def _ink_mask(rgb: Any) -> Any:
    return np.any(rgb < INK_THRESHOLD, axis=2)


def _bbox_from_mask(mask: Any) -> list[int] | None:
    if not bool(mask.any()):
        return None
    ys, xs = np.nonzero(mask)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def _flat_blocks(absdiff: Any, ref_rgb: Any) -> dict[str, Any]:
    height, width = ref_rgb.shape[0], ref_rgb.shape[1]
    x_start = FLAT_BLOCK
    y_start = FLAT_BLOCK
    nx = (width - FLAT_EDGE_MARGIN - x_start) // FLAT_BLOCK
    ny = (height - FLAT_EDGE_MARGIN - y_start) // FLAT_BLOCK
    if nx <= 0 or ny <= 0:
        return {
            "flat_blocks": 0,
            "flat_passed": 0,
            "flat_pass": 1.0,
            "nonwhite_flat_blocks": 0,
            "nonwhite_flat_passed": 0,
            "nonwhite_flat_pass": 1.0,
        }
    x_end = x_start + nx * FLAT_BLOCK
    y_end = y_start + ny * FLAT_BLOCK
    ref_blocks = ref_rgb[y_start:y_end, x_start:x_end].reshape(ny, FLAT_BLOCK, nx, FLAT_BLOCK, 3)
    mins = ref_blocks.min(axis=(1, 3))
    maxs = ref_blocks.max(axis=(1, 3))
    flat = np.all(mins == maxs, axis=2)
    block_err = absdiff[y_start:y_end, x_start:x_end].reshape(
        ny, FLAT_BLOCK, nx, FLAT_BLOCK, 3
    ).mean(axis=(1, 3))
    block_ok = np.all(block_err <= FLAT_MEAN_MAX, axis=2)
    passed = flat & block_ok
    total = int(np.count_nonzero(flat))
    passed_n = int(np.count_nonzero(passed))
    nonwhite = flat & np.any(mins < 255, axis=2)
    nw_total = int(np.count_nonzero(nonwhite))
    nw_passed = int(np.count_nonzero(nonwhite & passed))
    return {
        "flat_blocks": total,
        "flat_passed": passed_n,
        "flat_pass": (passed_n / total) if total > 0 else 1.0,
        "nonwhite_flat_blocks": nw_total,
        "nonwhite_flat_passed": nw_passed,
        "nonwhite_flat_pass": (nw_passed / nw_total) if nw_total > 0 else 1.0,
    }


def _dilate(mask: Any, radius: int) -> Any:
    cur = mask.copy()
    for _ in range(radius):
        nxt = cur.copy()
        nxt[1:, :] |= cur[:-1, :]
        nxt[:-1, :] |= cur[1:, :]
        nxt[:, 1:] |= cur[:, :-1]
        nxt[:, :-1] |= cur[:, 1:]
        nxt[1:, 1:] |= cur[:-1, :-1]
        nxt[1:, :-1] |= cur[:-1, 1:]
        nxt[:-1, 1:] |= cur[1:, :-1]
        nxt[:-1, :-1] |= cur[1:, 1:]
        cur = nxt
    return cur


def _ink_edge_mask(ink: Any) -> Any:
    edge = np.zeros_like(ink)
    if ink.shape[0] > 1:
        change = ink[1:, :] != ink[:-1, :]
        edge[1:, :] |= change
        edge[:-1, :] |= change
    if ink.shape[1] > 1:
        change = ink[:, 1:] != ink[:, :-1]
        edge[:, 1:] |= change
        edge[:, :-1] |= change
    return edge


def _cluster_stats(mask: Any, delta: Any, edge_dilated: Any) -> list[dict[str, Any]]:
    """8-connected components of `mask` via scanline runs and union-find."""
    height, width = mask.shape
    parent: list[int] = []
    area: list[int] = []
    max_delta: list[int] = []
    sum_delta: list[int] = []
    edge_px: list[int] = []
    min_x: list[int] = []
    max_x: list[int] = []
    min_y: list[int] = []
    max_y: list[int] = []

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a: int, b: int) -> None:
        ra = find(a)
        rb = find(b)
        if ra == rb:
            return
        parent[rb] = ra
        area[ra] += area[rb]
        if max_delta[rb] > max_delta[ra]:
            max_delta[ra] = max_delta[rb]
        sum_delta[ra] += sum_delta[rb]
        edge_px[ra] += edge_px[rb]
        if min_x[rb] < min_x[ra]:
            min_x[ra] = min_x[rb]
        if max_x[rb] > max_x[ra]:
            max_x[ra] = max_x[rb]
        if min_y[rb] < min_y[ra]:
            min_y[ra] = min_y[rb]
        if max_y[rb] > max_y[ra]:
            max_y[ra] = max_y[rb]

    prev: list[tuple[int, int, int]] = []
    for y in range(height):
        row = mask[y]
        if not bool(row.any()):
            prev = []
            continue
        padded = np.concatenate(([False], row, [False]))
        changes = np.flatnonzero(padded[1:] != padded[:-1])
        starts = changes[0::2]
        ends = changes[1::2]
        curr: list[tuple[int, int, int]] = []
        for s_i, e_i in zip(starts.tolist(), ends.tolist()):
            if e_i <= s_i:
                continue
            cid = len(parent)
            parent.append(cid)
            length = e_i - s_i
            area.append(length)
            dvals = delta[y, s_i:e_i]
            max_delta.append(int(dvals.max()))
            sum_delta.append(int(dvals.astype(np.int64).sum()))
            edge_px.append(int(np.count_nonzero(edge_dilated[y, s_i:e_i])))
            min_x.append(s_i)
            max_x.append(e_i - 1)
            min_y.append(y)
            max_y.append(y)
            for ps, pe, pl in prev:
                if s_i <= pe and e_i >= ps:
                    union(cid, find(pl))
            curr.append((s_i, e_i, cid))
        prev = curr

    clusters: list[dict[str, Any]] = []
    for cid in range(len(parent)):
        if find(cid) != cid:
            continue
        if area[cid] == 0:
            continue
        clusters.append(
            {
                "bbox": [min_x[cid], min_y[cid], max_x[cid], max_y[cid]],
                "area": area[cid],
                "max_delta": max_delta[cid],
                "mean_delta": sum_delta[cid] / area[cid],
                "edge_share": edge_px[cid] / area[cid],
                "all_edges": edge_px[cid] == area[cid],
            }
        )
    clusters.sort(key=lambda c: (-c["area"], c["bbox"]))
    return clusters


def _triage(
    absdiff: Any,
    delta: Any,
    ref_ink: Any,
    dpi: int,
    probes_pass: bool,
) -> dict[str, Any]:
    # Tester protocol: 2 px edge dilation at 72 dpi, 3 px at 144 dpi.
    radius = max(2, int(round(3.0 * dpi / 144.0)))
    edge = _ink_edge_mask(ref_ink)
    edge_dilated = _dilate(edge, radius)
    non_edge = ~edge_dilated
    if bool(non_edge.any()):
        ne_abs = absdiff[non_edge]
        ne_delta = delta[non_edge]
        ne_mae = float(ne_abs.mean())
        ne_total = int(ne_delta.size)
        ne_gt32 = float(np.count_nonzero(ne_delta > 32)) / ne_total if ne_total else 0.0
        ne_gt128 = float(np.count_nonzero(ne_delta > 128)) / ne_total if ne_total else 0.0
    else:
        ne_mae = 0.0
        ne_gt32 = 0.0
        ne_gt128 = 0.0
    diff_mask = delta > CLUSTER_DELTA
    clusters = _cluster_stats(diff_mask, delta, edge_dilated)
    all_edges = bool(clusters) and all(c["all_edges"] for c in clusters)
    edge_only_candidate = (
        all_edges
        and ne_mae <= NONEDGE_MAE_MAX
        and ne_gt32 <= NONEDGE_GT32_MAX
        and ne_gt128 <= NONEDGE_GT128_MAX
        and probes_pass
    )
    return {
        "cluster_count": len(clusters),
        "clusters": [
            {
                "bbox": c["bbox"],
                "area": c["area"],
                "max_delta": c["max_delta"],
                "mean_delta": round(c["mean_delta"], 4),
                "edge_share": round(c["edge_share"], 6),
            }
            for c in clusters[:REPORT_MAX_CLUSTERS]
        ],
        "non_edge_mae": ne_mae,
        "non_edge_gt32": ne_gt32,
        "non_edge_gt128": ne_gt128,
        "edge_only_candidate": edge_only_candidate,
    }


def _bbox_within(ref_bbox: list[int] | None, out_bbox: list[int] | None, tol_px: int) -> bool:
    if ref_bbox is None and out_bbox is None:
        return True
    if ref_bbox is None or out_bbox is None:
        return False
    return all(abs(a - b) <= tol_px for a, b in zip(ref_bbox, out_bbox))


def _metrics_from_arrays(
    ref_rgb: Any, out_rgb: Any, dpi: int, family: str
) -> dict[str, Any]:
    tol = tolerance_for(family, dpi)
    ref_i = ref_rgb.astype(np.int16)
    out_i = out_rgb.astype(np.int16)
    absdiff = np.abs(ref_i - out_i)
    mae = float(absdiff.mean())
    delta = absdiff.max(axis=2)
    total = int(delta.size)
    gt32 = float(np.count_nonzero(delta > 32)) / total if total else 0.0
    gt128 = float(np.count_nonzero(delta > 128)) / total if total else 0.0
    if total:
        rank = max(1, int(math.ceil(0.99 * total)))
        p99 = float(np.partition(delta.ravel(), rank - 1)[rank - 1])
    else:
        p99 = 0.0
    flat = _flat_blocks(absdiff, ref_rgb)
    ref_ink = _ink_mask(ref_rgb)
    out_ink = _ink_mask(out_rgb)
    ref_bbox = _bbox_from_mask(ref_ink)
    out_bbox = _bbox_from_mask(out_ink)
    ref_frac = float(ref_ink.mean()) if total else 0.0
    out_frac = float(out_ink.mean()) if total else 0.0
    tol_px = max(1, int(round(4.0 * dpi / 72.0)))
    bbox_ok = _bbox_within(ref_bbox, out_bbox, tol_px)
    frac_ok = abs(out_frac - ref_frac) <= INK_FRACTION_TOL
    blank = ref_frac > BLANK_REF_INK_MIN and out_frac < BLANK_OUT_INK_MAX

    checks = {
        "dimensions": True,
        "mae": mae <= tol.mae,
        "p99": p99 <= tol.p99,
        "gt32": gt32 <= tol.gt32,
        "gt128": gt128 <= tol.gt128,
        "flat_pass": flat["flat_pass"] >= tol.flat_pass,
        "nonwhite_flat_pass": (
            flat["nonwhite_flat_blocks"] == 0
            or flat["nonwhite_flat_pass"] >= NONWHITE_FLAT_PASS_MIN
        ),
        "ink_bbox": bbox_ok,
        "ink_fraction": frac_ok,
        "not_blank": not blank,
    }
    structural: list[str] = []
    if not checks["flat_pass"] or not checks["nonwhite_flat_pass"]:
        structural.append("flat_blocks")
    if not checks["ink_bbox"]:
        structural.append("ink_bbox")
    if not checks["ink_fraction"]:
        structural.append("ink_fraction")
    if not checks["not_blank"]:
        structural.append("blank_page")
    tolerance_failures = [k for k in ("mae", "p99", "gt32", "gt128") if not checks[k]]
    failures = structural + tolerance_failures
    passed = not failures

    metrics = {
        "mae": mae,
        "p99": p99,
        "gt32": gt32,
        "gt128": gt128,
        "flat_blocks": flat["flat_blocks"],
        "flat_passed": flat["flat_passed"],
        "flat_pass": flat["flat_pass"],
        "nonwhite_flat_blocks": flat["nonwhite_flat_blocks"],
        "nonwhite_flat_passed": flat["nonwhite_flat_passed"],
        "nonwhite_flat_pass": flat["nonwhite_flat_pass"],
        "ink_bbox_ref": ref_bbox,
        "ink_bbox_heme": out_bbox,
        "ink_fraction_ref": ref_frac,
        "ink_fraction_heme": out_frac,
    }

    verdict = "pass"
    triage: dict[str, Any] | None = None
    if not passed:
        probes_pass = not structural
        triage = _triage(absdiff, delta, ref_ink, dpi, probes_pass)
        if structural:
            verdict = "bug"
        elif triage["edge_only_candidate"]:
            verdict = "known_diff_candidate"
        else:
            verdict = "bug"

    return {
        "metrics": metrics,
        "checks": checks,
        "failures": failures,
        "pass": passed,
        "verdict": verdict,
        "triage": triage,
    }


def analyze_pair(ref: PpmImage, out: PpmImage, dpi: int, family: str) -> dict[str, Any]:
    """Full metrics + threshold evaluation + triage for one reference/render pair."""
    _require_numpy()
    if ref.width != out.width or ref.height != out.height:
        return {
            "metrics": None,
            "checks": {"dimensions": False},
            "failures": ["dimensions"],
            "pass": False,
            "verdict": "bug",
            "triage": None,
        }
    return _metrics_from_arrays(ref.rgb, out.rgb, dpi, family)


def _render_failure_result(
    label: str, page: int, dpi: int, status: str, exit_code: int | None, elapsed_ms: float
) -> dict[str, Any]:
    return {
        "label": label,
        "page": page,
        "dpi": dpi,
        "metrics": None,
        "checks": {},
        "failures": [status],
        "pass": False,
        "verdict": "bug",
        "triage": None,
        "render": {"status": status, "exit_code": exit_code, "elapsed_ms": elapsed_ms},
    }


# --------------------------------------------------------------------------- #
# Compare (heme render)
# --------------------------------------------------------------------------- #


def _heme_bin_path(raw: str) -> Path:
    path = Path(raw).expanduser()
    if not path.is_file() or not os.access(path, os.X_OK):
        raise HarnessError("--heme-bin is not an executable file")
    return path.resolve()


def compare_run(
    corpus_dir: Path,
    cache_dir: Path,
    manifest: Mapping[str, Any],
    heme_bin: Path,
    dpis: Sequence[int],
    labels: Sequence[str],
    pages_by_label: Mapping[str, Sequence[int]] | None,
    timeout_s: float,
    run_id: str,
) -> dict[str, Any]:
    _require_numpy()
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", run_id):
        raise HarnessError("run id must match [A-Za-z0-9._-]{1,64}")
    if timeout_s <= 0 or not math.isfinite(timeout_s):
        raise HarnessError("render timeout must be a positive finite number")
    results: list[dict[str, Any]] = []
    timings: list[dict[str, Any]] = []
    for label in labels:
        if label not in manifest["labels"]:
            raise HarnessError(f"unknown label: {label}")
        entry = manifest["labels"][label]
        family = LABEL_PROFILE[label]
        for dpi in dpis:
            tolerance_for(family, dpi)
        pdf = _verify_manifest_pdf(corpus_dir, entry, label)
        max_pages = int(entry["pages"])
        pages = (
            list(pages_by_label.get(label, range(1, max_pages + 1)))
            if pages_by_label
            else list(range(1, max_pages + 1))
        )
        for page in pages:
            if page < 1 or page > max_pages:
                raise HarnessError(f"page {page} out of range for label {label} (1..{max_pages})")
        sha12 = entry["sha256"][:12]
        for dpi in dpis:
            for page in pages:
                ref_file = _ref_path(cache_dir, label, page, dpi)
                if not ref_file.is_file():
                    raise HarnessError(
                        f"reference missing for label {label} page {page} dpi {dpi}; run refs first"
                    )
                out_dir = cache_dir / "heme" / sha12 / label
                out_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
                out_file = out_dir / f"p{page:03d}-{dpi}.ppm"
                try:
                    if out_file.exists():
                        out_file.unlink()
                except OSError as exc:
                    raise HarnessError(f"cannot clear old render for label {label} page {page}") from exc
                args = [
                    str(heme_bin),
                    "render",
                    str(pdf),
                    "--page",
                    str(page),
                    "--dpi",
                    str(dpi),
                    "-o",
                    str(out_file),
                ]
                start = time.monotonic()
                stdout, stderr, code, timed_out = _run_command(args, timeout_s, capture_stdout=False)
                elapsed_ms = (time.monotonic() - start) * 1000.0
                del stdout
                status = "timeout" if timed_out else ("ok" if code == 0 else "crash")
                if status != "ok" or not out_file.is_file():
                    if status == "ok":
                        status = "missing_output"
                    _append_log(
                        cache_dir,
                        f"compare-{run_id}-{label}-p{page:03d}-{dpi}.log",
                        f"label={label} page={page} dpi={dpi} rc={code} timeout={timed_out}\n{stderr}\n",
                    )
                    try:
                        if out_file.exists():
                            out_file.unlink()
                    except OSError:
                        pass
                    result = _render_failure_result(label, page, dpi, status, code, elapsed_ms)
                    results.append(result)
                    timings.append(
                        {"label": label, "page": page, "dpi": dpi, "status": status,
                         "exit_code": code, "elapsed_ms": elapsed_ms}
                    )
                    print(
                        f"compare: label={label} page={page} dpi={dpi} status={status} "
                        f"pass=false verdict=bug elapsed_ms={elapsed_ms:.1f}"
                    )
                    continue
                try:
                    ref = read_ppm(ref_file)
                except PpmError as exc:
                    raise HarnessError(
                        f"reference PPM is invalid for label {label} page {page} dpi {dpi}; re-run refs"
                    ) from exc
                try:
                    out = read_ppm(out_file)
                except PpmError:
                    result = _render_failure_result(label, page, dpi, "invalid_output", code, elapsed_ms)
                    results.append(result)
                    timings.append(
                        {"label": label, "page": page, "dpi": dpi, "status": "invalid_output",
                         "exit_code": code, "elapsed_ms": elapsed_ms}
                    )
                    print(
                        f"compare: label={label} page={page} dpi={dpi} status=invalid_output "
                        f"pass=false verdict=bug elapsed_ms={elapsed_ms:.1f}"
                    )
                    continue
                analysis = analyze_pair(ref, out, dpi, family)
                result = {
                    "label": label,
                    "page": page,
                    "dpi": dpi,
                    "metrics": analysis["metrics"],
                    "checks": analysis["checks"],
                    "failures": analysis["failures"],
                    "pass": analysis["pass"],
                    "verdict": analysis["verdict"],
                    "triage": analysis["triage"],
                    "render": {"status": "ok", "exit_code": code, "elapsed_ms": elapsed_ms},
                }
                results.append(result)
                timings.append(
                    {"label": label, "page": page, "dpi": dpi, "status": "ok",
                     "exit_code": code, "elapsed_ms": elapsed_ms}
                )
                if analysis["metrics"]:
                    m = analysis["metrics"]
                    print(
                        f"compare: label={label} page={page} dpi={dpi} status=ok "
                        f"pass={str(analysis['pass']).lower()} verdict={analysis['verdict']} "
                        f"mae={m['mae']:.4f} p99={m['p99']:.2f} gt32={m['gt32']:.6f} "
                        f"gt128={m['gt128']:.6f} flat_pass={m['flat_pass']:.4f} elapsed_ms={elapsed_ms:.1f}"
                    )
                else:
                    print(
                        f"compare: label={label} page={page} dpi={dpi} status=dimension_mismatch "
                        f"pass=false verdict=bug elapsed_ms={elapsed_ms:.1f}"
                    )

    metrics_doc = {
        "version": 1,
        "run_id": run_id,
        "tolerances": {
            f"{family}-{dpi}": tolerance_for(family, dpi).as_dict()
            for family, dpi in sorted(TOLERANCES)
        },
        "pages": results,
    }
    timings_doc = {"version": 1, "run_id": run_id, "pages": timings}
    _atomic_write_json(cache_dir / "metrics" / f"{run_id}.json", metrics_doc)
    _atomic_write_json(cache_dir / "timings" / f"{run_id}.json", timings_doc)
    passed = sum(1 for r in results if r["pass"])
    failed = len(results) - passed
    timeouts = sum(1 for r in results if r["render"]["status"] == "timeout")
    errors = sum(1 for r in results if r["render"]["status"] not in ("ok",))
    print(
        f"compare: run={run_id} pages={len(results)} passed={passed} failed={failed} "
        f"timeouts={timeouts} errors={errors}"
    )
    return metrics_doc


# --------------------------------------------------------------------------- #
# Report guard and rendering
# --------------------------------------------------------------------------- #


_HEX_HASH_RE = re.compile(r"[0-9a-fA-F]{32,}")


def report_forbidden_patterns(manifest: Mapping[str, Any] | None) -> list[tuple[str, str]]:
    patterns: list[tuple[str, str]] = [
        ("/", "path separator"),
        ("\\", "path separator"),
        (".pdf", "pdf suffix"),
    ]
    if manifest:
        for entry in manifest.get("labels", {}).values():
            if not isinstance(entry, Mapping):
                continue
            name = entry.get("file")
            if isinstance(name, str) and name:
                patterns.append((name.casefold(), "manifest name"))
                stem = Path(name).stem
                if len(stem) >= 4 and stem.casefold() != name.casefold():
                    patterns.append((stem.casefold(), "manifest name"))
            sha = entry.get("sha256")
            if isinstance(sha, str) and sha:
                patterns.append((sha.casefold(), "manifest hash"))
    return patterns


def guard_report_payload(
    value: Any,
    patterns: Sequence[tuple[str, str]],
    path: str = "report",
) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            guard_report_payload(str(key), patterns, f"{path}.<key>")
            guard_report_payload(item, patterns, f"{path}.{key}")
        return
    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            guard_report_payload(item, patterns, f"{path}[{index}]")
        return
    if isinstance(value, str):
        folded = value.casefold()
        for needle, reason in patterns:
            if needle and needle in folded:
                raise ReportGuardError(path, reason)
        if _HEX_HASH_RE.search(value):
            raise ReportGuardError(path, "hash-like value")
        return
    if value is None or isinstance(value, (bool, int, float)):
        return
    raise ReportGuardError(path, "unsupported value type")


def _fmt_float(value: Any, digits: int) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.{digits}f}"


def _fmt_bbox(value: Any) -> str:
    if not isinstance(value, list) or len(value) != 4:
        return "none"
    return ",".join(str(int(v)) for v in value)


def _finite_number_or_none(value: Any, field: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise HarnessError(f"metrics field {field} is not numeric")
    number = float(value)
    if not math.isfinite(number):
        raise HarnessError(f"metrics field {field} is not finite")
    return number


def _bbox_or_none(value: Any, field: str) -> list[int] | None:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 4:
        raise HarnessError(f"metrics field {field} is not a 4-element bbox")
    out: list[int] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int):
            raise HarnessError(f"metrics field {field} has a non-integer edge")
        out.append(item)
    return out


def build_report_payload(metrics_doc: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(metrics_doc, Mapping):
        raise HarnessError("metrics document must be a JSON object")
    pages_raw = metrics_doc.get("pages")
    if not isinstance(pages_raw, list):
        raise HarnessError("metrics document has no pages list")
    run_id = metrics_doc.get("run_id")
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", run_id):
        raise HarnessError("metrics document has an invalid run id")
    rows: list[dict[str, Any]] = []
    allowed_verdicts = {"pass", "known_diff_candidate", "bug"}
    for index, page in enumerate(pages_raw):
        if not isinstance(page, Mapping):
            raise HarnessError(f"metrics page entry {index} is not an object")
        label = page.get("label")
        if label not in EXPECTED_PAGES:
            raise HarnessError(f"metrics page entry {index} has an unknown label")
        try:
            page_no = int(page["page"])
            dpi = int(page["dpi"])
        except (KeyError, TypeError, ValueError) as exc:
            raise HarnessError(f"metrics page entry {index} has invalid page or dpi") from exc
        verdict = page.get("verdict")
        if verdict not in allowed_verdicts:
            raise HarnessError(f"metrics page entry {index} has an invalid verdict")
        metrics = page.get("metrics")
        if metrics is not None and not isinstance(metrics, Mapping):
            raise HarnessError(f"metrics page entry {index} has invalid metrics")
        render = page.get("render") if isinstance(page.get("render"), Mapping) else {}
        elapsed = _finite_number_or_none(render.get("elapsed_ms", 0.0), "render.elapsed_ms")
        status = render.get("status", "unknown")
        if not isinstance(status, str) or not re.fullmatch(r"[a-z_]{1,32}", status):
            raise HarnessError(f"metrics page entry {index} has an invalid render status")
        rows.append(
            {
                "label": label,
                "page": page_no,
                "dpi": dpi,
                "pass": bool(page.get("pass", False)),
                "verdict": verdict,
                "elapsed_ms": 0.0 if elapsed is None else elapsed,
                "status": status,
                "mae": None if metrics is None else _finite_number_or_none(metrics.get("mae"), "mae"),
                "p99": None if metrics is None else _finite_number_or_none(metrics.get("p99"), "p99"),
                "gt32": None if metrics is None else _finite_number_or_none(metrics.get("gt32"), "gt32"),
                "gt128": None if metrics is None else _finite_number_or_none(metrics.get("gt128"), "gt128"),
                "flat_pass": None if metrics is None else _finite_number_or_none(metrics.get("flat_pass"), "flat_pass"),
                "ink_bbox_ref": None if metrics is None else _bbox_or_none(metrics.get("ink_bbox_ref"), "ink_bbox_ref"),
                "ink_bbox_heme": None if metrics is None else _bbox_or_none(metrics.get("ink_bbox_heme"), "ink_bbox_heme"),
                "ink_fraction_ref": None if metrics is None else _finite_number_or_none(metrics.get("ink_fraction_ref"), "ink_fraction_ref"),
                "ink_fraction_heme": None if metrics is None else _finite_number_or_none(metrics.get("ink_fraction_heme"), "ink_fraction_heme"),
            }
        )
    passed = sum(1 for row in rows if row["pass"])
    return {
        "run_id": run_id,
        "total": len(rows),
        "passed": passed,
        "failed": len(rows) - passed,
        "rows": rows,
    }


def render_report_markdown(payload: Mapping[str, Any]) -> str:
    lines = [
        "# Heme corpus metrics",
        "",
        f"Run: {payload['run_id']}",
        f"Pages: {payload['total']}  Passed: {payload['passed']}  Failed: {payload['failed']}",
        "",
        "| Label | Page | DPI | MAE | P99 | d>32 % | d>128 % | Flat pass % | Ink bbox ref | Ink bbox heme | Ink frac % ref | Ink frac % heme | ms | Verdict | Status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---|---|",
    ]
    for row in payload["rows"]:
        gt32 = "n/a" if row["gt32"] is None else f"{100.0 * float(row['gt32']):.3f}"
        gt128 = "n/a" if row["gt128"] is None else f"{100.0 * float(row['gt128']):.3f}"
        flat = "n/a" if row["flat_pass"] is None else f"{100.0 * float(row['flat_pass']):.2f}"
        frac_ref = "n/a" if row["ink_fraction_ref"] is None else f"{100.0 * float(row['ink_fraction_ref']):.3f}"
        frac_heme = "n/a" if row["ink_fraction_heme"] is None else f"{100.0 * float(row['ink_fraction_heme']):.3f}"
        lines.append(
            "| {label} | {page} | {dpi} | {mae} | {p99} | {gt32} | {gt128} | {flat} | {bref} | {bheme} | {fref} | {fheme} | {ms} | {verdict} | {status} |".format(
                label=row["label"],
                page=row["page"],
                dpi=row["dpi"],
                mae=_fmt_float(row["mae"], 4),
                p99=_fmt_float(row["p99"], 2),
                gt32=gt32,
                gt128=gt128,
                flat=flat,
                bref=_fmt_bbox(row["ink_bbox_ref"]),
                bheme=_fmt_bbox(row["ink_bbox_heme"]),
                fref=frac_ref,
                fheme=frac_heme,
                ms=_fmt_float(row["elapsed_ms"], 1),
                verdict=row["verdict"],
                status=row["status"],
            )
        )
    return "\n".join(lines) + "\n"


def _select_metrics_path(args: argparse.Namespace, cache_dir: Path) -> Path:
    raw = getattr(args, "metrics", "")
    if raw:
        path = Path(raw).expanduser()
        if not path.is_file():
            raise HarnessError("--metrics file does not exist")
        return path
    run_id = getattr(args, "run_id", "")
    if run_id:
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", run_id):
            raise HarnessError("invalid run id")
        path = cache_dir / "metrics" / f"{run_id}.json"
        if not path.is_file():
            raise HarnessError(f"no metrics file for run id {run_id}")
        return path
    metrics_dir = cache_dir / "metrics"
    if not metrics_dir.is_dir():
        raise HarnessError("no metrics directory; run compare first")
    candidates = sorted(metrics_dir.glob("*.json"))
    if len(candidates) == 1:
        return candidates[0]
    raise HarnessError("pass --metrics or --run-id (or run compare to create one metrics file)")


def generate_report(
    metrics_doc: Mapping[str, Any],
    manifest: Mapping[str, Any] | None,
) -> str:
    patterns = report_forbidden_patterns(manifest)
    guard_report_payload(metrics_doc, patterns, "metrics")
    payload = build_report_payload(metrics_doc)
    guard_report_payload(payload, patterns, "report")
    return render_report_markdown(payload)


# --------------------------------------------------------------------------- #
# Self-test (synthetic data only; never touches private corpus)
# --------------------------------------------------------------------------- #


def _make_synthetic_pdf(pages: int) -> bytes:
    if pages < 1:
        raise ValueError("pages must be positive")
    objs: list[tuple[int, bytes]] = []
    kids = " ".join(f"{3 + i} 0 R" for i in range(pages))
    objs.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
    objs.append((2, f"<< /Type /Pages /Count {pages} /Kids [{kids}] >>".encode("ascii")))
    for i in range(pages):
        objs.append((3 + i, b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 72 72] >>"))
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: dict[int, int] = {}
    for num, body in objs:
        offsets[num] = len(out)
        out += f"{num} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
    xref = len(out)
    maxnum = max(offsets)
    out += f"xref\n0 {maxnum + 1}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for i in range(1, maxnum + 1):
        out += f"{offsets[i]:010d} 00000 n \n".encode("ascii")
    out += f"trailer\n<< /Size {maxnum + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    return bytes(out)


def _write_ppm_file(path: Path, width: int, height: int, fill: int | bytes) -> None:
    if isinstance(fill, int):
        rgb = bytes([fill]) * (width * height * 3)
    else:
        rgb = fill
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_ppm_bytes(width, height, rgb))


def _solid_ppm(width: int, height: int, rgb: tuple[int, int, int]) -> PpmImage:
    _require_numpy()
    arr = np.empty((height, width, 3), dtype=np.uint8)
    arr[:, :, 0] = rgb[0]
    arr[:, :, 1] = rgb[1]
    arr[:, :, 2] = rgb[2]
    return PpmImage(width=width, height=height, rgb=arr)


def _test_ppm_parser() -> None:
    with tempfile.TemporaryDirectory(prefix="heme-corpus-selftest-") as td:
        root = Path(td)
        data = bytes(range(48))
        path = root / "commented.ppm"
        path.write_bytes(b"P6\n# a comment\n4 4\n255\n" + data)
        img = read_ppm(path)
        assert (img.width, img.height) == (4, 4)
        assert bytes(img.rgb.tobytes()) == data
        assert ppm_header_valid(path)
        bad_cases = {
            "ascii": b"P3\n1 1\n255\n0 0 0\n",
            "maxval": b"P6\n1 1\n100\n\x00",
            "truncated": b"P6\n2 2\n255\n\x00\x00\x00",
            "trailing": b"P6\n1 1\n255\n\x00\x00\x00\x00",
            "zero": b"P6\n0 1\n255\n",
            "no_term": b"P6\n1 1\n255",
        }
        for name, payload in bad_cases.items():
            p = root / f"{name}.ppm"
            p.write_bytes(payload)
            try:
                read_ppm(p)
            except PpmError:
                pass
            else:
                raise AssertionError(f"PPM parser accepted invalid case {name}")


def _test_metric_math() -> None:
    ref = _solid_ppm(64, 64, (100, 100, 100))
    same = _solid_ppm(64, 64, (100, 100, 100))
    result = analyze_pair(ref, same, 72, "A")
    assert result["pass"] is True and result["verdict"] == "pass"
    m = result["metrics"]
    assert m["mae"] == 0.0 and m["p99"] == 0.0 and m["gt32"] == 0.0 and m["gt128"] == 0.0

    lifted = _solid_ppm(64, 64, (104, 104, 104))
    result = analyze_pair(ref, lifted, 72, "A")
    m = result["metrics"]
    assert abs(m["mae"] - 4.0) < 1e-9
    assert abs(m["p99"] - 4.0) < 1e-9
    assert m["gt32"] == 0.0 and m["gt128"] == 0.0
    assert result["pass"] is False
    assert "mae" in result["failures"]
    assert result["verdict"] == "bug"


def _test_flat_blocks() -> None:
    ref = _solid_ppm(64, 64, (255, 255, 255))
    out_arr = np.full((64, 64, 3), 255, dtype=np.uint8)
    out_arr[16:20, 16:20, :] = 0
    out = PpmImage(width=64, height=64, rgb=out_arr)
    result = analyze_pair(ref, out, 72, "A")
    m = result["metrics"]
    assert m["flat_blocks"] == 4 and m["flat_passed"] == 3
    assert abs(m["flat_pass"] - 0.75) < 1e-9
    assert "flat_blocks" in result["failures"]
    assert result["verdict"] == "bug"
    assert result["triage"] is not None and result["triage"]["cluster_count"] == 1


def _test_triage_cluster_math() -> None:
    # Checkerboard reference has no flat blocks and no ink boundary (all pixels are ink).
    _require_numpy()
    ref_arr = np.empty((64, 64, 3), dtype=np.uint8)
    for y in range(64):
        for x in range(64):
            ref_arr[y, x, :] = 100 if (x + y) % 2 == 0 else 150
    out_arr = ref_arr.copy()
    out_arr[20:36, 20:36, :] = np.minimum(out_arr[20:36, 20:36, :].astype(np.int16) + 100, 255).astype(np.uint8)
    result = analyze_pair(
        PpmImage(width=64, height=64, rgb=ref_arr),
        PpmImage(width=64, height=64, rgb=out_arr),
        72,
        "A",
    )
    assert result["metrics"]["flat_blocks"] == 0
    assert result["metrics"]["gt32"] > 0.02 and result["metrics"]["p99"] > 64.0
    assert result["pass"] is False
    triage = result["triage"]
    assert triage is not None
    assert triage["cluster_count"] == 1
    cluster = triage["clusters"][0]
    assert cluster["bbox"] == [20, 20, 35, 35]
    assert cluster["area"] == 256
    assert cluster["max_delta"] == 100
    assert abs(cluster["mean_delta"] - 100.0) < 1e-9
    assert cluster["edge_share"] == 0.0
    assert triage["edge_only_candidate"] is False
    assert result["verdict"] == "bug"


def _test_edge_only_shift() -> None:
    _require_numpy()
    ref_arr = np.full((64, 64, 3), 255, dtype=np.uint8)
    ref_arr[20:44, 20:44, :] = 0
    out_arr = np.full((64, 64, 3), 255, dtype=np.uint8)
    out_arr[20:44, 21:45, :] = 0
    result = analyze_pair(
        PpmImage(width=64, height=64, rgb=ref_arr),
        PpmImage(width=64, height=64, rgb=out_arr),
        72,
        "A",
    )
    assert result["pass"] is False
    triage = result["triage"]
    assert triage is not None
    assert triage["cluster_count"] == 2
    assert all(c["edge_share"] == 1.0 for c in triage["clusters"])
    assert triage["non_edge_gt32"] == 0.0
    assert triage["edge_only_candidate"] is True
    assert result["verdict"] == "known_diff_candidate"
    assert result["checks"]["ink_bbox"] is True
    assert result["checks"]["ink_fraction"] is True
    assert result["checks"]["flat_pass"] is True


def _test_structural_failures() -> None:
    _require_numpy()
    # Blank Heme page against an inked reference is a bug.
    ref_arr = np.full((64, 64, 3), 255, dtype=np.uint8)
    ref_arr[16:48, 16:48, :] = 0
    out_arr = np.full((64, 64, 3), 255, dtype=np.uint8)
    result = analyze_pair(
        PpmImage(width=64, height=64, rgb=ref_arr),
        PpmImage(width=64, height=64, rgb=out_arr),
        72,
        "A",
    )
    assert "blank_page" in result["failures"]
    assert result["verdict"] == "bug"

    # Dimension mismatch.
    ref = _solid_ppm(64, 64, (255, 255, 255))
    out = _solid_ppm(32, 64, (255, 255, 255))
    result = analyze_pair(ref, out, 72, "A")
    assert result["metrics"] is None
    assert result["failures"] == ["dimensions"]
    assert result["verdict"] == "bug"


def _test_report_guard() -> None:
    manifest = {
        "labels": {
            "A1": {"file": "owner-secret.pdf", "sha256": "ab" * 32, "pages": 21},
        }
    }
    patterns = report_forbidden_patterns(manifest)
    guard_report_payload({"label": "A1", "mae": 1.25, "ok": True}, patterns)
    short_manifest = {"labels": {"A1": {"file": "a.pdf", "sha256": "ef" * 32, "pages": 21}}}
    guard_report_payload({"label": "A1", "verdict": "pass"}, report_forbidden_patterns(short_manifest))
    for bad in ["/tmp/x", "owner-secret.pdf", "owner-secret", "ab" * 32, "x " + "cd" * 32]:
        try:
            guard_report_payload({"nested": {"value": bad}}, patterns)
        except ReportGuardError as exc:
            assert bad not in str(exc)
        else:
            raise AssertionError("report guard accepted a forbidden field")


def _test_label_assignment() -> None:
    ok = _assign_labels(
        [
            ("one.pdf", 21, "a" * 64, 1),
            ("two.pdf", 24, "b" * 64, 2),
            ("three.pdf", 4, "c" * 64, 3),
        ]
    )
    assert ok["A1"]["pages"] == 21 and ok["A2"]["pages"] == 24 and ok["B1"]["pages"] == 4
    for files in (
        [("a.pdf", 21, "a" * 64, 1), ("b.pdf", 21, "b" * 64, 2), ("c.pdf", 4, "c" * 64, 3)],
        [("a.pdf", 21, "a" * 64, 1), ("b.pdf", 24, "b" * 64, 2)],
        [("a.pdf", 21, "a" * 64, 1), ("b.pdf", 24, "b" * 64, 2), ("c.pdf", 5, "c" * 64, 3)],
    ):
        try:
            _assign_labels(files)
        except HarnessError:
            pass
        else:
            raise AssertionError("label assignment accepted mismatched page counts")
    for bad_name in ["../x.pdf", "/abs/x.pdf", "a/b.pdf", "..", ".", "x\\y.pdf"]:
        assert not _safe_basename(bad_name)


def _test_ci_guard() -> None:
    _ci_guard({}, False)
    _ci_guard({"CI": "false"}, False)
    try:
        _ci_guard({"CI": "true"}, False)
    except HarnessError:
        pass
    else:
        raise AssertionError("CI guard did not refuse CI=true")
    _ci_guard({"CI": "true"}, True)


def _test_synthetic_corpus_end_to_end() -> None:
    _require_numpy()
    with tempfile.TemporaryDirectory(prefix="heme-corpus-selftest-") as td:
        root = Path(td)
        corpus_dir = root / "corpus"
        cache_dir = root / "cache"
        corpus_dir.mkdir()
        for name, pages in (("alpha.pdf", 21), ("beta.pdf", 24), ("gamma.pdf", 4)):
            (corpus_dir / name).write_bytes(_make_synthetic_pdf(pages))

        manifest = init_corpus(corpus_dir.resolve(), cache_dir)
        assert manifest["labels"]["A1"]["pages"] == 21
        assert manifest["labels"]["A2"]["pages"] == 24
        assert manifest["labels"]["B1"]["pages"] == 4
        assert (cache_dir / MANIFEST_FILE).is_file()
        loaded = load_manifest(cache_dir)
        assert loaded["labels"]["B1"]["pages"] == 4
        assert loaded["labels"]["B1"]["file"] == "gamma.pdf"

        # Wrong page counts abort before writing a manifest.
        bad_corpus = root / "bad-corpus"
        bad_cache = root / "bad-cache"
        bad_corpus.mkdir()
        for name, pages in (("a.pdf", 1), ("b.pdf", 2), ("c.pdf", 3)):
            (bad_corpus / name).write_bytes(_make_synthetic_pdf(pages))
        try:
            init_corpus(bad_corpus.resolve(), bad_cache)
        except HarnessError:
            pass
        else:
            raise AssertionError("init accepted mismatched profile page counts")
        assert not (bad_cache / MANIFEST_FILE).exists()

        # References via the real Poppler tool on synthetic pages (label/numbers only).
        refs_generate(
            corpus_dir.resolve(),
            cache_dir,
            manifest,
            dpis=[72],
            labels=["B1"],
            pages_by_label={"B1": [1]},
        )
        ref_file = cache_dir / "ref" / "B1" / "p001-72.ppm"
        assert ref_file.is_file() and ppm_header_valid(ref_file)
        ref_img = read_ppm(ref_file)
        assert (ref_img.width, ref_img.height) == (72, 72)
        assert bool((ref_img.rgb == 255).all())

        # Stub renderer writes a white page of the requested DPI size and proves the
        # compare/report path end to end without any private data.
        stub = root / "stub-heme"
        stub.write_text(
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "a = sys.argv[1:]\n"
            "if len(a) < 7 or a[0] != 'render':\n"
            "    sys.exit(2)\n"
            "page = None\n"
            "dpi = None\n"
            "out = None\n"
            "i = 1\n"
            "while i < len(a):\n"
            "    if a[i] == '--page': page = int(a[i+1]); i += 2\n"
            "    elif a[i] == '--dpi': dpi = int(a[i+1]); i += 2\n"
            "    elif a[i] == '-o': out = a[i+1]; i += 2\n"
            "    else: i += 1\n"
            "if not page or not dpi or not out:\n"
            "    sys.exit(3)\n"
            "data = b'P6\\n%d %d\\n255\\n' % (dpi, dpi) + bytes([255]) * (dpi * dpi * 3)\n"
            "open(out, 'wb').write(data)\n",
            encoding="utf-8",
        )
        os.chmod(stub, 0o755)
        metrics_doc = compare_run(
            corpus_dir.resolve(),
            cache_dir,
            manifest,
            stub,
            dpis=[72],
            labels=["B1"],
            pages_by_label={"B1": [1]},
            timeout_s=5.0,
            run_id="selftest",
        )
        assert len(metrics_doc["pages"]) == 1
        row = metrics_doc["pages"][0]
        assert row["pass"] is True and row["verdict"] == "pass"
        assert row["metrics"]["mae"] == 0.0
        assert (cache_dir / "metrics" / "selftest.json").is_file()
        assert (cache_dir / "timings" / "selftest.json").is_file()

        report_text = generate_report(metrics_doc, manifest)
        assert "| A1 |" not in report_text and "| B1 |" in report_text
        for secret in ("alpha.pdf", "beta.pdf", "gamma.pdf", "gamma"):
            assert secret not in report_text

        # The report guard refuses a manifest name injected through a metrics field.
        poisoned = json.loads(json.dumps(metrics_doc))
        poisoned["pages"][0]["label"] = "gamma.pdf"
        try:
            generate_report(poisoned, manifest)
        except ReportGuardError:
            pass
        else:
            raise AssertionError("report generator accepted a leaked file name")


def cmd_selftest() -> int:
    tests = [
        ("ppm parser", _test_ppm_parser),
        ("metric math", _test_metric_math),
        ("flat blocks", _test_flat_blocks),
        ("triage cluster math", _test_triage_cluster_math),
        ("edge-only shift", _test_edge_only_shift),
        ("structural failures", _test_structural_failures),
        ("report guard", _test_report_guard),
        ("label assignment", _test_label_assignment),
        ("ci guard", _test_ci_guard),
        ("synthetic corpus end-to-end", _test_synthetic_corpus_end_to_end),
    ]
    passed = 0
    for name, fn in tests:
        try:
            fn()
            passed += 1
            print(f"selftest: PASS {name}")
        except Exception as exc:  # noqa: BLE001 - report every failed check, then exit 1
            print(f"selftest: FAIL {name}: {exc}", file=sys.stderr)
    print(f"selftest: {passed}/{len(tests)} passed")
    return 0 if passed == len(tests) else 1


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tools/corpus/run.py",
        description="Heme private-corpus harness (Phase 0). Reads HEME_CORPUS_DIR; never run in CI.",
        epilog="Global override: pass --allow-ci anywhere on the command line for an explicit local CI bypass.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="scan HEME_CORPUS_DIR/*.pdf and write .corpus-cache/manifest.json")

    refs = sub.add_parser("refs", help="generate Poppler P6 PPM references into .corpus-cache/ref/")
    refs.add_argument("--dpi", default="72,144", help="comma-separated DPIs (default: 72,144)")
    refs.add_argument("--labels", default="", help="comma-separated labels (default: all)")
    refs.add_argument("--pages", default="", help="comma-separated 1-based pages (default: all)")
    refs.add_argument("--force", action="store_true", help="regenerate even when the cache matches")

    compare = sub.add_parser("compare", help="render pages with heme render, compute metrics and triage")
    compare.add_argument("--heme-bin", required=True, help="path to the `heme` executable")
    compare.add_argument("--dpi", default="72,144", help="comma-separated DPIs (default: 72,144)")
    compare.add_argument("--labels", default="", help="comma-separated labels (default: all)")
    compare.add_argument("--pages", default="", help="comma-separated 1-based pages (default: all)")
    compare.add_argument("--timeout", type=float, default=RENDER_TIMEOUT_S, help="seconds per page (default: 30)")
    compare.add_argument("--run-id", default="", help="run id for metrics/timings output")

    report = sub.add_parser("report", help="emit a numbers-and-labels-only metrics report")
    report.add_argument("--metrics", default="", help="metrics JSON path")
    report.add_argument("--run-id", default="", help="run id under .corpus-cache/metrics/")
    report.add_argument("--out", default="", help="write Markdown to this path instead of stdout")

    sub.add_parser("selftest", help="run synthetic self-tests (no private data)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    os.umask(0o077)
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    allow_ci = "--allow-ci" in raw_argv
    cleaned = [arg for arg in raw_argv if arg != "--allow-ci"]
    parser = _build_parser()
    args = parser.parse_args(cleaned)
    try:
        _ci_guard(os.environ, allow_ci)
        if args.command == "selftest":
            _require_numpy()
            return cmd_selftest()
        cache_dir = DEFAULT_CACHE_DIR
        if args.command == "report":
            manifest = load_manifest(cache_dir)
            metrics_path = _select_metrics_path(args, cache_dir)
            try:
                metrics_doc = json.loads(metrics_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise HarnessError("metrics file is unreadable or invalid JSON") from exc
            text = generate_report(metrics_doc, manifest)
            if args.out:
                out_path = Path(args.out).expanduser()
                _atomic_write_text(out_path, text, mode=0o644)
                print("report: wrote output file")
            else:
                sys.stdout.write(text)
            return 0
        corpus_dir = _corpus_dir_from_env()
        if args.command == "init":
            manifest = init_corpus(corpus_dir, cache_dir)
            for label in ("A1", "A2", "B1"):
                entry = manifest["labels"][label]
                print(
                    f"init: label={label} profile={entry['profile']} pages={entry['pages']} "
                    f"bytes={entry['bytes']}"
                )
            print("init: 3 labels verified; manifest written")
            return 0
        manifest = load_manifest(cache_dir)
        if args.command == "refs":
            dpis = _parse_dpis(args.dpi)
            labels = _parse_labels(args.labels, manifest)
            pages_by_label: dict[str, list[int]] | None = None
            if args.pages.strip():
                pages_by_label = {
                    label: _parse_pages(args.pages, int(manifest["labels"][label]["pages"]), label)
                    for label in labels
                }
            refs_generate(
                corpus_dir,
                cache_dir,
                manifest,
                dpis,
                labels,
                pages_by_label=pages_by_label,
                force=bool(args.force),
            )
            return 0
        if args.command == "compare":
            heme_bin = _heme_bin_path(args.heme_bin)
            dpis = _parse_dpis(args.dpi)
            labels = _parse_labels(args.labels, manifest)
            pages_by_label = None
            if args.pages.strip():
                pages_by_label = {
                    label: _parse_pages(args.pages, int(manifest["labels"][label]["pages"]), label)
                    for label in labels
                }
            run_id = args.run_id.strip() or (
                time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + f"-{os.getpid()}"
            )
            compare_run(
                corpus_dir,
                cache_dir,
                manifest,
                heme_bin,
                dpis,
                labels,
                pages_by_label,
                float(args.timeout),
                run_id,
            )
            return 0
        raise HarnessError("unknown command")
    except (HarnessError, ReportGuardError, PpmError) as exc:
        print(f"corpus: error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())

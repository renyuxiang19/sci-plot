#!/usr/bin/env python3
"""Inspect the active Python/Matplotlib plotting environment and print JSON.

Run on demand for custom fonts, non-Latin text or external LaTeX.
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib import font_manager

STYLES_DIR = Path(__file__).resolve().parent.parent / "resources" / "styles"

SERIF_CANDIDATES = [
    "Times New Roman",
    "STIXGeneral",
    "Liberation Serif",
    "Nimbus Roman",
    "Georgia",
    "DejaVu Serif",
]

SANS_CANDIDATES = [
    "Arial",
    "Helvetica",
    "Liberation Sans",
    "Nimbus Sans",
    "Calibri",
    "DejaVu Sans",
]

CJK_SANS_CANDIDATES = [
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "Microsoft YaHei",
    "PingFang SC",
    "SimHei",
    "DengXian",
    "WenQuanYi Micro Hei",
    "Yu Gothic",
]

CJK_SERIF_CANDIDATES = [
    "Noto Serif CJK SC",
    "Source Han Serif SC",
    "SimSun",
    "Songti SC",
    "STSong",
    "FangSong",
    "KaiTi",
    "Yu Mincho",
]


def _is_dir_writable(path: Path) -> bool:
    target = path if path.exists() else path.parent
    try:
        with tempfile.NamedTemporaryFile(dir=target, prefix=".mpl_probe_", delete=True):
            return True
    except OSError:
        return False


def _test_latex_execution() -> dict:
    """Run a tiny LaTeX compile check to verify cache & TeX runtime permissions."""
    cache_dir = Path(matplotlib.get_cachedir())
    cache_writable = _is_dir_writable(cache_dir)
    if not shutil.which("latex"):
        return {"ok": False, "cache_dir": str(cache_dir), "cache_writable": cache_writable, "error": "latex binary not found"}

    with tempfile.TemporaryDirectory(prefix="mpl_tex_probe_") as tmp:
        tex_file = Path(tmp) / "probe.tex"
        tex_file.write_text(r"\documentclass{minimal}\begin{document}x\end{document}", encoding="utf-8")
        try:
            proc = subprocess.run(
                ["latex", "-interaction=nonstopmode", "-halt-on-error", str(tex_file)],
                cwd=tmp,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=8,
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "cache_dir": str(cache_dir),
                "cache_writable": cache_writable,
                "error": "latex timed out after 8s",
                "hint": "TeX runtime hung (on Windows, MiKTeX requires host registry/AppData access outside restricted sandboxes)",
            }
        if proc.returncode == 0 and cache_writable:
            return {"ok": True, "cache_dir": str(cache_dir), "cache_writable": True, "error": None}
        err_msg = (proc.stderr or proc.stdout or "").strip().splitlines()
        hints = []
        if not cache_writable:
            hints.append("Set MPLCONFIGDIR to a writable directory before importing matplotlib")
        if proc.returncode != 0:
            hints.append(
                "TeX runtime failed (on Windows, MiKTeX requires host registry/AppData access outside restricted sandboxes)"
            )
        return {
            "ok": False,
            "cache_dir": str(cache_dir),
            "cache_writable": cache_writable,
            "error": err_msg[0] if err_msg else f"latex exited with {proc.returncode}",
            "hint": "; ".join(hints),
        }


def probe_environment(*, test_tex: bool = False) -> dict:
    """Collect plotting-relevant runtime facts without mutating state."""
    installed = set(font_manager.get_font_names())
    latex_bin = shutil.which("latex")
    dvipng_bin = shutil.which("dvipng")
    pdflatex_bin = shutil.which("pdflatex")

    available_styles = (
        sorted(p.stem for p in STYLES_DIR.glob("*.mplstyle"))
        if STYLES_DIR.exists()
        else []
    )

    result = {
        "python": platform.python_version(),
        "os": platform.system(),
        "matplotlib": matplotlib.__version__,
        "numpy": np.__version__,
        "backend": matplotlib.get_backend(),
        "mpl_cachedir": matplotlib.get_cachedir(),
        "latex_available": bool(latex_bin and (dvipng_bin or pdflatex_bin)),
        "latex_binaries": {
            "latex": latex_bin,
            "dvipng": dvipng_bin,
            "pdflatex": pdflatex_bin,
        },
        "available_styles": available_styles,
        "recommended_fonts": {
            "serif": [f for f in SERIF_CANDIDATES if f in installed],
            "sans": [f for f in SANS_CANDIDATES if f in installed],
            "cjk_sans": [f for f in CJK_SANS_CANDIDATES if f in installed],
            "cjk_serif": [f for f in CJK_SERIF_CANDIDATES if f in installed],
        },
        "total_installed_fonts": len(installed),
    }
    if test_tex:
        result["latex_runtime_check"] = _test_latex_execution()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect the Matplotlib plotting environment.")
    parser.add_argument(
        "--test-tex",
        action="store_true",
        help="Run a minimal LaTeX compile check to verify cache and TeX runtime permissions.",
    )
    args = parser.parse_args(argv)
    info = probe_environment(test_tex=args.test_tex)
    print(json.dumps(info, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

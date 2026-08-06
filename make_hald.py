#!/usr/bin/env python3
# Author:  Xiaojing Huang
# Date:    2026-08-05
# Version: 1.0 - 2026-08-05 - Initial release
"""Write an identity Hald CLUT image, for baking Lightroom presets into 3D LUTs.

Grid size N must be a perfect square so the image comes out square (side = N^1.5).
Pixel order is the linear LUT index, raster-scanned: idx = r + N*g + N*N*b,
which is exactly .cube data order (red varies fastest).

16-bit TIFF is written through ffmpeg because Pillow cannot handle 16-bit RGB
arrays, and ffmpeg is far more likely to be present than tifffile.
"""
import argparse
import os
import shutil
import subprocess
import sys

import numpy as np

CANDIDATES = (
    "/opt/homebrew/bin/ffmpeg",              # macOS, Apple silicon Homebrew
    "/usr/local/bin/ffmpeg",                 # macOS, Intel Homebrew
    "/usr/local/LRTimelapse/ffmpeg",         # bundled with LRTimelapse
    r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
)


def work_dir():
    """Working folder: $HALD_DIR, else ~/Downloads/HaldBake.

    Must match WORK_DIR at the top of HaldBake.lua.
    """
    return os.environ.get("HALD_DIR") or os.path.expanduser("~/Downloads/HaldBake")


def find_ffmpeg(explicit=None):
    """Locate an ffmpeg binary: --ffmpeg, then $HALD_FFMPEG, then PATH, then guesses."""
    for cand in (explicit, os.environ.get("HALD_FFMPEG")):
        if cand:
            if os.path.exists(cand):
                return cand
            sys.exit(f"ffmpeg not found at {cand}")
    found = shutil.which("ffmpeg")
    if found:
        return found
    for cand in CANDIDATES:
        if os.path.exists(cand):
            return cand
    sys.exit("ffmpeg not found. Install it (macOS: brew install ffmpeg) "
             "or point at it with --ffmpeg /path/to/ffmpeg")


def identity_hald(n):
    """Return an (side, side, 3) uint16 identity Hald CLUT for an n^3 grid."""
    idx = np.arange(n ** 3, dtype=np.int64)
    rgb = np.stack([idx % n, (idx // n) % n, idx // (n * n)], axis=-1)
    side = int(round(n ** 1.5))
    return (rgb / (n - 1) * 65535).round().astype("<u2").reshape(side, side, 3)


def write_tiff16(arr, path, ffmpeg):
    h, w, _ = arr.shape
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}",
         "-i", "pipe:0", path],
        input=arr.tobytes(), check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-n", "--size", type=int, default=64,
                    help="LUT grid size, must be a perfect square (25, 36, 64). Default 64.")
    ap.add_argument("-o", "--out", default=None,
                    help="output path (default: <HALD_DIR>/identity.tif)")
    ap.add_argument("--ffmpeg", help="path to the ffmpeg binary")
    a = ap.parse_args()

    out = a.out or os.path.join(work_dir(), "identity.tif")

    if int(round(a.size ** 0.5)) ** 2 != a.size:
        sys.exit(f"grid size {a.size} is not a perfect square (try 25, 36 or 64)")

    ffmpeg = find_ffmpeg(a.ffmpeg)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    arr = identity_hald(a.size)
    write_tiff16(arr, out, ffmpeg)
    print(f"{out}  {arr.shape[1]}x{arr.shape[0]}  16-bit  grid {a.size}^3")


if __name__ == "__main__":
    main()
